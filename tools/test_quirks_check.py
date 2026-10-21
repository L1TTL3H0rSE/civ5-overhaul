"""quirks_check: the real QUIRKS.md passes, broken tables are rejected.

python tools/test_quirks_check.py   (stdlib unittest)
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quirks_check as qc  # noqa: E402

HEAD = '| ' + ' | '.join(qc.HEADER) + ' |\n|' + '---|' * len(qc.HEADER) + '\n'
ROW = '| Q-%03d | exe | a.cpp:1 | оригинал | мы | нет — UI | правка, мал | отклонились (объявлено) |\n'


def table(*rows):
    return 'intro\n\n' + HEAD + ''.join(rows) + '\nafter\n'


class QuirksCheck(unittest.TestCase):
    def test_repository_file(self):
        errors, rows = qc.check((Path(__file__).resolve().parents[1] / 'QUIRKS.md').read_text(encoding='utf-8'))
        self.assertEqual(errors, [])
        self.assertGreaterEqual(len(rows), 9)

    def test_valid(self):
        errors, rows = qc.check(table(ROW % 1, ROW % 2))
        self.assertEqual(errors, [])
        self.assertEqual(qc.summary(rows)['size'], {'мал': 2})

    def assertRejected(self, text, fragment):
        errors, _ = qc.check(text)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_rejections(self):
        self.assertRejected('no table', 'header not found')
        self.assertRejected(table(ROW % 1, ROW % 1), 'duplicate ID')
        self.assertRejected(table(ROW % 1, ROW % 3), 'out of sequence')
        self.assertRejected(table((ROW % 1).replace('Q-001', 'Q-1')), 'Q-nnn')
        self.assertRejected(table((ROW % 1).replace('| exe |', '| EXE |')), 'layer')
        self.assertRejected(table((ROW % 1).replace('нет — UI', 'может быть')), 'gameplay')
        self.assertRejected(table((ROW % 1).replace('отклонились (объявлено)', 'сделано')), 'status')
        self.assertRejected(table((ROW % 1).replace('a.cpp:1', 'a|b')), 'columns')
        self.assertRejected(table((ROW % 1).replace('a.cpp:1', '')), 'empty column')
        self.assertRejected(HEAD.replace('---|', '-x-|', 1) + ROW % 1, 'separator')


if __name__ == '__main__':
    unittest.main()
