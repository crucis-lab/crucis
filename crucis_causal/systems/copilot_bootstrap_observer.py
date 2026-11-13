"""Explicitly pickled cooperative audit wrapper around native bootstrap_iteration.

Stdlib only; load under its declared module name in parent and worker children.
Each child imports the ORIGINAL pinned native function from source, installs an
entry observer for the six declared wrapper fits, then calls it unchanged.
No random-state resets, bootstrap count/parallelism or numerical repairs.
"""
import hashlib
import importlib
from pathlib import Path
import sys


class BootstrapObserver:
    def __init__(self,config):
        if set(config)!={'module','function','source','source_sha256','first_line','counter_module','ledger','workflow','targets'} or config['module']!='postprocess.judge_functions' or config['function']!='bootstrap_iteration' or config['counter_module']!='fit_budget':
            raise ValueError('copilot.explicit_bootstrap_profile_required')
        self.config=dict(config)

    def __call__(self,*args,**kwargs):
        config=self.config
        module=importlib.import_module('postprocess.judge_functions')
        original=module.bootstrap_iteration
        if isinstance(original,BootstrapObserver): raise RuntimeError('copilot.bootstrap_original_not_available')
        source=Path(module.__file__).resolve()
        if source != Path(config['source']).resolve() or hashlib.sha256(source.read_bytes()).hexdigest() != config['source_sha256'] or original.__code__.co_firstlineno != config['first_line']:
            raise RuntimeError('copilot.bootstrap_source_changed')
        counter=importlib.import_module('fit_budget')
        previous=sys.getprofile()
        targets={(str(Path(row['path']).resolve()),row['name'],row['first_line']):row['sha256'] for row in config['targets']}
        checked=set()
        def observe(frame,event,arg):
            key=(frame.f_code.co_filename,frame.f_code.co_name,frame.f_code.co_firstlineno)
            if event=='call' and key in targets:
                if key[0] not in checked:
                    if hashlib.sha256(Path(key[0]).read_bytes()).hexdigest()!=targets[key]:
                        raise RuntimeError('copilot.wrapper_source_changed')
                    checked.add(key[0])
                counter.enter(config['ledger'],config['workflow'],':'.join(map(str,key)))
            if previous is not None: previous(frame,event,arg)
        sys.setprofile(observe)
        try: return original(*args,**kwargs)
        finally: sys.setprofile(previous)
