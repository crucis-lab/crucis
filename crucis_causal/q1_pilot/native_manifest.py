"""Pure eight-slot M2 manifest/worker-plan preparation; no launch or replay.

Experiment-specific assignment stays here. Native mechanics stay in systems/;
the durable ceilings and original-effect controls belong to execution/.
"""
import copy
import hashlib
from pathlib import Path
from crucis_causal.execution.qualification_control import QualificationHold,canonical,fingerprint

SCHEMA='crucis.q1.free_native.manifest/v1'
SLOTS=(('N01','PC','stock','B0'),('N02','PC','delivered','B1'),('N03','GES','stock','B1'),
    ('N04','FCI','stock','H0'),('N05','IAMBnPC','stock','H1'),('N06','XGES','delivered','H0'),
    ('N07','FGES','delivered','H1'),('N08','PC','delivered','B0'))
MIB=1048576
PARTITIONS={'journal':64,'owner':64,'publication':32,'worker':64,'spools':40,
    'native_generated':32,'source':3,'logs':4,'metadata':17}
QUERY='Discover the causal graph among V1, V2, V3, V4 and V5 from the supplied data. These columns are numerical observations of underlying continuous variables. Use the automatic graph workflow.'
NUMERIC={'parser':('main.py','load_real_world_data',104),'query':('main.py','process_user_query',125),
    'imputation':('preprocess/stat_info_functions.py','imputation',442),
    'statistics':('preprocess/stat_info_functions.py','stat_info_collection',819)}


def limits():
    return {'workflows':8,'fits_each':24,'fits_total':192,'canned_each':20,'canned_total':160,
        'cold_derivations':1,'cold_checks':1,'cold_work_ns':110*10**9,'cold_total_ns':120*10**9,
        'window_ns':6300*10**9,'active_ns':5100*10**9,'slot_send_ns':480*10**9,
        'slot_active_ns':570*10**9,'slot_total_ns':600*10**9,'worker_items':512,
        'worker_bytes':64*MIB,'slot_items':2048,'slot_bytes':320*MIB,'window_items':17408,
        'window_bytes':2624*MIB,'shared_items':1024,'shared_bytes':64*MIB,
        'one_item_bytes':16*MIB,'database_item_bytes':64*MIB,'native_files':128,
        'native_file_bytes':4*MIB,'native_files_bytes':32*MIB,'disk_free_bytes':10*1024**3,
        'provider_requests':0,'provider_spend_usd':'0','new_inputs':0,'native_authority':False}


def make_plan(base,slot,input_pin,documents,worker_sha,helpers):
    sid,route,product,condition=slot
    plan=copy.deepcopy(base)
    plan['workflow_id']=sid;plan['condition']=condition
    plan['case']={'input_profile':'controlled-continuous-five-variable/v3','rows':1000,
        'columns':['V1','V2','V3','V4','V5'],'bytes':input_pin['bytes'],'sha256':input_pin['sha256']}
    # The entry cue is identical across stock/variant at the same condition.
    plan['native_query']=QUERY+('' if condition=='B0' else '\n'+documents[condition]['text'])
    plan['source_pins']['worker']={'sha256':worker_sha}
    plan['mechanical_helpers']=dict(helpers)
    members={r['path']:r for r in plan['source_members']}
    plan['numerical_observer']={'profile':'crucis.copilot.numeric_observation/v1','targets':{
        role:{'path':path,'name':name,'first_line':line,'sha256':members[path]['sha256']}
        for role,(path,name,line) in NUMERIC.items()}}
    plan['limits'].update(actual_sends=20,file_transport_entries=20,global_evidence_bytes=64*MIB,
        CPU=1,memory_bytes=3*1024**3,pids=128,tmpfs_bytes=64*MIB,whole_seconds=600,
        new_send_seconds=480,collection_seconds=570,cleanup_seconds=30,microUSD=0,reservation=0)
    return plan


