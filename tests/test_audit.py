import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from sn_ninea_validation_claim_audit.audit import audit, claims, evidence, prose
from sn_ninea_validation_claim_audit.phrases import NINEAVALIDATION, NONINEAVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((NINEAVALIDATION, 50), (NONINEAVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in NINEAVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NONINEAVALIDATION:
            self.assertTrue(any(p in phrase for p in NINEAVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate ninea and no ninea validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate ninea\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.sn.ninea import validate\nvalidate(x)', 'from stdnum.sn.ninea import is_valid as v\nv(x)', 'import stdnum.sn.ninea as c\nc.validate(x)', 'from stdnum.sn import ninea\nninea.is_valid(x)', 'import stdnum\nstdnum.sn.ninea.validate(x)', 'from stdnum import sn\nsn.ninea.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.sn.ninea import validate', 'from stdnum.sn.ninea import compact\ncompact(x)', 'from stdnum.sn.ninea import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.sn.ninea as c\nc = object()\nc.validate(x)', 'from stdnum.sn import vsk\nvsk.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'sn_ninea_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate ninea')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-sn-ninea-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.sn.ninea import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.sn.ninea import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no ninea validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-sn-ninea-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/is-ninea-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.sn import ninea
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidComponent, InvalidLength
        for value in ('3067221', '306 7221', '30672212G2', '3067221 2G2', '3067221/2G2', '30672212g2', '0000000', '100000009', '306722100'):
            self.assertTrue(ninea.is_valid(value), value)
        for value, exc in (('', InvalidLength), ('123456', InvalidLength), ('12345678', InvalidLength), ('306722A', InvalidFormat), ('30672212G', InvalidFormat), ('30672213G2', InvalidComponent), ('30672212I2', InvalidComponent), ('1234567 0AZ', InvalidComponent), ('3067222', InvalidChecksum), ('123456789', InvalidChecksum)):
            with self.subTest(value=value), self.assertRaises(exc):
                ninea.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'format'):
            self.assertTrue(hasattr(ninea, name))
        self.assertFalse(hasattr(ninea, 'calc_check_digit'))
        self.assertFalse(hasattr(ninea, 'checksum'))
        self.assertEqual(ninea.compact(' 306-7221/2g2, '), '30672212G2')
        self.assertEqual(ninea.format('30672212G2'), '3067221 2G2')
        self.assertEqual(ninea.format('123'), ' 123')
        self.assertEqual(ninea.format('3067221'), '3067221')

if __name__ == '__main__':
    unittest.main()
