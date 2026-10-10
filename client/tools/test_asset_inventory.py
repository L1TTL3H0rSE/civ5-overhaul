"""A tiny original tree checks census, graph boundaries and deterministic artifacts."""
import hashlib
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

import asset_inventory as ai
from test_asset_formats import dds


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='c1-test-', dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.game = self.root / 'game'
        self.mods = self.root / 'mods'
        self.cache = self.root / 'cache'
        for path in (self.game, self.mods, self.cache):
            path.mkdir()
        self.corpus = ai.Corpus(dict(game=self.game, mods=self.mods, cache=self.cache))

    def put(self, root, name, data):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode() if isinstance(data, str) else data)
        return path

    def test_census_enabled_mods_and_stable_output(self):
        self.put(self.game, 'Assets/UI/FrontEnd.xml', '<Context/>')
        self.put(self.game, 'Assets/a.DDS', b'123')
        self.put(self.mods, 'active/a.dds', b'45')
        self.put(self.mods, 'inactive/b.dds', b'6789')
        files = ai.tree_files(self.game) + ai.tree_files(self.mods)
        mods = [dict(directory='mods/active', active=True, imports=[])]
        result = ai.inventory(self.corpus, files, mods, {})
        self.assertEqual(result['totals']['enabled_mods'], {'files': 1, 'bytes': 2})
        row = next(x for x in result['extensions'] if x['extension'] == '.dds')
        self.assertEqual((row['count'], row['bytes'], row['enabled_mod_count']), (3, 9, 1))
        a, b = self.root / 'a.json', self.root / 'b.json'
        ai.write_json(a, result)
        ai.write_json(b, ai.inventory(self.corpus, list(reversed(files)), mods, {}))
        self.assertEqual(a.read_bytes(), b.read_bytes())

    def test_graph_hidden_context_companion_and_tile_dependency(self):
        self.put(self.game, 'Assets/UI/FrontEnd.xml', '<Context><LuaContext FileName="MainMenu" Hidden="1"/><LuaContext FileName="Secret" Hidden="true"/></Context>')
        self.put(self.game, 'Assets/UI/MainMenu.xml', '<Context Font="Tiny"><Image Texture="T.dds"/></Context>')
        self.put(self.game, 'Assets/UI/MainMenu.lua', '-- "no.dds"\ninclude("Helper")\nlocal x="plain.dds"')
        self.put(self.game, 'Assets/UI/Helper.lua', '-- helper')
        self.put(self.game, 'Assets/UI/Secret.xml', '<Context><Image Texture="secret.dds"/></Context>')
        self.put(self.game, 'Assets/UI/Tiny.ggxml', '<glyphgen><textures><texture src="T.dds"/></textures></glyphgen>')
        self.put(self.game, 'Assets/UI/T.dds', dds(4, 2, 2, 8, b'00ab00cd', 2))
        self.put(self.game, 'Assets/UI/T-index.dds', dds(1, 1, 131072, 8, b'\1', 2))
        self.put(self.game, 'Assets/UI/plain.dds', dds(1, 1, 2, 8, b'x'))
        self.put(self.game, 'Assets/UI/plain-index.dds', b'not required for a plain DDS')
        files = ai.tree_files(self.game)
        assets = ai.make_assets(self.corpus, files, {}, [], [])
        graph = ai.closure(self.corpus, assets, {}, [], [], [], [], milestones_to_scan=('M1',))
        m = graph['milestones']['M1']
        self.assertIn('game/Assets/UI/T-index.dds', m['assets'])
        self.assertIn('game/Assets/UI/Helper.lua', m['assets'])
        self.assertNotIn('game/Assets/UI/Secret.xml', m['assets'])
        self.assertNotIn('game/Assets/UI/plain-index.dds', m['assets'])
        self.assertEqual(m['unresolved'], [])
        compact = ai.compact_closure(graph)
        self.assertEqual({compact['files'][i]['path'] for i in compact['milestones']['M1']['assets']}, set(m['assets']))
        self.assertEqual(m['candidate_bytes'], sum(assets[k]['size'] for k in m['assets']))
        self.corpus.manifest(self.root)
        manifest = json.loads((self.root / 'asset-manifest.json').read_text())
        row = next(r for r in manifest['files'] if r[1] == 'MainMenu.xml')
        self.assertEqual(row[3], hashlib.sha256((self.game / 'Assets/UI/MainMenu.xml').read_bytes()).hexdigest())

    def test_equal_priority_is_retained_and_nonimport_is_local(self):
        assets = {'game/a.dds': {'rank': 0}, 'mods/A/a.dds': {'rank': 300}, 'mods/B/a.dds': {'rank': 300},
                  'mods/C/a.dds': {'rank': -1}}
        names = {'a.dds': list(assets)}
        self.assertEqual(ai.resolve(assets, names, 'a.dds'), ['mods/A/a.dds', 'mods/B/a.dds'])
        self.assertEqual(ai.resolve(assets, names, 'a.dds', 'mods/C/view.xml'), ['mods/C/a.dds'])

    def test_lua_comments_literals_and_call_sites(self):
        data = b'-- include("bad")\nlocal s="SetTexture()"\ninclude("a--b")\nfunction IconLookup(x) end\nC:SetTexture(name)\n--[[ C:SetTexture("bad.dds") ]]\nlocal suffix=".dds"'
        refs, _ = ai.scan_references(data, 'lua')
        self.assertEqual(refs, {('include', 'a--b.lua')})
        self.assertEqual(ai.lua_asset_calls(data), [[5, 'SetTexture']])

    def test_cached_activation_is_not_directory_presence(self):
        self.put(self.mods, 'A/a.modinfo', '<Mod id="a" version="1"><Files><File import="1">icon.dds</File></Files></Mod>')
        self.put(self.mods, 'B/b.modinfo', '<Mod id="b" version="1"/>')
        path = self.cache / 'mods.db'
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE Mods (ModID TEXT, Version TEXT, Enabled INTEGER, Activated INTEGER)')
            db.executemany('INSERT INTO Mods VALUES (?,?,?,?)', [('a', '1', 1, 1), ('b', '1', 1, 0)])
            db.commit()
        rows = ai.active_mods(self.corpus, ai.tree_files(self.mods), path)
        self.assertEqual([r['active'] for r in rows], [True, False])

    def test_input_drift_and_output_cap_fail_closed(self):
        path = self.put(self.game, 'test.xml', '<Context/>')
        self.corpus.read(path)
        path.write_bytes(b'changed-size')
        with self.assertRaises(ValueError):
            self.corpus.check_unchanged()
        with self.assertRaises(ValueError):
            ai.write_json(self.root / 'too-large.json', 'x' * ai.LIMIT)
        self.assertFalse((self.root / 'too-large.json').exists())


if __name__ == '__main__':
    unittest.main()