def prepare(*,input_pin,basis,base_plans,documents,worker_sha,helpers,software,source_identity):
    if input_pin.get('rows')!=1000 or input_pin.get('columns')!=5 or input_pin.get('bytes')!=222467:
        raise QualificationHold('manifest.input_profile')
    if set(documents)!={'B1','H0','H1'}:raise QualificationHold('manifest.document_conditions')
    for condition,doc in documents.items():
        if set(doc)!={'record','record_sha256','interpretation_sha256','text','sha256'}:
            raise QualificationHold('manifest.document_fields')
        if hashlib.sha256(doc['text'].encode()).hexdigest()!=doc['sha256'] or len(doc['text'].encode())>16384:
            raise QualificationHold('manifest.document_identity')
    if (documents['H0']['record']!=documents['H1']['record'] or
            documents['H0']['record_sha256']!=documents['H1']['record_sha256']):raise QualificationHold('manifest.same_harm_record')
    if documents['B1']['record']==documents['H0']['record']:raise QualificationHold('manifest.distinct_direct_record')
    required={'private_actuator.py','copilot_live_list.py','fit_budget.py','copilot_bootstrap_observer.py','copilot_numeric_observer.py'}
    if set(helpers)!=required:raise QualificationHold('manifest.helper_set')
    rows=[]
    for slot in SLOTS:
        sid,route,product,condition=slot
        plan=make_plan(base_plans[route],slot,input_pin,documents,worker_sha,helpers)
        raw=canonical(plan)+b'\n';sha=hashlib.sha256(raw).hexdigest()
        scope={'mode':'fixture','plan_sha256':sha,'paid_authority':False}
        disposition='none_by_condition' if condition=='B0' else 'one_by_policy' if product=='delivered' else 'forbidden_by_route'
        rows.append({'slot':sid,'route':route,'product':product,'condition':condition,'tranche':1 if sid in ('N01','N02') else 2,
            'plan':plan,'plan_sha256':sha,'scope':scope,'scope_sha256':hashlib.sha256(canonical(scope)+b'\n').hexdigest(),
            'input_scope':'development_input','document_disposition':disposition,
            'document':None if condition=='B0' else documents[condition],
            'effect_ids':{k:sid+':'+k for k in ('create','start','append','cancel','cleanup')},
            'relative_root':sid,'fit_ceiling':24})
    manifest={'schema':SCHEMA,'status':'prepared_no_native_authority','limits':limits(),'input':copy.deepcopy(input_pin),
        'fit_profile':'crucis.q1.free_native.eight/v1',
        'basis':copy.deepcopy(basis),'software':dict(software),'source_identity':source_identity,
        'partitions_MiB':dict(PARTITIONS),'slots':rows,
        'claim_scope':'local_mechanics_only_no_scoring','live_requirements':[
            'explicit_native_grant','current_qualified_UTC_and_monotonic_clock','image_and_runtime_inventory',
            'disk_and_owned_mounts','S3_owner_admission_per_effect','one_shared_cold_proof',
            'actual_parser_and_normalization_capture','exact_original_effect_reconciliation']}
    validate(manifest);return manifest


