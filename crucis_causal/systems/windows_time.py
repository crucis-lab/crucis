"""Explicit cooperative Windows Time source for the existing bounded-UTC policy.

DLV-08/09/10. Read cached LOCAL service status only; never sync/configure/contact
a time server. Root distance is a source-reported envelope under NTP assumptions,
not independent UTC calibration or hostile-clock protection. Precision alone is
not accuracy. Unknown, stale, discontinuous or excessive evidence stays unknown.

Primary references: RFC5905 section4 and Microsoft Windows Time Service Tools
and Settings. No protocol text/code is incorporated. The independent native
monotonic hard cap remains mandatory and never refreshes on this clock's reads.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import os
from pathlib import Path
import re
import subprocess
import threading
import time

from crucis_causal.execution import api
from crucis_causal.execution.model import ExecutionError, canonical, known, number, unknown
from crucis_causal.execution.registry import _verify_implementation
from crucis_causal.execution.drivers import _capture

PROFILE={'name':'crucis.windows_time.reported_utc_envelope','version':'0.1.0-design.1'}


@dataclass(frozen=True,slots=True)
class StatusRead:
    raw: bytes
    returncode: int
    started_ns: int
    ended_ns: int


def local_status():
    """Actual fixed local command. No caller/metadata command or remote flag."""
    if os.name!='nt': raise ExecutionError('crucis.windows_clock_platform_unavailable')
    executable=Path(os.environ['SYSTEMROOT'])/'System32/w32tm.exe'
    env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','TEMP','TMP') if k in os.environ}
    started=time.monotonic_ns()
    result=subprocess.run([str(executable),'/query','/status','/verbose'],
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,timeout=3,
        creationflags=subprocess.CREATE_NO_WINDOW)
    ended=time.monotonic_ns()
    if len(result.stdout)>65536: raise ExecutionError('crucis.windows_clock_status_bound')
    return StatusRead(result.stdout,result.returncode,started,ended)


def reported_envelope(status):
    """Closed current English output profile; do not guess localized fields.

    Adopt a conservative engineering envelope: reported root distance, absolute
    phase offset, 100ppm aging allowance, measured read latency and one second
    reserve. The source/reference/oscillator assumptions remain explicit. No
    observation here independently proves upstream clock correctness.
    """
    if not isinstance(status,StatusRead) or status.returncode!=0 or len(status.raw)>65536 or type(status.started_ns) is not int or type(status.ended_ns) is not int or not 0<=status.ended_ns-status.started_ns<=3000000000:
        raise ExecutionError('crucis.windows_clock_status_unavailable')
    try: text=status.raw.decode('utf-8')
    except UnicodeError as exc: raise ExecutionError('crucis.windows_clock_status_encoding') from exc
    fields={}
    selected=('Leap Indicator','Stratum','Root Delay','Root Dispersion','Phase Offset','Last Sync Error','Time since Last Good Sync Time','Poll Interval')
    for line in text.splitlines():
        for key in selected:
            if line.startswith(key+':'):
                if key in fields: raise ExecutionError('crucis.windows_clock_duplicate_status')
                fields[key]=line[len(key)+1:].strip()
    if set(fields)!=set(selected): raise ExecutionError('crucis.windows_clock_status_incomplete')
    def integer(key):
        match=re.fullmatch(r'([0-9]+)(?:\s*\(.*\))?',fields[key])
        if not match: raise ExecutionError('crucis.windows_clock_status_grammar')
        return int(match[1])
    def seconds(key):
        if not re.fullmatch(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]{1,9})?s',fields[key]): raise ExecutionError('crucis.windows_clock_status_grammar')
        return Decimal(fields[key][:-1])
    leap,stratum,error=integer('Leap Indicator'),integer('Stratum'),integer('Last Sync Error')
    delay,dispersion,phase,age=(seconds(k) for k in ('Root Delay','Root Dispersion','Phase Offset','Time since Last Good Sync Time'))
    poll=re.fullmatch(r'([0-9]+) \(([0-9]+)s\)',fields['Poll Interval'])
    if poll is None or not 0<=int(poll[1])<=13 or int(poll[2])!=2**int(poll[1]): raise ExecutionError('crucis.windows_clock_poll_grammar')
    if leap!=0 or not 1<=stratum<=15 or error!=0 or min(delay,dispersion,age)<0 or age>min(Decimal(2*int(poll[2])),Decimal(8192)):
        raise ExecutionError('crucis.windows_clock_source_unqualified')
    latency=Decimal(status.ended_ns-status.started_ns)/Decimal(1000000000)
    bound=dispersion+delay/2+abs(phase)+age*Decimal('0.0001')+latency+1
    if bound>10: raise ExecutionError('crucis.windows_clock_error_envelope_exceeded')
    return bound,{'contract':PROFILE,'leap':str(leap),'stratum':str(stratum),'sync_error':str(error),
        'root_delay_seconds':str(delay),'root_dispersion_seconds':str(dispersion),'absolute_phase_seconds':str(abs(phase)),
        'age_seconds':str(age),'poll_seconds':poll[2],'read_latency_seconds':str(latency),
        'aging_rate_assumption':'0.0001','reserve_seconds':'1','maximum_admissible_seconds':'10',
        'source_reported_envelope_seconds':str(bound),
        'independent_utc_calibration':'not_established','authentication':'not_established_by_status',
        'interpretation':'Conditional on the local time service/upstream NTP and stated aging assumptions; no hostile-clock guarantee.'}


class WindowsReportedClock:
    """Installed source, code pin and actual readers; none loaded from metadata.

    Status evidence is read each time. The first paired UTC/monotonic reading
    fences wall-clock discontinuities; it never becomes a new workflow origin.
    Raw local status remains private operational evidence; normalized metrics
    are a separate derived artifact. Publication needs its own audience closure.
    """
    def __init__(self,component,implementation,*,status=local_status,wall=None,monotonic=time.monotonic_ns):
        _verify_implementation(implementation)
        self.component,self.implementation=component,implementation
        self.status,self.wall,self.monotonic=status,wall or (lambda:datetime.now(timezone.utc)),monotonic
        self.anchor=None; self.lock=threading.RLock()
        self._retained=[]

    @property
    def retained(self): return tuple(self._retained)

    def now(self,context):
        with self.lock:
            evidence=api.RecordDelta(); basis=[]
            try:
                if len(self._retained)>=64: raise ExecutionError('crucis.windows_clock_capture_limit')
                _verify_implementation(self.implementation)
                status=self.status()
                if isinstance(status,StatusRead) and type(status.raw) is bytes and len(status.raw)<=65536:
                    raw,raw_snapshot=_capture(status.raw,{'name':'crucis.windows_time.private_service_status','version':'0.1.0-design.1'},())
                    evidence=api.RecordDelta(raw_snapshot.records,(),(raw_snapshot,self.implementation.source_view)); basis=[raw]
                bound,metrics=reported_envelope(status)
                wall=self.wall(); tick=self.monotonic()
                if not isinstance(wall,datetime) or wall.utcoffset() is None or wall.utcoffset().total_seconds()!=0 or type(tick) is not int or tick<status.ended_ns or tick-status.ended_ns>1000000000:
                    raise ExecutionError('crucis.windows_clock_actual_reading_unqualified')
                if self.anchor is None: self.anchor=(wall,tick)
                first,origin=self.anchor
                delta=wall-first
                utc_ns=(delta.days*86400+delta.seconds)*1000000000+delta.microseconds*1000
                if tick<origin or abs(utc_ns-(tick-origin))>1000000000:
                    raise ExecutionError('crucis.windows_clock_discontinuity')
                bound+=Decimal(tick-status.ended_ns)/Decimal(1000000000)
                if bound>10: raise ExecutionError('crucis.windows_clock_error_envelope_exceeded')
                value={'time_type':'utc_instant','value':wall.isoformat(timespec='microseconds').replace('+00:00','Z'),
                    'precision':'fractional_second','clock':known(self.component),'uncertainty_seconds':known(number(str(bound)))}
                metrics.update(reported_utc=value['value'],emitted_error_envelope_seconds=str(bound),
                    monotonic_tick=str(tick),status_started_tick=str(status.started_ns),status_ended_tick=str(status.ended_ns))
                ref,snapshot=_capture(canonical(metrics),{'name':'s1.json','version':'0.1.0-proposal.1'},(raw_snapshot,),basis='derived',origins=(raw,))
                evidence=api.RecordDelta((*raw_snapshot.records,*snapshot.records),(),(raw_snapshot,snapshot,self.implementation.source_view))
                result=api.CallResult('completed',api.ClockReading(known(value,[ref]),known(self.component),evidence),records=evidence)
            except Exception as exc:
                code=exc.code if isinstance(exc,ExecutionError) else 'crucis.windows_clock_observation_unavailable'
                result=api.CallResult('completed',api.ClockReading(unknown(code,basis),known(self.component),evidence),records=evidence)
            if len(self._retained)<64: self._retained.append(result)
            return result
