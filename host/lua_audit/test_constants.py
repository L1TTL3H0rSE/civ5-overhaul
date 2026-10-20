"""LA1 audit: constant-table providers, aliases, nil owners, and the facts measured at T134 (C5s Q3)."""
import json
import tempfile
import unittest
from pathlib import Path

from host.lua_audit import constants
from client.tools.ui_catalog import lex


class Unit(unittest.TestCase):
    def test_client_constant_builders(self):
        src = ('J constants() {\n    J c = J::object();\n    c["A"] = parseJson("{\\"X\\":1}");\n'
               '    const char *k[] = {"P", "Q"};\n    int v[] = {7, 9};\n'
               '    for (int i = 0; i < 2; ++i) c["B"][k[i]] = v[i];\n'
               '    for (int i = 0; i < 2; ++i) c["E"][k[i]] = 512 + i;\n'
               '    if (flag) {\n        c["B"]["R"] = 3;\n    }\n}\n')
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'x.cpp').write_text(src, encoding='utf-8')
            got = constants.client_constants(('x.cpp',), Path(d))
        self.assertEqual({k: v['value'] for k, v in got['B'].items()}, {'P': 7, 'Q': 9, 'R': 3})
        self.assertEqual(got['B']['R']['condition'], 'flag')
        self.assertEqual(got['A']['X']['value'], 1)
        self.assertEqual(got['E']['Q']['value'], 513)

    def test_aliases_and_locals(self):
        names, aliases = constants.file_locals(lex(
            'local PopupPriority = PopupPriority\nlocal P, Q = ButtonPopupTypes, Q.x\nfunction f(Keys) end'))
        self.assertEqual(aliases, {'PopupPriority': 'PopupPriority', 'P': 'ButtonPopupTypes'})
        self.assertIn('Keys', names)

    def test_nil_owner(self):
        dll, client = {'YieldTypes': {'YIELD_FOOD': 'YIELD_FOOD'}}, {'PopupPriority': {'InGameUtmost': dict(value=62, site='s', condition=None)}}
        contract = {'InGameUtmost': 62, 'SocialPolicy': 25}
        st = lambda t, k: constants.key_status(t, k, dll, client, {}, contract, None)
        self.assertEqual(st('PopupPriority', 'SocialPolicy')[2], 'client')  # exe table the client stands in for
        self.assertEqual(st('PopupPriority', 'Priority_GreatPersonReward')[2], 'original')  # not in the enumeration
        self.assertEqual(st('YieldTypes', 'YIELD_ENERGY')[2], 'original')  # the same DLL leaves it nil
        self.assertEqual(st('EndGameTypes', 'Culture')[0], 'нет (таблица)')


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = constants.main(write=False)
        cls.rows = {(x['table'], x['key']): x for x in cls.r['rows']}
        cls.windows = {w['context'].rsplit('/', 1)[1]: w for w in cls.r['windows']}

    def test_t134_facts(self):
        # C5s Q3.3: EUI TechTree.lua:702 queues at InGameUtmost; the client defines it (private_saves profile).
        self.assertEqual(self.rows[('PopupPriority', 'InGameUtmost')]['status'], 'есть')
        # The same stop waits in the blocking choosers: SocialPolicy priority is nil (EUI `local PopupPriority = PopupPriority`).
        self.assertIn('PopupPriority.SocialPolicy', self.windows['SocialPolicyPopup']['own'])
        self.assertIn('PopupPriority.SocialPolicy', self.windows['ChooseIdeology']['own'])
        self.assertEqual(self.rows[('ButtonPopupTypes', 'BUTTONPOPUP_CHOOSETECH')]['status'], 'есть')  # DLL CvLuaEnums

    def test_gaps_and_size(self):
        s = self.r['summary']
        self.assertEqual((s['client_gaps'], s['client_gaps_annotated'], s['ambiguous']), (65, 65, 3))
        self.assertTrue(all(m['status'] == 'есть' for m in self.r['context_methods']))
        self.assertLess(len(json.dumps(self.r, ensure_ascii=False, separators=(',', ':')).encode()), 1 << 20)


if __name__ == '__main__':
    unittest.main()
