"""TF01-TF08: pure local deadline evidence and controlled-handle faults."""
import base64
from copy import deepcopy
import io
import json
import subprocess
import unittest

from crucis_causal.execution.model import canonical
from crucis_causal.q1_pilot import timing as t


def receipt(timeout=False, finish=49_000_000):
    h = 'a' * 64
    def capture(data):
        return {'state': 'complete', 'base64': base64.b64encode(data).decode(),
                'bytes': str(len(data)), 'sha256': t._hash(data)}
    r = {'contract': dict(t.RECEIPT), 'execution_id': '00000000-0000-4000-8000-000000000001',
        'attempt_id': h, 'stage': 'simulate', 'input_sha256': t._hash(b''),
        'runtime_sha256': h, 'runner_sha256': h, 'timing_sha256': h,
        'program': {'kind': 'controlled_helper', 'source_sha256': h, 'command_sha256': h},
        'clock': {'scope': '00000000-0000-4000-8000-000000000002', 'name': 'perf_counter_ns',
            'implementation': 'controlled counter', 'monotonic': True, 'adjustable': False, 'resolution_ns': '100'},
        'limits': {'work_ns': '50000000', 'settlement_ns': '120000000', 'max_waits': '64',
            'input_byte_cap': '262144', 'stream_capture_byte_cap': '8192', 'receipt_byte_cap': '65536'},
        'input_bytes': '0', 'creation_state': 'handle_observed', 'events': [],
        'stdout': capture(b''), 'stderr': capture(b''),
        'disposition': 'deadline_timeout' if timeout else 'completed',
        'reason': 'deadline_reached' if timeout else 'completed', 'settlement': 'settled',
        'collection_policy': {'kind': 'owned_qualification_window',
            'basis_sha256': t.POLICY_HASHES['owned_qualification_window']}}
    def event(kind, ns, **extra):
        r['events'].append({'seq': str(len(r['events'])), 'kind': kind,
            'stamp': {'state': 'known', 'value': str(ns)}, **extra})
    event('creation_started', 0); event('creation_finished', 1, pid='101')
    event('input_started', 2); event('input_finished', 3, bytes='0')
    event('wait_started', 4, phase='work', allowance_ns='49999996')
    event('wait_finished', 50_000_000 if timeout else finish, outcome='timer_expired' if timeout else 'completed', reason='observed')
    if timeout:
        event('deadline_observed', 50_000_000, process_alive=True)
        event('cancel_requested', 50_000_000, trigger='deadline', reason='deadline_reached')
    event('exit_observed', finish, returncode='0'); event('reaped', finish)
    event('streams_closed', finish); event('finished', finish)
    return r


def verify(r, **changes):
    args = {'expected_attempt_id': 'a'*64, 'expected_stage': 'simulate',
        'expected_input_sha256': t._hash(b''), 'expected_runtime_sha256': 'a'*64,
        'expected_build': {'runner.py': 'a'*64, 'timing.py': 'a'*64},
        'expected_program': {'kind': 'controlled_helper', 'source_sha256': 'a'*64, 'command_sha256': 'a'*64},
        'expected_collection_basis': t.POLICY_HASHES['owned_qualification_window']}
    args.update(changes)
    return t.verify_timing_receipt(r, **args)


