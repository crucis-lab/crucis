"""Scoped reported clock envelopes, not independent physical UTC calibration."""
from datetime import datetime,timezone,timedelta
from decimal import Decimal
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'tests'))
from test_audit_execution_wire import implementation
from crucis_causal.execution.model import ExecutionError,identity,reference
from crucis_causal.connections.validation import content_bytes
from crucis_causal.systems.windows_time import StatusRead,reported_envelope,WindowsReportedClock

RAW=b'''Leap Indicator: 0(no warning)
Stratum: 5 (secondary reference - syncd by (S)NTP)
Precision: -23 (119.209ns per tick)
Root Delay: 0.04s
Root Dispersion: 7.7s
Phase Offset: 0.003s
Last Sync Error: 0 (The command completed successfully.)
Time since Last Good Sync Time: 5s
Poll Interval: 12 (4096s)
Source: private-test-host-must-not-be-published
'''


class ReportedClockTests(unittest.TestCase):
    def test_exact_source_reported_envelope_preserves_assumptions_and_omits_host(self):
        value,metrics=reported_envelope(StatusRead(RAW,0,0,100000000))
        self.assertEqual(value,Decimal('8.8235'))
        self.assertEqual(metrics['independent_utc_calibration'],'not_established')
        self.assertNotIn('private-test-host',str(metrics))
        _,changed=reported_envelope(StatusRead(RAW.replace(b'Precision: -23',b'Precision: -6'),0,0,100000000))
        self.assertEqual(metrics,changed)

    def test_error_unsynced_stale_incomplete_and_excessive_reports_hold(self):
        for raw,exitcode in ((RAW,1),(RAW.replace(b'Indicator: 0',b'Indicator: 3'),0),
            (RAW.replace(b'Stratum: 5',b'Stratum: 16'),0),(RAW.replace(b'Time: 5s',b'Time: 8193s'),0),
            (RAW.replace(b'Last Sync Error: 0',b'Last Sync Error: 1'),0),
            (RAW.replace(b'Dispersion: 7.7s',b'Dispersion: 12s'),0),(b'Clock status unavailable',0)):
            with self.subTest(raw=raw[:50],exitcode=exitcode),self.assertRaises(ExecutionError):
                reported_envelope(StatusRead(raw,exitcode,0,100000000))

    def test_duplicates_and_negative_measures_do_not_get_normalized(self):
        for raw in (RAW+b'Root Delay: 0.04s\n',RAW.replace(b'Root Delay: 0.04s',b'Root Delay: -0.04s'),RAW.replace(b'4096s',b'1024s')):
            with self.assertRaises(ExecutionError): reported_envelope(StatusRead(raw,0,0,100000000))

    def clock(self):
        class ActualSupplied:
            tick=200000000; utc=datetime(2026,11,13,tzinfo=timezone.utc)
            def status(self): return StatusRead(RAW,0,self.tick-200000000,self.tick-100000000)
            def wall(self): return self.utc
            def monotonic(self): return self.tick
        source=ActualSupplied(); pin=implementation((ROOT/'crucis_causal/systems/windows_time.py').read_bytes())
        clock=WindowsReportedClock(reference(identity(),'s1.component',identity()),pin,status=source.status,wall=source.wall,monotonic=source.monotonic)
        return source,clock

    def test_actual_installed_reading_captures_normalized_evidence_and_nonzero_bound(self):
        source,clock=self.clock(); result=clock.now(None)
        self.assertEqual(result.state,'completed'); self.assertEqual(result.value.value['state'],'known')
        value=result.value.value['value']; self.assertEqual(value['uncertainty_seconds']['value']['text'],'8.9235')
        self.assertTrue(result.records.dependencies)
        artifacts=[r for v in result.records.dependencies for r in v.records if r['record_type']=='s1.artifact_snapshot']
        raw=next(r for r in artifacts if r['payload']['format'].get('value',{}).get('name')=='crucis.windows_time.private_service_status')
        normalized=next(r for r in artifacts if r['payload']['format'].get('value',{}).get('name')=='s1.json')
        self.assertEqual(content_bytes(raw['payload']['content']),RAW)
        self.assertNotIn(b'private-test-host',content_bytes(normalized['payload']['content']))
        source.tick+=1000000000; source.utc+=timedelta(seconds=1)
        self.assertEqual(clock.now(None).value.value['state'],'known')

    def test_wall_discontinuity_and_missing_status_leave_unknown_without_updating_anchor(self):
        source,clock=self.clock(); clock.now(None); anchor=clock.anchor
        source.tick+=1000000000; source.utc-=timedelta(seconds=3)
        result=clock.now(None); self.assertEqual(result.value.value['state'],'unresolved')
        self.assertEqual(clock.anchor,anchor)
        clock.status=lambda:StatusRead(b'Access denied',1,0,1)
        self.assertEqual(clock.now(None).value.value['state'],'unresolved')


if __name__=='__main__': unittest.main()
