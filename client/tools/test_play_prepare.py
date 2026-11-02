"""Portable preparation uses the real copy/identity/relocation path without native execution."""
import copy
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


    @unittest.skipUnless(os.environ.get('CIV5_TEST_MAP_SOURCE') and os.environ.get('CIV5_TEST_MAP_MODS'),
                         'requires explicit read-only qualified map inputs')
    def test_real_map_binding_survives_all_three_prepared_profiles(self):
        mods = Path(os.environ['CIV5_TEST_MAP_MODS'])
        qualified = Path(os.environ['CIV5_TEST_MAP_SOURCE'])
        originals = {}
        for name in ('c3c-profile.json', 'm2-profile.json'):
            real = json.loads((qualified / name).read_text())
            path = self.source / name
            profile = json.loads(path.read_text())
            for key in ('settings', 'file_availability', 'data_reads'):
                profile[key] = real[key]
            saved = real['settings']['UserSettings']['LastMapScript']
            logical = 'mods/' + Path(saved).relative_to(prepare.SOURCE_MODS).as_posix()
            size, digest = real['data_reads'][logical]
            expected = dict(path=logical, bytes=size, sha256=digest)
            # Both old runtime and old MODS prefixes would be rewritten by generic relocate.
            historical = {str(self.old / 'historical.Civ5Map'): expected,
                          str(prepare.SOURCE_MODS / 'historical.Civ5Map'): expected}
            profile.setdefault('provider_state', {})['map_source_bindings'] = historical
            path.write_text(json.dumps(profile))
            originals[path] = path.read_bytes()
        settings = self.mods.parent / 'UserSettings.ini'
        self.mods = mods
        with mock.patch.dict(os.environ, CIV5_C5H_USER_SETTINGS=str(settings)):
            calls = self.run_prepare()
        self.assertEqual(calls.call_count, 3)  # Pak/font subprocesses mocked; no runtime executed.
        for name in ('c3c-profile.json', 'm2-profile.json', 'sv-profile.json'):
            profile = json.loads((self.out / name).read_text())
            self.assertEqual(profile['provider_state']['map_source_bindings'], dict(historical, **{saved: expected}))
            self.assertEqual(profile['settings']['UserSettings']['LastMapScript'],
                             str(mods / Path(saved).relative_to(prepare.SOURCE_MODS)))
            self.assertNotIn(saved, profile['file_availability'])
        self.assertEqual(originals, {p: p.read_bytes() for p in originals})


@unittest.skipUnless(os.environ.get('CIV5_TEST_MAP_SOURCE') and os.environ.get('CIV5_TEST_MAP_MODS'),
                     'requires explicit read-only qualified map inputs')
class MapBindingTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads((Path(os.environ['CIV5_TEST_MAP_SOURCE']) / 'm2-profile.json').read_text())
        self.saved = self.profile['settings']['UserSettings']['LastMapScript']
        self.target = 'mods/' + Path(self.saved).relative_to(prepare.SOURCE_MODS).as_posix()
        self.mods = Path(os.environ['CIV5_TEST_MAP_MODS'])
        patch = mock.patch.object(prepare, 'MODS', self.mods)
        patch.start()
        self.addCleanup(patch.stop)

    def test_real_pin_and_input_immutability(self):
        before = copy.deepcopy(self.profile)
        bound = prepare.map_source_bindings(self.profile)[self.saved]
        actual = prepare.identity(self.mods / Path(self.saved).relative_to(prepare.SOURCE_MODS))
        self.assertEqual(bound, dict(path=self.target, bytes=actual['bytes'], sha256=actual['sha256']))
        self.assertEqual([bound['bytes'], bound['sha256']], self.profile['data_reads'][self.target])
        self.assertEqual(self.profile, before)
        self.profile['provider_state']['map_source_bindings'] = {self.saved: bound}
        self.assertEqual(prepare.map_source_bindings(self.profile), {self.saved: bound})

    def test_wrong_size_hash_missing_pin_and_unavailable_refused(self):
        for pin in ([1, self.profile['data_reads'][self.target][1]], [322258, '0' * 64], None):
            with self.subTest(pin=pin):
                changed = copy.deepcopy(self.profile)
                changed['data_reads'][self.target] = pin
                with self.assertRaises(AssertionError):
                    prepare.map_source_bindings(changed)
        self.profile['file_availability'][self.saved] = False
        with self.assertRaisesRegex(AssertionError, 'not qualified'):
            prepare.map_source_bindings(self.profile)

    def test_missing_local_file_refused(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.object(prepare, 'MODS', Path(root)):
            with self.assertRaises(FileNotFoundError):
                prepare.map_source_bindings(self.profile)

    def test_collision_refused(self):
        bound = prepare.map_source_bindings(self.profile)[self.saved]
        self.profile['provider_state']['map_source_bindings'] = {self.saved: dict(bound, sha256='0' * 64)}
        with self.assertRaisesRegex(AssertionError, 'conflicting'):
            prepare.map_source_bindings(self.profile)

    def test_source_boundary_and_traversal_refused(self):
        for saved in (str(prepare.SOURCE_MODS) + '-other/map.Civ5Map',
                      str(prepare.SOURCE_MODS / '../map.Civ5Map'), 'relative/map.Civ5Map'):
            with self.subTest(saved=saved):
                self.profile['settings']['UserSettings']['LastMapScript'] = saved
                with self.assertRaises((AssertionError, ValueError)):
                    prepare.map_source_bindings(self.profile)

    def test_resolved_target_cannot_escape_mods(self):
        local = self.mods / Path(self.saved).relative_to(prepare.SOURCE_MODS)
        resolve = Path.resolve
        def redirected(path):
            return self.mods.parent / 'outside.Civ5Map' if path == local else resolve(path)
        with mock.patch.object(Path, 'resolve', redirected):
            with self.assertRaisesRegex(AssertionError, 'escapes MODS'):
                prepare.map_source_bindings(self.profile)

    def test_malformed_existing_targets_refused(self):
        bound = prepare.map_source_bindings(self.profile)[self.saved]
        for target in ('D:/map.Civ5Map', 'mods/../map.Civ5Map', 'mods//map.Civ5Map',
                       'mods/map.Civ5Map:stream', 'mods/map.Civ5Map ', 'mods/map.Civ5Map.',
                       'mods\\map.Civ5Map'):
            with self.subTest(target=target):
                self.profile['provider_state']['map_source_bindings'] = {'opaque': dict(bound, path=target)}
                with self.assertRaises(AssertionError):
                    prepare.map_source_bindings(self.profile)

    def test_no_map_and_lua_do_not_add_binding(self):
        self.profile['settings']['UserSettings'].pop('LastMapScript')
        self.assertEqual(prepare.map_source_bindings(self.profile), {})
        self.profile['settings']['UserSettings']['LastMapScript'] = 'Maps/Continents.lua'
        self.assertEqual(prepare.map_source_bindings(self.profile), {})


if __name__ == '__main__':
    unittest.main()
