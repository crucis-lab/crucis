"""ST11 bounded offline CLI and no implied execution authority."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from q1_study_case import lane
from crucis_causal.q1_study import records
from crucis_causal.q1_study.__main__ import main


class ReleaseTests(unittest.TestCase):
    def test_inspection_needs_no_effect_ports_or_secret_discovery(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'fixture.json';path.write_bytes(records.dumps('StudyLaneSpec',lane()))
            with redirect_stdout(StringIO()) as output:self.assertEqual(main(['plan','StudyLaneSpec',str(path)]),0)
            self.assertIn('not_conferred',output.getvalue());self.assertIn('false',output.getvalue())
            path.write_bytes(path.read_bytes().replace(b'1.0.0',b'9.0.0'))
            with redirect_stdout(StringIO()):self.assertEqual(main(['inspect','StudyLaneSpec',str(path)]),1)
