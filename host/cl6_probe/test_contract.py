"""Read-only checks for the new bridge's public-member links and output scope."""
import json
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[2]


class Contract(unittest.TestCase):
    def test_pregame_readers_match_c4g_public_members(self):
        rows={r['name']:r for path in (ROOT/'client/spec').glob('m2-ui-surface-native-*.json')
              for r in json.loads(path.read_text())['rows'] if r.get('receiver_or_namespace')=='PreGame'}
        source=(ROOT/'host/core/lua_bridge_pregame.cpp').read_text()
        readers=re.findall(r'^ X\((\w+), (\w+)\(',source,re.M)
        self.assertEqual(len(readers),43)
        helpers={'GetMapSeed','GetSyncSeed','GetTurnTimer','GetEndTurnTimerLength'}
        self.assertEqual({name for name,_ in readers if name not in rows},helpers)
        for name,member in readers:
            if name in helpers:continue
            self.assertEqual(rows[name]['public_provider_member']['name'],member,name)

    def test_localization_names_unsupported_grammar(self):
        from host.cl6_probe.localization_audit import tokens,disposition
        self.assertEqual(list(tokens('{1:gender other?{2};}')),['2','1:gender other?{2};'])
        self.assertTrue(disposition('number #').startswith('implemented'))
        self.assertTrue(disposition('number #.#').startswith('CL6-01'))


if __name__=='__main__':unittest.main()
