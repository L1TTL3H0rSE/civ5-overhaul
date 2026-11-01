"""Portable preparation uses the real copy/identity/relocation path without native execution."""
import hashlib
import json
import os
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

import c5h_prepare as prepare


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source, self.out = self.root / 'transferred-inputs', self.root / 'private/out'
        self.bundle, self.saves = self.root / 'bundle', self.root / 'saves'
        self.mods = self.root / 'assets/MODS'
        self.old = Path('E:/recorded-runtime/client/out')
        for folder in (self.source / 'core', self.bundle, self.mods, self.root / 'repo/stand/evidence'):
            folder.mkdir(parents=True)
        (self.root / 'repo/stand/evidence/c4t-m2.json').write_text('{"strategic_capture":{"camera":{}}}')
        (self.mods.parent / 'UserSettings.ini').write_text('Tutorial=0')
        self.owner = self.root / prepare.SAVE
        self.owner.write_bytes(b'qualified owner save')
        self.sha = hashlib.sha256(self.owner.read_bytes()).hexdigest()
        sums = []
        for name in prepare.DEPLOY:
            (self.bundle / name).write_bytes(name.encode())
            sums.append(hashlib.sha256(name.encode()).hexdigest() + '  ' + name)
        (self.bundle / 'SHA256SUMS').write_text('\n'.join(sums))
        identities = {}
        for name in ('database', 'localization', 'registry_identity', 'persisted_input', 'session'):
            path = self.source / 'core' / (name + '.db')
            if name == 'session':
                with closing(sqlite3.connect(path)) as db, db:
                    db.executescript('CREATE TABLE Mods(ModID TEXT, Version INTEGER, Activated INTEGER);'
                                     'CREATE TABLE ModFiles(ModID TEXT, Version INTEGER, EvaluatedPath TEXT);'
                                     'CREATE TABLE Unchanged(Value TEXT); INSERT INTO Unchanged VALUES("keep");'
                                     'INSERT INTO Mods VALUES("active",1,1),("inactive",1,0);')
                    db.executemany('INSERT INTO ModFiles VALUES(?,1,?)',
                        [('active', str(prepare.SOURCE_MODS / 'active/a.lua')), ('inactive', str(prepare.SOURCE_MODS / 'inactive/b.lua'))])
            else:
                path.write_bytes(name.encode())
            identities[name] = dict(path=str(self.old / 'core' / path.name), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        profile = dict(core=dict(bundle=str(self.old / 'core'), **{k: identities[k] for k in
                       ('database', 'localization', 'registry_identity')}),
                       m2_mod_registry={k: identities[k] for k in ('persisted_input', 'session')},
                       provider_state={'mods_database': identities['session']['path']})
        (self.source / 'm2-profile.json').write_text(json.dumps(profile))
        (self.source / 'c3c-profile.json').write_text(json.dumps({'database': identities['database']}))
        (self.source / 'm2-source-freeze.json').write_text('{"frozen":true}')
        self.before = {p: p.read_bytes() for p in self.source.rglob('*') if p.is_file()}

    def run_prepare(self):
        corpus = mock.Mock()
        corpus.read.side_effect = lambda p: p.read_bytes()
        with mock.patch.multiple(prepare, SOURCE=self.source, OUT=self.out, PLAY=str(self.out.parent),
                BUNDLE=self.bundle, PREFIXES={}, SAVE_SHA=self.sha, MODS=self.mods, REPO=self.root / 'repo',
                copy_file=shutil.copy2, write=lambda p, v: p.write_text(json.dumps(v)),
                Corpus=mock.Mock(return_value=corpus), augment=mock.Mock(), disk_gate=mock.Mock()), \
                mock.patch.dict(os.environ, CIV5_PRIVATE_SAVES=str(self.saves), CIV5_C5H_OWNER_SAVE=str(self.owner)), \
                mock.patch.object(prepare.subprocess, 'run') as native:
            prepare.main()
        return native

    def test_transferred_profiles_keep_hashes_and_relocate_original_root(self):
        native = self.run_prepare()
        profile = json.loads((self.out / 'm2-profile.json').read_text())
        self.assertEqual(profile['core']['database']['path'], str(self.out / 'core/database.db'))
        self.assertEqual(profile['core']['database']['sha256'], hashlib.sha256(b'database').hexdigest())
        self.assertEqual(profile['private_saves']['root'], str(self.saves))
        self.assertEqual((self.saves / 'imports' / prepare.SAVE).read_bytes(), self.owner.read_bytes())
        self.assertEqual(self.before, {p: p.read_bytes() for p in self.before})
        session = Path(profile['m2_mod_registry']['session']['path'])
        self.assertEqual(profile['provider_state']['mods_database'], str(session))
        self.assertEqual(profile['m2_mod_registry']['session']['sha256'], hashlib.sha256(session.read_bytes()).hexdigest())
        with closing(sqlite3.connect(session)) as db:
            self.assertEqual(db.execute('SELECT rowid,EvaluatedPath FROM ModFiles').fetchall(),
                [(1, str(self.mods / 'active/a.lua')), (2, str(prepare.SOURCE_MODS / 'inactive/b.lua'))])
            self.assertEqual(db.execute('SELECT * FROM Unchanged').fetchall(), [('keep',)])
            self.assertEqual(db.execute('SELECT * FROM Mods').fetchall(), [('active', 1, 1), ('inactive', 1, 0)])
        self.assertEqual((self.out / 'core/session.db').read_bytes(), self.before[self.source / 'core/session.db'])
        self.assertEqual(native.call_count, 3)  # only existing Pak/font preparation helpers

    def test_changed_owner_copy_is_rejected_before_publication(self):
        self.owner.write_bytes(b'changed')
        with self.assertRaisesRegex(AssertionError, 'input mismatch'):
            self.run_prepare()
        self.assertFalse((self.saves / 'imports' / prepare.SAVE).exists())

    def test_missing_source_profile_is_not_synthesized(self):
        (self.source / 'm2-profile.json').unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_prepare()
        self.assertFalse(self.out.exists())


if __name__ == '__main__':
    unittest.main()
