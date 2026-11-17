"""Read-only original-operation recovery; never invokes a verifier or worker."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from .proof_control import PROFILE
from .qualification_control import QualificationHold


def lookup(path,operation):
    path=Path(path).resolve()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        profile=db.execute('SELECT value FROM meta WHERE key=?',('proof_profile',)).fetchone()
        if profile is None or json.loads(profile[0])!=PROFILE:raise QualificationHold('proof.control_profile_unestablished')
        phase=db.execute('SELECT body,state,anchor,work_end,total_end,closing FROM proof_phases WHERE id=?',(operation,)).fetchone()
        if phase is None:return {'state':'not_observed','operation_id':operation}
        checks=db.execute('SELECT id,input_key,state,result,saved FROM proof_checks WHERE phase=? ORDER BY ordinal',(operation,)).fetchall()
        facts=db.execute('SELECT ordinal,kind,body,stamp FROM proof_facts WHERE phase=? ORDER BY ordinal',(operation,)).fetchall()
    return {'operation_id':operation,'body':json.loads(phase[0]),'state':phase[1],
        'anchor':phase[2],'work_end':phase[3],'total_end':phase[4],
        'closing':json.loads(phase[5]) if phase[5] else None,
        'checks':[{'check_key':r[0],'input_key':r[1],'state':r[2],
            'result':json.loads(r[3]) if r[3] else None,'saved':r[4]} for r in checks],
        'facts':[{'ordinal':r[0],'kind':r[1],'body':json.loads(r[2]),'stamp':r[3]} for r in facts]}
