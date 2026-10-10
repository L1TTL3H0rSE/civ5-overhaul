from contextlib import closing
from pathlib import Path
import tempfile
import unittest

from c3c_profile import option_fields, options_from_ini, rows


class ProfileTest(unittest.TestCase):
    def test_missing_option_is_not_zero(self):
        with self.assertRaises(KeyError):
            options_from_ini({}, {})

    def test_contract_mapping_covers_window_tuple(self):
        fields = list(option_fields())
        self.assertIn((['GetWindowResolution_Cached'], 'two', ['R.WindowResX', 'R.WindowResY']), fields)
        self.assertGreater(len(fields), 50)

    def test_snapshot_query_is_read_only(self):
        import sqlite3
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1] / 'out') as folder:
            path = Path(folder) / 'test.db'
            with closing(sqlite3.connect(path)) as db:
                db.execute('CREATE TABLE data(value)')
            with self.assertRaises(sqlite3.OperationalError):
                rows({'file': str(path)}, 'INSERT INTO data VALUES(1)')


if __name__ == '__main__':
    unittest.main()
