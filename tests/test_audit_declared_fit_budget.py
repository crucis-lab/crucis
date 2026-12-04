"""Durable actual process reservations; synthetic fits, no native qualification."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from crucis_causal.execution import fit_budget
from crucis_causal.systems.copilot_bootstrap_observer import BootstrapObserver


class FitBudgetTests(unittest.TestCase):
    def test_metadata_cannot_choose_imported_code_or_counter(self):
        with self.assertRaisesRegex(ValueError,'explicit_bootstrap_profile_required'):
            BootstrapObserver({'module':'arbitrary.module','function':'arbitrary'})

    def test_fresh_creation_cannot_replace_and_failed_fit_keeps_reservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'budget.sqlite'; fit_budget.create(path,2,{'workflow':2})
            fit_budget.enter(path,'workflow','synthetic-fit')
            with self.assertRaises(FileExistsError): fit_budget.create(path,2,{'workflow':2})
            fit_budget.enter(path,'workflow','synthetic-fit')
            with self.assertRaisesRegex(fit_budget.FitBudgetError,'entry_ceiling'): fit_budget.enter(path,'workflow','third')
            self.assertEqual(len(fit_budget.read(path)['entries']),2)

    def test_per_workflow_global_and_unknown_limits_are_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'budget.sqlite'; fit_budget.create(path,2,{'A':1,'B':2})
            with self.assertRaisesRegex(fit_budget.FitBudgetError,'unknown_workflow'): fit_budget.enter(path,'C','fit')
            fit_budget.enter(path,'A','fit')
            with self.assertRaisesRegex(fit_budget.FitBudgetError,'entry_ceiling'): fit_budget.enter(path,'A','fit')
            fit_budget.enter(path,'B','fit')
            with self.assertRaisesRegex(fit_budget.FitBudgetError,'entry_ceiling'): fit_budget.enter(path,'B','fit')

    def test_missing_history_is_not_fresh_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(Exception): fit_budget.enter(Path(tmp)/'absent.sqlite','A','fit')
            self.assertFalse((Path(tmp)/'absent.sqlite').exists())

    def test_actual_concurrent_children_never_exceed_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); ledger=root/'budget.sqlite'; fit_budget.create(ledger,7,{'one':7})
            script=root/'child.py'
            script.write_text('import sys,os\nsys.path.insert(0,sys.argv[1])\nfrom crucis_causal.execution.fit_budget import enter,FitBudgetError\nprint(os.getpid(),flush=True)\nfor i in range(5):\n try: enter(sys.argv[2],"one","synthetic-child-fit")\n except FitBudgetError: pass\n')
            env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','TEMP','TMP','PATH') if k in os.environ}
            children=[subprocess.Popen([sys.executable,'-I','-B',str(script),str(ROOT),str(ledger)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env) for _ in range(3)]
            try:
                observed_ids=set()
                for child in children:
                    out,err=child.communicate(timeout=10); self.assertEqual(child.returncode,0,err)
                    observed_ids.add(out.decode().strip())
                rows=fit_budget.read(ledger)['entries']; self.assertEqual(len(rows),7)
                self.assertEqual([r['ordinal'] for r in rows],list(range(1,8)))
                # A Windows venv launcher may have a different outer Popen PID;
                # bind entries to each actual interpreter's captured identity.
                self.assertTrue({r['process_id'] for r in rows}.issubset(observed_ids))
                self.assertNotIn(str(os.getpid()),{r['process_id'] for r in rows})
            finally:
                for child in children:
                    if child.poll() is None: child.kill(); child.wait(timeout=5)

    def test_bootstrap_wrapper_calls_original_and_restores_observer(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Match the canonical source identity required by the observer,
            # including Windows temporary-directory short-name aliases.
            root=Path(tmp).resolve(); path=root/'synthetic_bootstrap.py'
            raw=b'def fit(x):\n return x+1\ndef bootstrap_iteration(x):\n return fit(x)\n'
            path.write_bytes(raw); sys.path.insert(0,str(root))
            aliases={name:sys.modules.get(name) for name in ('postprocess.judge_functions','fit_budget')}
            try:
                mod=importlib.import_module('synthetic_bootstrap')
                # Explicit test installation of harmless original code under the
                # fixed native name; the observer never imports a metadata name.
                sys.modules['postprocess.judge_functions']=mod; sys.modules['fit_budget']=fit_budget
                ledger=root/'budget.sqlite'; fit_budget.create(ledger,2,{'one':2})
                config={'module':'postprocess.judge_functions','function':'bootstrap_iteration','source':str(path),'source_sha256':hashlib.sha256(raw).hexdigest(),
                    'first_line':3,'counter_module':'fit_budget','ledger':str(ledger),'workflow':'one',
                    'targets':[{'path':str(path),'name':'fit','first_line':1,'sha256':hashlib.sha256(raw).hexdigest()}]}
                previous=sys.getprofile(); wrapper=BootstrapObserver(config)
                self.assertEqual(wrapper(6),7); self.assertIs(sys.getprofile(),previous)
                self.assertEqual(len(fit_budget.read(ledger)['entries']),1)
                bad=dict(config,source_sha256='0'*64)
                with self.assertRaisesRegex(RuntimeError,'bootstrap_source_changed'): BootstrapObserver(bad)(6)
                self.assertEqual(len(fit_budget.read(ledger)['entries']),1)
            finally:
                sys.path.remove(str(root)); sys.modules.pop('synthetic_bootstrap',None)
                for name,value in aliases.items():
                    if value is None: sys.modules.pop(name,None)
                    else: sys.modules[name]=value


if __name__=='__main__': unittest.main()