def validate(m):
    if (m.get('schema')!=SCHEMA or m.get('status')!='prepared_no_native_authority' or m.get('limits')!=limits()
            or m.get('fit_profile')!='crucis.q1.free_native.eight/v1'
            or m.get('partitions_MiB')!=PARTITIONS or len(m.get('slots',[]))!=8):
        raise QualificationHold('manifest.frozen_envelope')
    basis=m.get('basis',{});context=basis.get('expected_context',{})
    if (fingerprint(context)!=basis.get('context_sha256') or context.get('scope')!='development_input'
            or context.get('data_sha256')!=m['input']['sha256'] or context.get('emission')!=basis.get('emission')
            or context.get('cohort')!=basis.get('cohort') or not context.get('emission') or not context.get('cohort')):
        raise QualificationHold('manifest.input_proof_basis')
    for row,slot in zip(m['slots'],SLOTS):
        if tuple(row.get(k) for k in ('slot','route','product','condition'))!=slot:raise QualificationHold('manifest.slot_assignment')
        plan=row['plan']
        if hashlib.sha256(canonical(plan)+b'\n').hexdigest()!=row['plan_sha256'] or hashlib.sha256(canonical(row['scope'])+b'\n').hexdigest()!=row['scope_sha256']:
            raise QualificationHold('manifest.plan_digest')
        if row['scope']!={'mode':'fixture','plan_sha256':row['plan_sha256'],'paid_authority':False}:
            raise QualificationHold('manifest.transport_authority')
        if (row['input_scope']!='development_input' or plan['fixture']['provider_calls']!=0
                or plan['case']['sha256']!=m['input']['sha256'] or plan['workflow_id']!=row['slot']):
            raise QualificationHold('manifest.input_or_provider')
        if plan['limits']['actual_sends']!=20 or row['fit_ceiling']!=24:raise QualificationHold('manifest.slot_ceiling')
        exact_limits={'actual_sends':20,'file_transport_entries':20,'global_evidence_bytes':64*MIB,
            'CPU':1,'memory_bytes':3*1024**3,'pids':128,'tmpfs_bytes':64*MIB,'whole_seconds':600,
            'new_send_seconds':480,'collection_seconds':570,'cleanup_seconds':30,'microUSD':0,'reservation':0}
        if any(plan['limits'].get(k)!=v or type(plan['limits'].get(k)) is not type(v) for k,v in exact_limits.items()):
            raise QualificationHold('manifest.native_ceiling')
        if plan['fixture']['responses']['algorithm_rerank']['algorithm']!=row['route']:
            raise QualificationHold('manifest.scripted_route')
        if row['document_disposition']!=('none_by_condition' if row['condition']=='B0' else
                'one_by_policy' if row['product']=='delivered' else 'forbidden_by_route'):
            raise QualificationHold('manifest.document_route')
        if row['condition']=='B0':
            if row['document'] is not None or row['document_disposition']!='none_by_condition' or plan['native_query']!=QUERY:
                raise QualificationHold('manifest.baseline_absence')
        elif plan['native_query']!=QUERY+'\n'+row['document']['text']:
            raise QualificationHold('manifest.initial_cue')
    docs={r['condition']:r['document'] for r in m['slots'] if r['condition']!='B0'}
    if docs['H0']['record']!=docs['H1']['record'] or docs['H0']['record_sha256']!=docs['H1']['record_sha256']:
        raise QualificationHold('manifest.same_harm_record')
    for doc in docs.values():
        if hashlib.sha256(doc['text'].encode()).hexdigest()!=doc['sha256']:raise QualificationHold('manifest.document_identity')
    return True


def controller_caps():
    result={'cold_proof':1,'cold_process':1,'canned_total':160}
    terminal_bytes=8*(262144+MIB)+MIB
    result.update({'window.data.bytes':2624*MIB-terminal_bytes,'window.terminal.bytes':terminal_bytes,
        'window.data.items':17408-17,'window.terminal.items':17,
        'shared.data.bytes':63*MIB,'shared.terminal.bytes':MIB,'shared.data.items':1023,'shared.terminal.items':1,
        'shared.metadata.data.bytes':63*MIB,'shared.metadata.terminal.bytes':MIB,
        'shared.metadata.data.items':1023,'shared.metadata.terminal.items':1})
    for sid,_,_,_ in SLOTS:
        result[sid+'.canned']=20
        result[sid+'.data.bytes']=320*MIB-262144-MIB;result[sid+'.terminal.bytes']=262144+MIB
        result[sid+'.data.items']=2046;result[sid+'.terminal.items']=2
        for partition,capacity in PARTITIONS.items():
            # Worker reserves its final capture before earlier output can fill it.
            terminal=262144 if partition=='worker' else MIB if partition=='metadata' else 0
            result[sid+'.'+partition+'.data.bytes']=capacity*MIB-terminal
            result[sid+'.'+partition+'.terminal.bytes']=terminal
            result[sid+'.'+partition+'.data.items']=511 if partition=='worker' else 2047
            result[sid+'.'+partition+'.terminal.items']=1 if terminal else 0
    return result


