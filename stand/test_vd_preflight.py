"""Focused, engine-free tests for the Vox Deorum preflight checker."""

import hashlib
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vd_preflight  # noqa: E402


SQL = """UPDATE CustomModOptions SET Value = 1 WHERE Name = 'IPC_CHANNEL';
UPDATE CustomModOptions SET Value = 1 WHERE Name like 'EVENTS_%';
"""


class VdPreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="vd-preflight-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sql = self.root / "VoxDeorum_Options.sql"
        self.sql.write_text(SQL, encoding="utf-8")
        self.db = self.root / "modded.db"
        database = sqlite3.connect(self.db)
        try:
            database.execute("CREATE TABLE CustomModOptions (Name TEXT, Value INTEGER)")
            database.executemany("INSERT INTO CustomModOptions VALUES (?, ?)", [
                ("IPC_CHANNEL", 1),
                ("EVENTS_PlayerDoTurn", 1),
                ("EVENTS_PlayerDoneTurn", 1),
            ])
            database.commit()
        finally:
            database.close()
        self.args = SimpleNamespace(
            host_exe=self.touch("host.exe", b"host"),
            vd_dll=self.touch("vd.dll", b"dll"),
            modded_db=str(self.db),
            localization_db=self.touch("localization.db", b"text"),
            game_dir=str(self.make_game_dir()),
            vd_options_sql=str(self.sql),
            fixture=None,
        )

    def touch(self, name, content):
        path = self.root / name
        path.write_bytes(content)
        return str(path)

    def make_game_dir(self):
        game = self.root / "game"
        game.mkdir()
        for dependency in vd_preflight.GAME_RUNTIME_FILES:
            path = game / dependency
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"runtime")
        return game

    def test_enabled_vd_options_are_read_and_inputs_are_unchanged(self):
        before = hashlib.sha256(self.db.read_bytes()).hexdigest()
        report = vd_preflight.build_report(self.args)
        after = hashlib.sha256(self.db.read_bytes()).hexdigest()

        self.assertEqual(report["preflight_status"], "PREREQUISITES_PRESENT_UNVERIFIED", report)
        self.assertEqual(report["database_readiness"]["status"], "READY")
        self.assertTrue(report["database_readiness"]["sqlite_opened_read_only"])
        self.assertEqual(before, after)
        readonly = sqlite3.connect(vd_preflight.sqlite_readonly_uri(self.db), uri=True)
        try:
            with self.assertRaises(sqlite3.OperationalError):
                readonly.execute("UPDATE CustomModOptions SET Value = 0 WHERE Name = 'IPC_CHANNEL'")
        finally:
            readonly.close()
        self.assertEqual(report["full_smoke_execution"], "NOT_RUN")
        self.assertEqual(report["unverified"]["dll_abi_compatibility"], "UNVERIFIED")

    def test_stock_database_without_custom_options_is_blocked(self):
        stock = self.root / "stock.db"
        database = sqlite3.connect(stock)
        try:
            database.execute("CREATE TABLE Technologies (ID INTEGER)")
        finally:
            database.close()
        self.args.modded_db = str(stock)

        report = vd_preflight.build_report(self.args)

        self.assertEqual(report["database_readiness"]["status"], "BLOCKED")
        self.assertIn("no CustomModOptions table", report["database_readiness"]["error"])
        self.assertFalse(report["prerequisites_ready"])
        self.assertEqual(report["full_smoke_execution"], "NOT_RUN")

    def test_missing_paths_and_disabled_required_events_are_blocked(self):
        database = sqlite3.connect(self.db)
        try:
            database.execute("UPDATE CustomModOptions SET Value = 0 WHERE Name = 'EVENTS_PlayerDoneTurn'")
            database.commit()
        finally:
            database.close()
        self.args.host_exe = str(self.root / "missing-host.exe")

        report = vd_preflight.build_report(self.args)

        self.assertIn(self.args.host_exe, report["missing_paths"])
        self.assertEqual(report["database_readiness"]["status"], "BLOCKED")
        self.assertFalse(report["prerequisites_ready"])
        self.assertEqual(report["full_smoke_execution"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