class TimingEvidence(unittest.TestCase):
    def test_TF01_exact_boundary_and_timeout_evidence(self):
        for finish, expected in [(47_000_000, 'yes'), (49_000_000, 'yes'), (50_000_000, 'yes'), (51_000_000, 'no')]:
            with self.subTest(finish=finish):
                self.assertEqual(verify(receipt(finish=finish)).on_time, expected)
        r = receipt(True, 51_000_000)
        self.assertEqual(verify(r).deadline, 'reached')
        r['events'][6]['stamp']['value'] = '47000000'
        self.assertEqual(verify(r).integrity, 'rejected')

    def test_TF03_false_timeout_and_cancellation_causality(self):
        r = receipt(True, 51_000_000)
        r['events'][6]['process_alive'] = False
        self.assertEqual(verify(r).integrity, 'rejected')
        r = receipt(True, 51_000_000)
        r['events'][7]['trigger'] = 'guard'
        self.assertEqual(verify(r).deadline, 'reached')  # no assertion kill caused exit

    def test_TF04_clock_knowledge_and_regression(self):
        for field, bad in [('resolution_ns', '15625000'), ('adjustable', True), ('monotonic', False)]:
            r = receipt(); r['clock'][field] = bad
            self.assertEqual(verify(r).integrity, 'unresolved')
        r = receipt(); r['events'][4]['stamp']['value'] = '-1'
        self.assertEqual(verify(r).integrity, 'unresolved')
        r = receipt(); r['events'][-1]['stamp'] = {'state': 'unavailable', 'reason': 'clock_unavailable'}
        self.assertEqual(verify(r).on_time, 'unresolved')

    def test_TF05_no_settlement_from_cancel_and_no_extra_cleanup(self):
        for kind in ('reaped', 'streams_closed', 'exit_observed'):
            r = receipt(True, 51_000_000)
            r['events'] = [e for e in r['events'] if e['kind'] != kind]
            for i,e in enumerate(r['events']): e['seq'] = str(i)
            self.assertEqual(verify(r).integrity, 'rejected')
        r = receipt(finish=121_000_000)
        self.assertEqual(verify(r).integrity, 'unresolved')
        with self.assertRaises(ValueError):
            t.CollectionContext('0'*64, lambda: 100).remaining()
        with self.assertRaises(ValueError): t.seconds_ns(True)
        with self.assertRaises(ValueError): t.seconds_ns(float('nan'))
        with self.assertRaises(ValueError): t.seconds_ns(1e-12)

    def test_TF06_bounded_strict_decoder(self):
        r = receipt()
        self.assertEqual(t.decode_timing_receipt(canonical(r)), r)
        for bad in [b'{' + canonical(r)[1:-1] + b',"stage":"simulate"}', b' '*65537,
                    canonical(r).decode().encode('utf-16'), b'\xef\xbb\xbf'+canonical(r),
                    canonical({'junk': [[[[]]]]}), canonical({**r, 'contract': {**t.RECEIPT, 'version': '9.0.0'}})]:
            with self.assertRaises(ValueError): t.decode_timing_receipt(bad)
        for change in [lambda v:v.update(junk=1), lambda v:v['limits'].update(work_ns=True),
                       lambda v:v['limits'].update(work_ns='050000000'),
                       lambda v:v['stdout'].update(base64='%%%'),
                       lambda v:v['stdout'].update(sha256='b'*64)]:
            v=deepcopy(r); change(v)
            with self.assertRaises(ValueError): t.decode_timing_receipt(canonical(v))

    def test_TF07_pins_and_unknown_semantics(self):
        for field in ('expected_attempt_id', 'expected_input_sha256', 'expected_runtime_sha256'):
            self.assertEqual(verify(receipt(), **{field: 'b'*64}).integrity, 'rejected')
        r=receipt(); r['reason']='unregistered_success'
        self.assertEqual(verify(r).integrity, 'rejected')

    def test_legacy_display_bools_cannot_pass_as_integer_durations(self):
        import sys
        from crucis_causal.q1_pilot.pilot import _checked_local
        r=receipt(finish=1_000_000);pins=t.source_pins()
        r.update(runtime_sha256=t.runtime_identity(),runner_sha256=pins['runner.py'],timing_sha256=pins['timing.py'])
        r['program']={'kind':'owned_q1_worker','source_sha256':pins['worker.py'],
            'command_sha256':t._hash(canonical([sys.executable,'-B','-m','crucis_causal.q1_pilot.worker']))}
        body={'status':'ok','plan':{'request':None}}
        raw=canonical(body)
        r['stdout']={'state':'complete','base64':base64.b64encode(raw).decode(),
            'bytes':str(len(raw)),'sha256':t._hash(raw)}
        output={**body,'timing_receipt':r,'input_sha256':t._hash(b''),
            'elapsed_ms':1,'timeout_ms':50,'test_delay_seconds':None}
        self.assertEqual(_checked_local(output,'simulate','a'*64)[1],1_000_000)
        for name in ('elapsed_ms','timeout_ms','test_delay_seconds'):
            bad=deepcopy(output);bad[name]=True
            with self.assertRaises(ValueError):_checked_local(bad,'simulate','a'*64)

    def test_adopted_101_preserves_later_collection_key(self):
        r=receipt();r['stage']='collect_late';r['attempt_id']='a'*64+'/later-evidence'
        self.assertEqual(verify(r,expected_stage='collect_late',expected_attempt_id=r['attempt_id']).integrity,'verified')
        self.assertEqual(verify(r,expected_stage='collect_late',expected_attempt_id='b'*64+'/later-evidence').integrity,'rejected')
        for stage,key in [('plan','a'*64+'/later-evidence'),('collect_late','a'*64),('collect_late','a'*64+'/different')]:
            v=deepcopy(r);v['stage']=stage;v['attempt_id']=key
            with self.assertRaises(ValueError):t.decode_timing_receipt(canonical(v))
        old=receipt();old['contract']=dict(t.LEGACY_RECEIPT)
        self.assertEqual(t.decode_timing_receipt(canonical(old)),old)
        self.assertEqual(verify(old).integrity,'rejected')
        r=receipt(); r['stdout']['state']='prefix'; r['stdout']['reason']='output_limit'
        self.assertEqual(verify(r).integrity, 'rejected')

    def test_TF08_event_identity_and_duplicate_effects(self):
        for kind in ('creation_started','input_started','cancel_requested'):
            r=receipt(True,51_000_000); r['events'].insert(1,deepcopy(next(e for e in r['events'] if e['kind']==kind)))
            for i,e in enumerate(r['events']): e['seq']=str(i)
            self.assertEqual(verify(r).integrity,'rejected')
        r=receipt();r['creation_state']='not_entered'
        self.assertEqual(verify(r).integrity,'rejected')

    def test_TF02_wait_count_boundary_and_unknown_cleanup(self):
        for count in (64,65):
            r=receipt();events=r['events'][:4]
            for _ in range(count):
                events += [{'seq':'0','kind':'wait_started','stamp':{'state':'known','value':'4'},
                    'phase':'work','allowance_ns':'49999996'},
                    {'seq':'0','kind':'wait_finished','stamp':{'state':'known','value':'4'},
                    'outcome':'timer_expired','reason':'early_wake'}]
            events += r['events'][-4:]
            for i,e in enumerate(events):e['seq']=str(i)
            r['events']=events
            self.assertEqual(verify(r).integrity,'verified' if count==64 else 'rejected')
        r=receipt(True,51_000_000)
        r['events']=[e for e in r['events'] if e['kind'] not in ('reaped','streams_closed')]
        for i,e in enumerate(r['events']):e['seq']=str(i)
        r['settlement']='unconfirmed'
        self.assertEqual(verify(r).settlement,'unconfirmed')
        r=receipt();r['creation_state']='not_entered'
        r['events']=[{'seq':'0','kind':'finished','stamp':{'state':'known','value':'1'}}]
        self.assertEqual(verify(r).integrity,'rejected')

    def test_TF02_early_notification_uses_one_controlled_handle(self):
        class Counter:
            now=0
            def read(self): return self.now
        counter=Counter()
        class Process:
            pid=101
            def __init__(self):
                self.stdin=io.BytesIO(); self.stdout=io.BytesIO(); self.stderr=io.BytesIO()
                self.code=None; self.killed_at=None
            def wait(self,timeout): raise subprocess.TimeoutExpired('controlled',timeout)
            def poll(self):
                if self.code is None:counter.now+=20_000_000
                return self.code
            def kill(self):self.killed_at=counter.now;self.code=-9
        process=Process(); entries=[]
        def spawn(*args,**kwargs): entries.append(args);return process
        properties=receipt()['clock']
        result=t.run_owned(['controlled'],b'',attempt_id='a'*64,stage='simulate',work_ns=50_000_000,
            collection_context=t.CollectionContext(t.POLICY_HASHES['owned_qualification_window'],lambda:120_000_000),
            program=receipt()['program'],read_ns=counter.read,properties=properties,process_factory=spawn)
        self.assertEqual(len(entries),1)
        self.assertGreaterEqual(process.killed_at,50_000_000)
        self.assertEqual(result['disposition'],'deadline_timeout')
        self.assertEqual(len([e for e in result['events'] if e['kind']=='input_started']),1)


if __name__=='__main__': unittest.main()
