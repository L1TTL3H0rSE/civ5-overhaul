"""Measurement verdicts cannot turn incomplete engine evidence into a PASS."""
import json
from pathlib import Path
import tempfile
import unittest

from stand.owner_game import load_result, journal_prefixes
from stand.check_owner_game import compare
from stand import pins


class LoadVerdict(unittest.TestCase):
    def test_repeat_requires_every_path_and_journal_prefix(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name); data={}
            for field in pins.PATHS:
                parent=data
                parts=field.split('.')
                for key in parts[:-1]: parent=parent.setdefault(key,{})
                parent[parts[-1]]=1
            for label in ('a','b'):
                d=root/label; d.mkdir(); snap=d/'snapshot.json'; snap.write_text(json.dumps(data))
                result=dict(mode='load',status='pass',injected=None,error=None,unsupported_calls={},snapshots=['snap_initial.json','snap_final.json'],
                    stages={s:'pass' if s in ('init','load','validate','command','snapshot','teardown') else 'skipped'
                            for s in ('init','create','load','validate','command','turn','snapshot','teardown')})
                (d/'result.json').write_text(json.dumps(result))
                (d/'commands.jsonl').write_text('')
                (d/'calls.jsonl').write_text('')
                (d/'snap_initial.json').write_text('{}');(d/'snap_final.json').write_text('{}')
                report=dict(status='PASS',run_dir=str(d),session=dict(host_exit_code=0,host_pid=1 if label=='a' else 2),journals={},turns=[dict(turn=139,snapshot=dict(path=str(snap)),
                    paths={p:'hash' for p in pins.PATHS},journal_prefixes={'calls.jsonl':dict(bytes=1,sha256='a')})])
                (d/'measurement.json').write_text(json.dumps(report))
            self.assertEqual(compare(root/'a',root/'b')['status'],'PASS')
            with self.assertRaisesRegex(AssertionError,'different fresh'):compare(root/'a',root/'a')
            data['map']=2;(root/'b/snapshot.json').write_text(json.dumps(data))
            with self.assertRaisesRegex(AssertionError,'map'):compare(root/'a',root/'b')
            data['map']=1;(root/'b/snapshot.json').write_text(json.dumps(data))
            report['turns'][0]['journal_prefixes']['calls.jsonl']['sha256']='changed'
            (root/'b/measurement.json').write_text(json.dumps(report))
            with self.assertRaisesRegex(AssertionError,'journal prefix'):compare(root/'a',root/'b')
    def test_journal_prefix_hashes_include_appends_but_not_pid_protocol(self):
        with tempfile.TemporaryDirectory() as name:
            path=Path(name); state={}
            (path/'calls.jsonl').write_bytes(b'a\n')
            (path/'protocol.jsonl').write_text('pid=1')
            a=journal_prefixes(path,state)
            self.assertEqual(a,journal_prefixes(path,state))
            (path/'calls.jsonl').write_bytes(b'a\nb\n')
            b=journal_prefixes(path,state)
            self.assertEqual(b,journal_prefixes(path,{}))
            self.assertNotEqual(a,b)
            self.assertEqual(list(b),['calls.jsonl'])
    def test_stages_exit_and_unsupported_are_independent_gates(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            result = dict(mode='load', status='pass', injected=None, error=None,
                stages={s: 'pass' if s in ('init','load','validate','snapshot','teardown') else 'skipped'
                        for s in ('init','create','load','validate','command','turn','snapshot','teardown')},
                snapshots=['snap_final.json'])
            (path/'snap_final.json').write_text('{}')
            (path/'result.json').write_text(json.dumps(result))
            self.assertEqual(load_result(path, 0, 1)['status'], 'PASS')
            self.assertNotEqual(load_result(path, 78, 1)['status'], 'PASS')
            result['stages']['load'] = 'skipped'
            (path/'result.json').write_text(json.dumps(result))
            self.assertNotEqual(load_result(path, 0, 1)['status'], 'PASS')
            result['stages']['load'] = 'pass'
            (path/'result.json').write_text(json.dumps(result))
            (path/'calls.jsonl').write_text('{"event":"unsupported","name":"missing"}\n')
            self.assertNotEqual(load_result(path, 0, 1)['status'], 'PASS')


if __name__ == '__main__':
    unittest.main()
