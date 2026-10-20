"""LG1 window map on fake data: tech closure, projection, rule kinds, row order. python -B -m unittest stand.longgame.test_windows"""
import sqlite3
import unittest

from stand.longgame import windows as lg


def fake_graph():
    con = sqlite3.connect(':memory:')
    con.executescript('''create table Technologies(Type, Era, Cost);
        create table Technology_PrereqTechs(TechType, PrereqTech);
        insert into Technologies values ('A','ERA_ANCIENT',10),('B','ERA_CLASSICAL',20),('C','ERA_CLASSICAL',30),
            ('M','ERA_MEDIEVAL',100),('N','ERA_MEDIEVAL',40),('R','ERA_RENAISSANCE',200);
        insert into Technology_PrereqTechs values ('C','B'),('M','B'),('N','C'),('R','M'),('R','N');''')
    graph = lg.tech_graph(con)
    con.close()
    return graph


OWNER = dict(turn=100, start_turn=0, era='ERA_CLASSICAL', classical_known=('B',), beakers=10.0, growth=0.0, cost_scale=1.0)


def window(name, blocking=()):
    return dict(context='InGame/BulkUI/' + name, priority='blocking' if blocking else 'informational',
                blocking=list(blocking), popup_types=['BUTTONPOPUP_X'], native_raise={'BUTTONPOPUP_X': [{'function': 'f'}]})


class Windows(unittest.TestCase):
    def test_closure_skips_known_and_shares_prereqs(self):
        g = fake_graph()
        self.assertEqual(lg.closure('R', g, {'A', 'B'}), {'R', 'M', 'N', 'C'})
        self.assertEqual(lg.closure('B', g, {'A', 'B'}), set())

    def test_era_target_picks_cheapest_closure(self):
        # M costs 100; N needs C: 40 + 30 = 70 -> N
        self.assertEqual(lg.era_target('ERA_MEDIEVAL', fake_graph(), OWNER), (70.0, 'N'))

    def test_projection_linear_and_growth(self):
        self.assertEqual(lg.project(0, OWNER), 100)
        self.assertEqual(lg.project(95, OWNER), 110)
        grown = dict(OWNER, growth=0.1)  # 10 + 11 + 12.1 = 33.1 >= 33
        self.assertEqual(lg.project(33, grown), 103)

    def test_rule_kinds_and_row_order(self):
        rules = {
            'Seen': (79, 'seen', 95, 'c'), 'Tech': (72, 'tech', 'R', 'c'), 'Era': (83, 'era', 'ERA_MEDIEVAL', 'c'),
            'Now': (82, 'now', None, 'c'), 'Never': (76, 'never', None, 'c'),
            'Any': (83, 'anytech', 'M', 'c'), 'After': (70, 'after', ('Any', 5), 'c'), 'Every': (84, 'every', 37, 'c')}
        saves = {70: dict(have=['lab'], need='none'), 76: dict(have=[], need='NOT REACHABLE'),
                 72: dict(have=[], need='a lab')}
        lead = dict(OWNER, beakers=50.0)
        result = lg.build([window(n) for n in rules] + [window('Unknown')], rules, fake_graph(), OWNER, saves, lead, goal=111)
        turns = {w['window']: w['first_turn'] for w in result['windows']}
        # R: C30 + N40 + M100 + R200 = 370 -> 37 turns; Medieval via N: 7; M: 100 -> owner T110, lead AI T102
        self.assertEqual(turns, {'Seen': 95, 'Tech': 137, 'Era': 107, 'Now': 100, 'Never': None, 'Any': 102,
                                 'After': 107, 'Every': 111})
        self.assertEqual(result['not_reachable'], ['Never'])
        self.assertEqual(result['after_goal'], ['Tech'])
        self.assertEqual(result['unmapped'], ['Unknown'])
        self.assertEqual([r['row'] for r in result['rows']], [79, 82, 83, 70, 84, 72, 76])
        self.assertEqual([lg.covered(saves[r]) for r in (70, 72, 76)], [True, False, None])

    def test_every_rule_names_a_cl28_window(self):
        import json
        names = {lg.suffix(w['context']) for w in json.loads(lg.CL28.read_text(encoding='utf-8'))['windows']}
        self.assertEqual(set(lg.RULES), names)
        self.assertTrue(all(lg.RULES[n][0] in range(70, 85) for n in names))
        self.assertEqual(set(lg.SAVES), set(range(70, 85)))


if __name__ == '__main__':
    unittest.main()
