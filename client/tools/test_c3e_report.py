import json
from pathlib import Path
import tempfile
import unittest

from c3e_report import frontier_observation, ledger, vector_accounting


class C3eReportTest(unittest.TestCase):
    def test_frontier_keeps_nonempty_rows_and_caught_diagnostic(self):
        observed = frontier_observation([
            dict(api='Modding.GetMapFiles', context='S', results=[dict(type='table', value=[{'File':'map'}])]),
            dict(api='UI.GetMapPreview', context='S', diagnostic='UNKNOWN', results=[])])
        self.assertEqual([dict(context='S', rows=1)], observed['Modding.GetMapFiles']['table_results'])
        self.assertEqual('UNKNOWN', observed['UI.GetMapPreview']['diagnostics'][0]['diagnostic'])
        self.assertEqual('NOT RUN', observed['UI.GetScratchDeal']['status'])

    def test_support_does_not_hide_failed_eager_callback_or_unknown(self):
        routes = [str(i) for i in range(45)]
        sources = [dict(context=name, completed=True, environment_ref=i) for i, name in enumerate(routes)]
        sources.append(dict(context='ToolTips', completed=True, support_context=True, environment_ref=45))
        sources.append(dict(context='2', include=True, completed=False, environment_ref=2))
        tree = dict(type='Context', instance='0', initialized=True, hidden=False,
                    children=[dict(type='Context', instance=name, initialized=True, hidden=True, children=[])
                              for name in routes[1:]])
        result = ledger(sources, tree, dict(initialized=True),
                        [dict(api='Lua.callback', context='2', completed=False)],
                        [dict(api='provider', context='3')], routes)
        self.assertEqual(44, result['counts']['completed'])
        self.assertEqual(45, result['counts']['top_level_completed'])
        self.assertEqual(44, result['counts']['diagnostic_free'])
        self.assertEqual(0, result['counts']['callback_completed'])
        self.assertTrue(result['tooltip_support']['completed'])
        self.assertTrue(result['include_environment_verified'])
        with self.assertRaises(ValueError):
            ledger(sources, tree, {}, [], [], routes[:-1] + ['replacement'])

    def test_summary_cannot_turn_missing_or_wrong_actual_into_pass(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1] / 'out') as directory:
            root = Path(directory); spec = root/'spec'; output = root/'out'; spec.mkdir(); output.mkdir()
            summary = dict(vectors=[], PASS=481, FAIL=0, families={})
            for i in range(27):
                name = f'C2-F{i:02d}'
                vectors = [dict(id=f'{name}.{j}', expected={'value': j}) for j in range(18 if i < 22 else 17)]
                (spec/(name+'.json')).write_text(json.dumps(dict(vectors=vectors)))
                (output/(name+'.result.json')).write_text(json.dumps(dict(results=[dict(id=v['id'], actual=v['expected']) for v in vectors])))
                summary['vectors'].extend(dict(id=v['id'], status='PASS', errors=[]) for v in vectors)
                summary['families'][name] = dict(PASS=len(vectors), FAIL=0)
            (output/'summary.json').write_text(json.dumps(summary))
            self.assertEqual(481, vector_accounting(spec, output)['actual_outcomes'])
            summary['families']['C2-F00']['PASS'] = 0
            (output/'summary.json').write_text(json.dumps(summary))
            with self.assertRaises(ValueError):
                vector_accounting(spec, output)
            summary['families']['C2-F00']['PASS'] = 18
            (output/'summary.json').write_text(json.dumps(summary))
            path = output/'C2-F00.result.json'; changed = json.loads(path.read_text())
            changed['results'][0]['actual']['value'] = -1; path.write_text(json.dumps(changed))
            with self.assertRaises(ValueError):
                vector_accounting(spec, output)
            changed['results'].pop(); path.write_text(json.dumps(changed))
            with self.assertRaises(ValueError):
                vector_accounting(spec, output)


if __name__ == '__main__':
    unittest.main()
