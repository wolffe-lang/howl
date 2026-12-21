#!/usr/bin/env python3
"""The one write-out file projection does not change the oracle or other fields."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from writeout_policy import expect_howl

NAME = 'writeout-filename_effective-truncated'
RAW = json.loads((ROOT / 'tests/captures/writeout.json').read_text())['cases'][NAME]


class OutputPolicy(unittest.TestCase):
    def test_named_short_body_is_not_published(self):
        self.assertEqual(RAW['files'], {'body': '616263'})
        self.assertEqual(RAW['stdout'], '626f6479')
        self.assertEqual(RAW['status'], 18)
        retained = deepcopy(RAW)
        self.assertEqual(expect_howl(NAME, retained), dict(retained, files={}))
        self.assertEqual(retained, RAW)

    def test_other_rows_remain_exact(self):
        self.assertEqual(expect_howl('writeout-filename_effective-length', RAW), RAW)

    def test_changed_oracle_is_not_projected(self):
        for change in ({'status': 0}, {'files': {}}, {'files': {'body': 'ff'}},
                       {'files': {'body': '616263', 'unrelated': '41'}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                expect_howl(NAME, dict(RAW, **change))


if __name__ == '__main__':
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(OutputPolicy))
    print(('PASS' if result.wasSuccessful() else 'FAIL') + ' writeout-output-projection')
    sys.exit(not result.wasSuccessful())
