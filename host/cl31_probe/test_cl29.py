"""CL29 static checks: the core's CL29 provider lists against CL28's 70 own gaps of the blocking windows, and the probe's
policy rows and popup acceptance. Run: python -B -m unittest host.cl31_probe.test_cl29 (from the worktree root)."""
import json
import re
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = (ROOT/'host/core/lua_bridge_cl29.cpp').read_text(encoding='utf-8')
# Not closed, with the reason (mutations without a shared command, client gaps, UI routes of a mutation).
OPEN = {
    'UI.UpdateCityScreen': 'client gap (C4 provider list), not engine',
    'UI.ChangeStartDiploRepeatCount': 'client gap, not engine',
    'UI.AddPopup': 'client gap', 'UI.OnHumanDemand': 'client gap', 'UI.OnHumanOpenedTradeScreen': 'client gap',
    'City.ClearHiddenBuildings': 'mutation (CvCity hidden-building flags), no shared command',
    'City.SetBuildingHidden': 'mutation (CvCity hidden-building flags), no shared command',
    'Game.CityPurchaseProject': 'no shared command (CL7 city_purchase: units/buildings); refused with that reason',
    'Game.DoControl': 'control dispatch (CONTROL_*), no shared command',
    'Game.SelectedCitiesGameNetMessage': 'multi-city selection message, no shared command',
    'Player.DoBeginDiploWithHuman': 'mutation (opens AI diplomacy); stays refused in the window',
    'Player.DoTradeScreenOpened': 'answer route of the trade screen (R6), not a window read',
    'Network.SendLeagueEditName': 'custom league name, no shared command',
    'UI.SetRepeatActionPlayer': 'UI state of the DoBeginDiploWithHuman path (refused with it)',
    'Plot.IsVisibleEnemyUnit': 'already admitted by CL24 with a player-slot check (CL28 "partial (arguments)")',
}


def provided():
    names = set()
    for var in ('cl29ChoiceReadNames', 'cl29LeaderReadNames'):
        names.update(re.search(var + r'="([^"]*)"', SOURCE).group(1).split())
    block = re.search(r'cl29NetworkNames\[\]=\{(.*?)\};', SOURCE, re.S).group(1)
    names.update('Network.' + n for n in re.findall(r'"(\w+)"', block))
    names.update(('Game.CityPurchaseUnit', 'Game.CityPurchaseBuilding', 'City.ChooseProduction', 'UI.LookAt', 'UI.SetCityScreenViewingMode'))
    return names


def gaps():
    data = json.loads((ROOT/'stand/evidence/cl28-lua-api-audit.json').read_text(encoding='utf-8'))
    rows = {}
    for w in data['windows']:
        if w['priority'] != 'blocking': continue
        for names in w['gaps'].values():
            for n in names: rows.setdefault(n, []).append(w['context'].split('/')[-1])
    return rows


def coverage():
    own, mine = gaps(), provided()
    closed = sorted(n for n in own if n in mine)
    return dict(total=len(own), closed=closed, open={n: OPEN.get(n, 'NOT CLASSIFIED') for n in own if n not in mine},
                extra=sorted(n for n in mine if n not in own))


class Coverage(unittest.TestCase):
    def test_seventy_own_gaps(self):
        self.assertEqual(len(gaps()), 70)

    def test_every_gap_closed_or_classified(self):
        c = coverage()
        self.assertEqual([n for n, why in c['open'].items() if why == 'NOT CLASSIFIED'], [])
        self.assertEqual(len(c['closed']) + len(c['open']), 70)

    def test_extra_names_are_espionage_or_tooltip(self):
        # Provided beyond CL28's own gaps: none expected.
        self.assertEqual(coverage()['extra'], [])


def probe_module():
    sys.path.insert(0, str(Path(__file__).parent))
    import importlib, types
    sys.modules.setdefault('m4', types.SimpleNamespace(TRACE_SINCE='', mark=None, state_hash=None, drain_all=None))
    sys.modules.setdefault('common', types.SimpleNamespace(WORK=None, cl3=None))
    return importlib.import_module('cl29')


