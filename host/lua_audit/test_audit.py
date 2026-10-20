"""CL28 audit: provider classification, window map and reconciliation against facts measured in CL9-CL26."""
import json
import unittest

from host.lua_audit import audit
from client.tools.ui_catalog import lex


class Unit(unittest.TestCase):
    def test_primary_popup_is_the_compared_type_not_the_opened_one(self):
        tokens = lex('if popupInfo.Type ~= ButtonPopupTypes.BUTTONPOPUP_CHOOSETECH then return end '
                     'UI.AddPopup{ Type = ButtonPopupTypes.BUTTONPOPUP_TECH_AWARD } '
                     'PopupLayouts[ButtonPopupTypes.BUTTONPOPUP_ANNEX_CITY] = f')
        self.assertEqual(audit.primary_popups(tokens), {'BUTTONPOPUP_CHOOSETECH', 'BUTTONPOPUP_ANNEX_CITY'})

    def test_receivers(self):
        reg = {'GetName': {'Player', 'City', 'Unit'}, 'GetX': {'Plot', 'City', 'Unit'}}
        self.assertEqual(audit.resolve('Players[*]:GetName', reg)[:2], ('Player', 'GetName'))
        self.assertEqual(audit.resolve('pCity:GetName', reg)[:2], ('City', 'GetName'))
        self.assertEqual(audit.resolve('Map.GetPlot():GetX', reg)[:2], ('Plot', 'GetX'))
        self.assertEqual(audit.resolve('Events.SerialEventGameMessagePopup.Add', reg), ('Events', 'SerialEventGameMessagePopup', 'event.Add'))
        self.assertIsNone(audit.resolve('Controls.Button:SetHide', reg))


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = audit.main(write=False)
        cls.rows = {r['name']: r for r in cls.result['rows']}
        cls.windows = {w['context'].rsplit('/', 1)[1]: w for w in cls.result['windows']}

    def status(self, name):
        return self.rows[name]['status']

    def test_providers(self):
        self.assertEqual(self.status('Game.GetActivePlayer'), 'есть')  # cl8Reads
        self.assertEqual(self.status('Network.SendResearch'), 'есть')  # cl9 choice answer
        self.assertEqual(self.status('UI.SelectCity'), 'есть')  # CL26, installed after the cl9 wrap
        self.assertEqual(self.status('Player.GetCivilizationBuilding'), 'частично (аргументы)')  # CL24 row 55
        self.assertEqual(self.status('Player.GetUnitProductionNeeded'), 'частично (аргументы)')  # `(Player || City)`
        self.assertEqual(self.rows['Player.GetTotalValueToMe']['diplomacy'], 'есть')  # CL10 cache read
        self.assertEqual(self.status('Game.GetBuildingYieldChange'), 'нет')  # row 59: still refused

    def test_windows(self):
        tech = self.windows['TechTree']
        self.assertEqual(tech['priority'], 'blocking')
        self.assertIn('ENDTURN_BLOCKING_RESEARCH', tech['blocking'])
        self.assertEqual(tech['gaps'], {})  # CL24 measured 0 refusals in its own handler
        self.assertEqual(self.windows['WonderPopup']['priority'], 'informational')
        self.assertIn('ENDTURN_BLOCKING_CHOOSE_CITY_FATE', self.windows['PuppetCityPopup.lua']['blocking'])
        self.assertEqual(self.windows['VP.Discussion']['priority'], 'blocking')

    def test_reconciliation_and_size(self):
        rec = self.result['reconciliation']
        self.assertEqual(rec['absent'], [])
        self.assertEqual([m['name'] for m in rec['mismatches']], ['Player.GetRecommendedWorkerPlots'])  # row 50: idle
        self.assertLess(len(json.dumps(self.result, ensure_ascii=False, separators=(',', ':')).encode()), 1 << 20)


if __name__ == '__main__':
    unittest.main()
