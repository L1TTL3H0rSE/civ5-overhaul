"""Pure ledger/retry receipt checks; no native execution or filesystem cleanup."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from host.cl7_probe.regressions import tasks,result,deadline_records,retained_cl7,verify_inputs
from host.cl3_probe.run import REFUSAL_PATHS


class Receipts(unittest.TestCase):
    def test_preflight_requires_all_private_inputs_and_exact_copies(self):
        identity=dict(bytes=4,sha256='same')
        with patch.object(Path,'is_file',return_value=True),patch('host.cl7_probe.regressions.cl3.info',return_value=identity):
            verify_inputs(Path('root'))
        with patch.object(Path,'is_file',side_effect=[True,False]),patch('host.cl7_probe.regressions.cl3.info',return_value=identity):
            with self.assertRaisesRegex(ValueError,'R12 private input is required'):verify_inputs(Path('root'))
        with patch.object(Path,'is_file',return_value=True),patch('host.cl7_probe.regressions.cl3.info',side_effect=[identity,identity,identity,dict(identity,sha256='changed')]):
            with self.assertRaisesRegex(ValueError,'R12 private input differs'):verify_inputs(Path('root'))

    def test_complete_unique_matrix(self):
        source=Path('D:/civ5-cl6-20261011/cl6/r12-integration-tasks.json')
        matrix=tasks(Path('bundle'),Path('run'),json.loads(source.read_text()))
        self.assertEqual(len(matrix),123)
        self.assertEqual(len({r['name'] for r in matrix}),123)
        self.assertEqual(sum(r['name'].startswith('cl5-case-') for r in matrix),26)
        self.assertEqual(sum(r['name'].startswith('cl7-case-') for r in matrix),32)

    def test_unreachable_is_not_a_pass_and_both_receipts_required(self):
        good=dict(case='culture_bomb',status='NOT RUN',exit=0,error='measured absent')
        for summary,worker,code,expected in ((good,good,0,'NOT RUN'),(good,dict(good,status='PASS'),0,'FAIL'),
            (dict(good,status='PASS'),dict(good,status='PASS'),0,'PASS'),(good,good,1,'FAIL'),
            (good,dict(good,case='great_work'),0,'FAIL')):
            with patch.object(Path,'exists',return_value=True),patch('host.cl7_probe.regressions.cl3.read',side_effect=[dict(completed=True,results=[summary]),worker]),patch('host.cl7_probe.regressions.cl3.info',return_value={}):
                self.assertEqual(result('cl7-case-culture_bomb',Path('unused'),code)['status'],expected)
        with patch.object(Path,'exists',return_value=True),patch('host.cl7_probe.regressions.cl3.read',side_effect=[dict(completed=False,results=[good]),good]),patch('host.cl7_probe.regressions.cl3.info',return_value={}):
            self.assertEqual(result('cl7-case-culture_bomb',Path('unused'),0)['status'],'FAIL')

    def test_deadline_receipt_requires_actual_load_and_limit(self):
        row=dict(elapsed_ms=90100,limit_ms=90000,memory_measured=True,free_commit_mb=7000,cpu_busy_percent=96,cpu_interval_ms=123)
        with patch.object(Path,'exists',return_value=True),patch.object(Path,'read_text',return_value=json.dumps(row)):
            self.assertEqual(deadline_records(Path('unused')),[row])
        for bad in (dict(row,memory_measured=False),dict(row,elapsed_ms=89999),dict(row,cpu_busy_percent=101),dict(row,limit_ms=91000)):
            with patch.object(Path,'exists',return_value=True),patch.object(Path,'read_text',return_value=json.dumps(bad)):
                with self.assertRaises(ValueError):deadline_records(Path('unused'))

    def test_retained_vocabulary_requires_final_binary_and_receipt_hashes(self):
        binary=dict(path='bundle/civ5core64.dll',sha256='final')
        receipt=dict(path='worker/run.json',sha256='receipt')
        saved=dict(path='copy.Civ5Save',sha256='owner')
        worker=dict(case='great_work',status='PASS',exit=0,input=saved,input_unchanged=True)
        summary=dict(completed=True,binaries=[binary],results=[dict(case='great_work',status='PASS',exit=0,report=receipt)])
        with patch('host.cl7_probe.regressions.cl3.read',side_effect=[summary,worker]),patch('host.cl7_probe.regressions.cl3.info',side_effect=[receipt,saved,dict(path='summary')]):
            self.assertEqual(retained_cl7(Path('vocab'),None,[binary])['cl7-case-great_work']['status'],'PASS')
        with patch('host.cl7_probe.regressions.cl3.read',return_value=summary):
            with self.assertRaises(ValueError):retained_cl7(Path('vocab'),None,[dict(binary,sha256='changed')])
        with patch('host.cl7_probe.regressions.cl3.read',return_value=dict(summary,completed=False)):
            with self.assertRaises(ValueError):retained_cl7(Path('vocab'),None,[binary])

    def test_retained_refusal_requires_full_gameplay_snapshot_invariant(self):
        binary=dict(path='bundle/civ5core64.dll',sha256='final');receipt=dict(path='case/run.json',sha256='receipt')
        saved=dict(path='copy.Civ5Save',sha256='owner')
        worker=dict(case='great_work',status='PASS',exit=0,input=saved,input_unchanged=True,
            core=dict(commands=[dict(reply=dict(id=1,status='rejected'))]))
        summary=dict(completed=True,binaries=[binary],results=[dict(case='great_work',status='PASS',exit=0,report=receipt)])
        before={key:0 for key in REFUSAL_PATHS}
        for changed in (False,True):
            after=dict(before,players=int(changed))
            with patch('host.cl7_probe.regressions.cl3.read',side_effect=[summary,worker,before,after]),patch('host.cl7_probe.regressions.cl3.info',side_effect=[receipt,saved,{}, {}, {}]):
                if changed:
                    with self.assertRaises(ValueError):retained_cl7(Path('vocab'),None,[binary])
                else:
                    row=retained_cl7(Path('vocab'),None,[binary])['cl7-case-great_work']['refusal_state_checks'][0]
                    self.assertEqual(row['status'],'PASS');self.assertEqual(set(row['sections']),set(REFUSAL_PATHS))

    def test_archived_probe_must_equal_original_qualified_source(self):
        binary=dict(path='bundle/civ5core64.dll',sha256='final');receipt=dict(path='case/run.json',sha256='receipt')
        saved=dict(path='copy.Civ5Save',sha256='owner');source=dict(path='cases.py',bytes=5,sha256='source')
        worker=dict(case='great_work',status='PASS',exit=0,input=saved,input_unchanged=True)
        summary=dict(completed=True,binaries=[binary],probe_sources=[source],results=[dict(case='great_work',status='PASS',exit=0,report=receipt)])
        for changed in (False,True):
            archived=dict(source,path='archive/cases.py',sha256='changed' if changed else 'source')
            with patch('host.cl7_probe.regressions.cl3.read',side_effect=[summary,worker]),patch('host.cl7_probe.regressions.cl3.info',side_effect=[archived,receipt,saved,{}]):
                if changed:
                    with self.assertRaises(ValueError):retained_cl7(Path('vocab'),None,[binary],[dict(original=source,archived=archived)])
                else:
                    self.assertEqual(retained_cl7(Path('vocab'),None,[binary],[dict(original=source,archived=archived)])['cl7-case-great_work']['status'],'PASS')


if __name__=='__main__':unittest.main()