class Policy(unittest.TestCase):
    def test_choose(self):
        cl29 = probe_module()
        legal = dict(commands=[dict(type='city_raze', symbol='-', unit=5, x=-1, y=-1), dict(type='city_puppet', symbol='-', unit=5, x=-1, y=-1),
                               dict(type='archaeology_choice', symbol='-', unit=-1, x=2, y=-1), dict(type='archaeology_choice', symbol='-', unit=-1, x=1, y=-1)])
        self.assertEqual(cl29.choose(legal, dict(mandatory=dict(blocking_type=27)))['type'], 'city_puppet')
        self.assertEqual(cl29.choose(legal, dict(mandatory=dict(blocking_type=21)))['x'], 1)
        self.assertIsNone(cl29.choose(legal, dict(mandatory=dict(blocking_type=4))))


class PopupAcceptance(unittest.TestCase):
    def setUp(self):
        self.probe = probe_module()
        self.shown = dict(ok=True, listener_errors=[], refused={},
                          contexts={'EventChoicePopup': dict(calls=1, natives=4, errors=[], error_count=0, refused={})})

    def problem(self):
        return self.probe.delivery_problem(self.shown, 'EventChoicePopup', {'ok': True})

    def test_complete_consumer_census(self):
        self.assertIsNone(self.problem())

    def test_failed_or_absent_consumer_load(self):
        for load in (None, {'ok': False}):
            self.assertIsNotNone(self.probe.delivery_problem(self.shown, 'EventChoicePopup', load))

    def test_unknown_consumer(self):
        self.assertIsNotNone(self.probe.delivery_problem(self.shown, None, {'ok': True}))

    def test_dispatch_and_listener_errors(self):
        self.shown['ok'] = False
        self.assertIsNotNone(self.problem())
        self.shown.update(ok=True, listener_errors=['real handler failed'])
        self.assertIsNotNone(self.problem())

    def test_error_after_detail_list_cap(self):
        self.shown['contexts']['EventChoicePopup']['error_count'] = 1
        self.assertIsNotNone(self.problem())

    def test_missing_or_empty_native_chain(self):
        self.shown['contexts']['EventChoicePopup']['natives'] = 0
        self.assertIsNotNone(self.problem())
        self.shown['contexts'] = {}
        self.assertIsNotNone(self.problem())

    def test_native_refusal(self):
        self.shown['refused'] = {'Player.ChangeGold': 1}
        self.assertIsNotNone(self.problem())

    def splash(self, popup, consumer, mutation_context):
        # Historical calls must not count as a mutation in the current delivery.
        old = {'CityEventPopup': dict(calls=2, natives=10, names={'Player.AddNotification': 2})}
        new = {'CityEventPopup': dict(calls=3, natives=11, names={'Player.AddNotification': 2})}
        names = new.setdefault(mutation_context, dict(calls=1, natives=1, names={}))['names']
        names['Player.AddNotification'] = names.get('Player.AddNotification', 0) + 1
        value = dict(popup_name=popup, consumer=consumer, state_equal=False, delivery_ok=True, status='FAIL',
                     delivery=dict(names={'Player.AddNotification': 1}, contexts=self.probe.chain_delta(old, new)))
        with patch.object(self.probe, 'deliver', return_value=value), patch('builtins.print'):
            return self.probe.splash_census(None, None, 174, None)

    def test_q100_consumer_mutation(self):
        value = self.splash('BUTTONPOPUP_MODDER_7', 'CityEventPopup', 'CityEventPopup')
        self.assertEqual(value['status'], 'PASS')
        self.assertEqual(value['delivery']['contexts']['CityEventPopup']['names']['Player.AddNotification'], 1)
        self.assertIn('exact byte attribution not established', value['state_change'])

    def test_notification_from_unqualified_popup_or_listener_does_not_waive_state_change(self):
        for popup, consumer, mutation_context in (
                ('BUTTONPOPUP_GOODY_HUT_REWARD', 'GoodyHutPopup', 'GoodyHutPopup'),
                ('BUTTONPOPUP_UNKNOWN', None, 'CityEventPopup'),
                ('BUTTONPOPUP_MODDER_7', 'CityEventPopup', 'OtherListener')):
            with self.subTest(popup=popup, mutation_context=mutation_context):
                value = self.splash(popup, consumer, mutation_context)
                self.assertEqual(value['status'], 'FAIL')
                self.assertNotIn('state_change', value)


if __name__ == '__main__':
    print(json.dumps(coverage(), indent=1))
