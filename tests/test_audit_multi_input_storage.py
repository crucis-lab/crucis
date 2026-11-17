"""MI05/MI10 partial retention reservations and immutable fixed-name files."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from test_audit_multi_input_control import fixture
from crucis_causal.execution.proof_phase import PhaseStorage
from crucis_causal.execution.qualification_control import QualificationHold


def caps(control,shared_bytes):
    # Controlled fixture ledger only; production caps are unchanged.
    with closing(control._db()) as db:
        for prefix in ('proof','shared','window'):
            db.execute('INSERT INTO caps VALUES (?,?)',(prefix+'.data.items',32))
            db.execute('INSERT INTO caps VALUES (?,?)',(prefix+'.data.bytes',shared_bytes if prefix=='shared' else 64*1048576))


class RetentionBoundaries(unittest.TestCase):
    def test_partial_reservations_survive_failed_preparation_without_new_effect(self):
        with TemporaryDirectory() as root:
            c,_,_=fixture(root,1);caps(c,0);target=Path(root)/'retained'
            with self.assertRaisesRegex(QualificationHold,'reservation_cap'):PhaseStorage(target,c,'original',1)
            prior=c.inspect()['used']
            self.assertEqual(prior['proof.data.items'],1)
            self.assertEqual(prior['proof.data.bytes'],1048576)
            self.assertEqual(prior['shared.data.items'],1)
            self.assertNotIn('shared.data.bytes',prior)
            self.assertFalse(target.exists())
            with self.assertRaises(QualificationHold):PhaseStorage(target,c,'original',1)
            self.assertEqual(c.inspect()['used'],prior)

    def test_item_bound_and_duplicate_write_cannot_replace_retained_bytes(self):
        with TemporaryDirectory() as root:
            c,_,_=fixture(root,1);caps(c,64*1048576)
            target=Path(root)/'retained';storage=PhaseStorage(target,c,'original',1)
            prior=c.inspect()['used']
            with self.assertRaisesRegex(QualificationHold,'retained_file_limit'):
                storage.write('source-0.bin',b'x'*(16*1048576+1),16*1048576)
            self.assertEqual(c.inspect()['used'],prior)
            self.assertFalse((target/'source-0.bin').exists())
            storage.write('source-0.bin',b'kept',16*1048576)
            reserved=c.inspect()['used']
            with self.assertRaises(FileExistsError):storage.write('source-0.bin',b'evil',16*1048576)
            self.assertEqual((target/'source-0.bin').read_bytes(),b'kept')
            self.assertEqual(c.inspect()['used'],reserved)


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