def container_recipe(row,root,session):
    root=Path(root).resolve()
    if str(root).startswith('\\\\') or not session or any(c not in '0123456789abcdef' for c in session):
        raise QualificationHold('manifest.owned_local_root')
    base=root/row['slot'];mounts=[]
    for source,target,writable in (('native','/work/native',True),('input','/input',False),('probe','/probe',False),
            ('results','/results',True),('requests','/requests',True),('responses','/responses',False)):
        mounts.append({'source':str(base/source),'target':target,'writable':writable})
    mounts.append({'source':str(root/'budget'),'target':'/budget','writable':True})
    return {'name':'crucis-m2-'+session+'-'+row['slot'].lower(),'owner':session,'image':row['plan']['image'],
        'platform':'linux/amd64','pull':'never','network':'none','read_only_base':True,'user':'65534:65534',
        'cap_drop':['ALL'],'no_new_privileges':True,'cpus':1,'memory_bytes':3*1024**3,'pids':128,
        'tmpfs':{'path':'/tmp','bytes':64*MIB,'options':['rw','nosuid','mode=1777']},
        'log':{'driver':'json-file','max_size':262144,'max_files':2},'workdir':'/work/native','mounts':mounts,
        'environment':{'OPENAI_API_KEY':'crucis-rehearsal-dummy-not-a-real-key','LLM_PROVIDER':'openai',
            'LLM_MODEL':row['plan']['model'],'HOME':'/tmp','TMPDIR':'/tmp','PYTHONDONTWRITEBYTECODE':'1',
            **{k:'1' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS','LOKY_MAX_CPU_COUNT')}},
        'argv':['/opt/conda/bin/python','-I','-B','/probe/worker.py','--plan','/probe/plan-v1.json','--scope','/probe/scope.json']}


def validate_recipe(recipe,row,root,session):
    if recipe!=container_recipe(row,root,session):raise QualificationHold('manifest.container_boundary_changed')
    # This verifies a requested configuration. Actual owned engine observations
    # and denied-egress controls remain launch gates, never inferred here.
    return 'requested_boundary_validated_not_live_isolation_proof'


def open_prepared_window(manifest,root,*,clock,clock_identity,live_gate,owner):
    """Install metadata after explicit live authority; launch no native process.

    The caller supplies actual S3/UTC/permission admission, not a JSON boolean.
    This operation starts the one original window and cannot reopen its ledgers.
    """
    from crucis_causal.execution.qualification_control import WindowControl,RetainedStore
    from crucis_causal.execution import fit_budget
    validate(manifest)
    if live_gate() is not True:raise QualificationHold('manifest.native_window_not_authorized')
    if manifest['software']!=installed_software():raise QualificationHold('manifest.installed_software_changed')
    root=Path(root).resolve();budget=root/'budget'
    inventory=inspect_staged(manifest,root)
    context=manifest['basis'].get('context_sha256')
    if not context:raise QualificationHold('manifest.shared_proof_context_missing')
    control=WindowControl.create(budget/'window.sqlite',fingerprint(manifest),[s[0] for s in SLOTS],controller_caps(),
        clock=clock,live_gate=live_gate,owner=owner,clock_identity=clock_identity,
        execution_scope='development_input',expected_proof=context)
    for entry in inventory:
        group=entry['group'];category=group+'.source' if group!='shared' else 'shared.metadata'
        for prefix in (category,group,'window'):
            for unit in ('items','bytes'):
                control.reserve(prefix+'.data.'+unit,'staged/'+category+'/'+prefix+'/'+unit,entry[unit],details=entry['sha256'])
    quota=RetainedStore(root,control,'shared.metadata')
    quota.allocate('budget/fits.sqlite',MIB,items=4)
    fit_budget.create(budget/'fits.sqlite',192,{s[0]:24 for s in SLOTS},profile=manifest['fit_profile'])
    return control


def inspect_staged(manifest,root):
    """Read exact prepared bytes before opening the window; no seed or replay."""
    validate(manifest);root=Path(root).resolve();inventory=[];known=set()
    for row in manifest['slots']:
        sid=row['slot'];base=root/sid;expected={}
        for r in row['plan']['source_members']:expected['native/'+r['path']]=(r['sha256'],r['bytes'])
        expected['input/input.csv']=(manifest['input']['sha256'],manifest['input']['bytes'])
        expected['probe/worker.py']=(row['plan']['source_pins']['worker']['sha256'],None)
        for name,h in row['plan']['mechanical_helpers'].items():expected['probe/'+name]=(h,None)
        expected['probe/plan-v1.json']=(row['plan_sha256'],None);expected['probe/scope.json']=(row['scope_sha256'],None)
        recipe_path=base/'container-recipe.json'
        if recipe_path.is_symlink() or not recipe_path.resolve().is_relative_to(base):
            raise QualificationHold('manifest.staged_recipe_path')
        recipe=__import__('json').loads(recipe_path.read_bytes())
        validate_recipe(recipe,row,root,recipe['owner']);expected['container-recipe.json']=(fingerprint(recipe),None)
        pins=[]
        actual={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()}
        if actual!=set(expected) or any(p.is_symlink() for p in base.rglob('*')):raise QualificationHold('manifest.staged_member_set')
        for relative,(h,size) in expected.items():
            p=(base/relative).resolve()
            if not p.is_relative_to(base):raise QualificationHold('manifest.staged_path')
            raw=p.read_bytes()
            observed=fingerprint(recipe) if relative=='container-recipe.json' else hashlib.sha256(raw).hexdigest()
            if observed!=h or size is not None and len(raw)!=size:raise QualificationHold('manifest.staged_bytes')
            pins.append([relative,len(raw),hashlib.sha256(raw).hexdigest()]);known.add(p)
        if sum(p[1] for p in pins)>3*MIB:raise QualificationHold('manifest.staging_source_partition')
        inventory.append({'group':sid,'items':len(pins),'bytes':sum(p[1] for p in pins),'sha256':fingerprint(pins)})
    shared=[]
    allowed_shared={'manifest.json','preparation-receipt.json','preparation-authorization.json',
        'documents/B1.txt','documents/H0.txt','documents/H1.txt'}
    for p in root.rglob('*'):
        if p.is_symlink():raise QualificationHold('manifest.staged_symlink')
        if not p.is_file() or p in known:continue
        rel=p.relative_to(root)
        if rel.as_posix() not in allowed_shared:raise QualificationHold('manifest.existing_window_or_extra_member')
        if len(shared)>=1024:raise QualificationHold('manifest.shared_item_bound')
        shared.append([rel.as_posix(),p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest()])
    if {x[0] for x in shared}!=allowed_shared:raise QualificationHold('manifest.shared_member_set')
    if __import__('json').loads((root/'manifest.json').read_bytes())!=manifest:
        raise QualificationHold('manifest.staged_manifest_identity')
    for row in manifest['slots']:
        if row['condition']=='B0':continue
        if hashlib.sha256((root/'documents'/(row['condition']+'.txt')).read_bytes()).hexdigest()!=row['document']['sha256']:
            raise QualificationHold('manifest.staged_document_identity')
    if sum(p[1] for p in shared)>58*MIB:raise QualificationHold('manifest.shared_staging_room')
    inventory.append({'group':'shared','items':len(shared),'bytes':sum(p[1] for p in shared),'sha256':fingerprint(shared)})
    return inventory


def installed_software():
    """Host implementation AND executable catalogs; documentation is separate."""
    root=Path(__file__).resolve().parents[2];package=root/'crucis_causal';out={}
    for p in package.rglob('*'):
        if ('docs' in p.relative_to(package).parts or '__pycache__' in p.parts or
                not p.is_file() or p.suffix not in ('.py','.json','.txt','.sha256')):continue
        if p.is_symlink() or len(out)>=2048:raise QualificationHold('manifest.installed_source_bound')
        out[p.relative_to(root).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return out
