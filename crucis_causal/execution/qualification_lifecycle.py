"""Original-identity reconciliation over an installed, owner-guarded port.

No wire data selects the port or grants permission. The port is installed by
the actual S3 driver. A lost create/start/remove reply never calls it twice.
"""
from .qualification_control import QualificationHold,fingerprint


class OwnedLifecycle:
    def __init__(self,control,slot,recipe,port):
        self.control=control;self.slot=slot;self.recipe=dict(recipe);self.port=port
        if not all(recipe.get(k) for k in ('name','owner','image')):raise QualificationHold('owned.explicit_identity')

    def inspect(self):
        self.control._change(lambda db,m,now:True,active=False)
        result=self.port.inspect(self.recipe['name'])
        self.control._change(lambda db,m,now:True,active=False)
        if result.get('state')=='absent':
            if result!={'state':'absent','observation':'exact_owned_engine_not_found'}:
                raise QualificationHold('owned.absence_not_established')
            return result
        if (set(result)!={'state','id','name','owner','image','started'} or not result['id']
                or any(result[k]!=self.recipe[k] for k in ('name','owner','image'))
                or result['state'] not in ('created','running','exited') or type(result['started']) is not bool):
            raise QualificationHold('owned.identity_or_state_unknown')
        return result

    def _key(self,kind):return self.slot+':'+kind

    def _prior(self,kind):
        matches=[r for r in self.control.inspect()['effects'] if r[0]==self.slot and r[1]==kind]
        return matches[0] if matches else None

    def reconcile(self,kind):
        key=self._key(kind);value=self.inspect()
        if kind=='cleanup':
            established=value['state']=='absent';body={'kind':kind,'name':self.recipe['name'],'absent':True}
        else:
            established=value['state']!='absent' and (kind=='create' or value['started'])
            body={'kind':kind,'name':self.recipe['name'],'owner':self.recipe['owner'],
                'image':self.recipe['image'],'id':value.get('id')}
        if not established:return {'state':'unknown','identity':key,'observation':value}
        state=self.control.observe(key,'observed',fingerprint(body))
        return {'state':state,'identity':key,'observation':value}

    def create(self):
        if self._prior('create') is None and self.inspect()['state']!='absent':
            raise QualificationHold('owned.preexisting_name')
        if self.control.intend(self.slot,'create',self._key('create'))=='first_intent':
            self.port.create(dict(self.recipe))
        return self.reconcile('create')

    def start(self):
        prior=self._prior('create')
        if prior is None or prior[3]!='observed':raise QualificationHold('owned.create_not_reconciled')
        if self.control.intend(self.slot,'start',self._key('start'))=='first_intent':
            value=self.inspect()
            if value['state']!='created' or value['started']:raise QualificationHold('owned.unexpected_start')
            self.port.start(value['id'])
        return self.reconcile('start')

    def cleanup(self):
        if self._prior('create') is None:raise QualificationHold('owned.no_original_create_intent')
        if self.control.intend(self.slot,'cleanup',self._key('cleanup'))=='first_intent':
            value=self.inspect()
            if value['state']!='absent':self.port.remove(value['id'])
        return self.reconcile('cleanup')
