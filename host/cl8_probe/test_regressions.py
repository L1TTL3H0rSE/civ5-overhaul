from pathlib import Path
import json
import unittest
from unittest.mock import patch
from host import memory_gate, disk_gate

from host.cl8_probe.regressions import inputs, missing_inputs, priority, timing_estimates


class Preparation(unittest.TestCase):
    def test_unit_requires_astra_before_native_start(self):
        paths=inputs(dict(name='unit-move'),Path('private'))
        astra=Path('private/host/work/r12/inputs/astra-cl0-20261010.Civ5Save')
        self.assertIn(astra,paths)
        with patch.object(Path,'is_file',lambda p:p!=astra):
            self.assertEqual(missing_inputs(paths),[str(astra)])

    def test_cl4_requires_ignored_inventory(self):
        paths=inputs(dict(name='cl4-a'),Path('private'))
        self.assertIn(Path('private/host/work/cl4/ui-inventory.json'),paths)

    def test_source_lua_fixtures_are_required_before_native_start(self):
        for name,fixture in [('cl2','host/cl2_probe/hud.lua'),
                             ('cl6-diplomacy','host/cl6_probe/two_introductions.lua')]:
            paths=inputs(dict(name=name),Path('private'))
            source=Path('private')/fixture
            self.assertIn(source,paths)
            with patch.object(Path,'is_file',lambda p:p!=source):
                self.assertEqual(missing_inputs(paths),[str(source)])

    def test_required_native_order(self):
        names=['trade-edit-full','unit-move','cl7-case-gold_unit','cl6-diplomacy','cl5-canonical']
        self.assertEqual(sorted(names,key=lambda n:priority(dict(name=n))),list(reversed(names)))

    def test_long_trade_reserve_uses_slowest_prior_measurement(self):
        estimate=timing_estimates({'results':[{'name':'trade-gift','seconds':2153}]},
                                 {'retained':[{'name':'trade-gift','seconds':1800}]})
        self.assertEqual(estimate['trade-gift'],2153)

    def test_deadline_is_opt_in_and_never_samples_or_writes_for_existing_callers(self):
        with patch.dict('os.environ', {}, clear=True), patch.object(Path, 'write_text') as write:
            memory_gate.check_deadline('legacy load')
            write.assert_not_called()

    def test_expired_budget_refuses_both_gates_before_sampling(self):
        environment={'CIV5_CL8_ADMISSION_DEADLINE':'10', 'CIV5_CL8_ADMISSION_EXPIRED':'receipt.json'}
        for gate in (memory_gate, disk_gate):
            with self.subTest(gate=gate.__name__), patch.dict('os.environ', environment, clear=True), \
                 patch('host.memory_gate.time.time', return_value=20), \
                 patch.object(Path, 'mkdir'), patch.object(Path, 'write_text') as write, \
                 patch.object(gate.subprocess, 'run') as sample:
                with self.assertRaisesRegex(TimeoutError, 'CL8 admission budget expired'):
                    gate.wait('load', Path('gate.jsonl'))
                sample.assert_not_called()
                self.assertEqual(json.loads(write.call_args.args[0])['status'], 'NOT RUN')

    def test_cl4_requires_files_referenced_by_inventory(self):
        inventory=dict(vpui_sources=[dict(source='source.lua',copy='copied.lua')],probe_sources=[],context_paths={'context':['context.lua']})
        with patch.object(Path,'is_file',return_value=True), patch.object(Path,'read_text',return_value=json.dumps(inventory)):
            paths=inputs(dict(name='cl4-a'),Path('private'))
        self.assertIn(Path('context.lua'),paths)
        with patch.object(Path,'is_file',lambda p:p!=Path('copied.lua')):
            self.assertEqual(missing_inputs(paths),['copied.lua'])


if __name__=='__main__': unittest.main()
