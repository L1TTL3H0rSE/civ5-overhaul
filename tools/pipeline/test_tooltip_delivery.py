"""Harmless Python children and recorded diagnostics only; no game/compiler/GPU."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import struct
import runpy
import types
from unittest.mock import patch

import tooltip_delivery as delivery
import tooltip_job as job
import tooltip_results as results
import tooltip_route as route


class FakeExecutor:
    def __init__(self, pause_after=None):
        self.calls = []
        self.pause_after = pause_after

    def owner(self):
        return {'pid': 123, 'creation_filetime': 456, 'job': 'fake-only'}

    def run(self, command, cwd, env, directory, deadline, paused, storage_ok, phase):
        self.calls.append(phase)
        # Real harmless interpreter child: the production command builder is tested separately.
        child = subprocess.run([sys.executable, '-B', '-c', 'print("fixture child")'], capture_output=True, check=True)
        (directory/'stdout.txt').write_bytes(child.stdout)
        (directory/'stderr.txt').write_bytes(child.stderr)
        if phase == self.pause_after:
            (directory.parents[1]/'PAUSE').touch()
        return dict(exit=0, stop_reason=None, owned_children_gone=True, samples=1, elapsed_s=.01)


def accepted(manifest, phase, evidence, terminal):
    return dict(status='ACCEPTED', immutable_outputs=[], artifacts=[], differences=[])


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root/'source.txt'
        self.source.write_text('unchanged input')
        self.source_pin = route.identity(self.source)
        self.manifest = dict(candidate_id='candidate-a', run=str(self.root))

    def runner(self, executor=None, classifier=accepted):
        return delivery.Delivery(self.manifest, executor or FakeExecutor(),
                                 verifier=lambda m: route.match(self.source_pin), classifier=classifier,
                                 command_builder=lambda m, p: (['fixed-test-fixture', p], str(self.root), {}),
                                 configure=lambda m: None,
                                 measure=lambda m: dict(bytes=100, forecast_reserve_gib=5))

    def test_complete_fixed_route_has_no_intermediate_decisions(self):
        executor = FakeExecutor()
        report = self.runner(executor).run_phases()
        self.assertEqual(executor.calls, list(route.PHASES))
        self.assertEqual(report['status'], 'FIRST_SIX_MACHINE_COMPLETE')
        self.assertEqual(report['intermediate_decisions'], 0)
        self.assertIn('M3', report['unverified'])
        self.assertGreater(report['wall_seconds'], 0)

    def test_success_exit_with_missing_result_stops_dependents(self):
        def classify(m, phase, evidence, terminal):
            if phase == 'selftest':
                raise ValueError('missing mandatory actual artifact')
            return accepted(m, phase, evidence, terminal)
        executor = FakeExecutor()
        report = self.runner(executor, classify).run_phases()
        self.assertEqual(report['status'], 'FAILED')
        self.assertNotIn('vectors', executor.calls)

    def test_changed_input_invalidates_before_next_phase(self):
        def classify(m, phase, evidence, terminal):
            self.source.write_text('changed source')
            return accepted(m, phase, evidence, terminal)
        executor = FakeExecutor()
        report = self.runner(executor, classify).run_phases()
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertEqual(executor.calls, ['prep'])

    def test_pause_between_phases_and_resume_without_rerunning_completed(self):
        executor = FakeExecutor('build')
        report = self.runner(executor).run_phases()
        self.assertEqual(report['status'], 'PAUSED')
        (self.root/'PAUSE').unlink()
        resumed = FakeExecutor()
        self.assertEqual(self.runner(resumed).run_phases()['status'], 'FIRST_SIX_MACHINE_COMPLETE')
        self.assertEqual(resumed.calls, list(route.PHASES[2:]))

    def test_unknown_partial_attempt_is_not_restarted(self):
        (self.root/'evidence/prep').mkdir(parents=True)
        executor = FakeExecutor()
        self.assertEqual(self.runner(executor).run_phases()['status'], 'BLOCKED')
        self.assertEqual(executor.calls, [])

    def test_delayed_review_binds_exact_candidate_result_and_delta(self):
        def classify(m, phase, evidence, terminal):
            result = accepted(m, phase, evidence, terminal)
            if phase == 'selftest':
                result.update(status='REVIEW_REQUIRED', differences=['@stderr.txt'])
            return result
        executor = FakeExecutor()
        report = self.runner(executor, classify).run_phases()
        self.assertEqual(report['status'], 'REVIEW_REQUIRED')
        row = report['phases']['selftest']
        review = dict(candidate_id='candidate-a', run=str(self.root), reviewer='independent', worker='implementer',
                      phases={'selftest': dict(result_sha256=row['result_sha256'], differences=['@stderr.txt'],
                                               decision='ACCEPT', reason='Reviewed exact new diagnostic fixture')})
        wrong = dict(review, candidate_id='candidate-b')
        self.assertEqual(self.runner(classifier=classify).run_phases(wrong)['status'], 'REVIEW_REQUIRED')
        report = self.runner(classifier=classify).run_phases(review)
        self.assertEqual(report['status'], 'FIRST_SIX_MACHINE_COMPLETE')
        self.assertEqual(len(report['decisions']), 1)
        self.assertFalse(delivery.review_clears(review, self.manifest, 'selftest', {'status':'FAILED'}, row['result_sha256']))

    def test_mutated_saved_result_cannot_be_accepted_by_old_review(self):
        self.runner(FakeExecutor('build')).run_phases()
        (self.root/'PAUSE').unlink()
        path = self.root/'results/build.json'
        path.write_text(path.read_text()+' ')
        self.assertEqual(self.runner().run_phases()['status'], 'BLOCKED')

    def test_fixed_command_matrix_has_no_arbitrary_command_field(self):
        m = dict(source='D:/source', run='D:/run', root='D:/run/gates', play='D:/play', saves='D:/saves',
                 python={'path':sys.executable}, powershell={'path':'C:/test/pwsh.exe'})
        commands = {phase:route.command(m, phase)[0] for phase in route.PHASES}
        self.assertIn('--play3d-self-test', commands['play3dcpu'])
        self.assertIn('--self-test', commands['selftest'])
        self.assertIn('--m1', commands['m1'])
        self.assertIn('--m2', commands['m2'])
        self.assertNotIn('--incremental', commands['build'])
        self.assertTrue(any(p.endswith('prepare.ps1') for p in commands['prep']))
        self.assertEqual(route.PHASES[3:], ('play3dcpu','selftest','vectors','m1','sv','m2'))

    def test_recorded_diagnostics_preserve_unknown_deltas(self):
        path = Path(__file__).parent/'fixtures/tooltip/selftest.stderr.txt'
        data = path.read_bytes()
        expected = results.normalized(data, Path('stderr.txt'), self.root/'out')
        changed_space = data.replace(b'C 47.2, D 705.0', b'C 55.1, D 698.5')
        self.assertEqual(expected, results.normalized(changed_space, Path('stderr.txt'), self.root/'out'))
        self.assertNotEqual(expected, results.normalized(data+b'UNKNOWN new failure\n', Path('stderr.txt'), self.root/'out'))
        self.assertNotEqual(expected, results.normalized(data.replace(b'GB; PASS',b'GB; FAIL'), Path('stderr.txt'), self.root/'out'))

    def test_live_storage_census_tolerates_removed_temporary_files_only(self):
        stable = self.root/'stable.bin'
        stable.write_bytes(b'kept')
        temporary = self.root/'compile.obj.tmp'
        temporary.write_bytes(b'temporary')
        transient_dir = self.root/'compiler-temp'
        transient_dir.mkdir()
        def disappearing_walk(root):
            temporary.unlink()
            transient_dir.rmdir()
            yield str(root), ['compiler-temp'], ['stable.bin', 'compile.obj.tmp']
        with patch.object(route.os, 'walk', side_effect=disappearing_walk):
            self.assertEqual(route.storage({'storage_roots':[str(self.root)]})['bytes'], 4)
        # Access errors remain fatal; missing immutable inputs are checked separately.
        with patch.object(Path, 'lstat', side_effect=PermissionError('denied')):
            with self.assertRaises(PermissionError):
                route.storage({'storage_roots':[str(self.root)]})

    def test_conflict_access_denied_clears_only_a_verified_stale_entry(self):
        supervisor = job.WindowsJob.__new__(job.WindowsJob)
        supervisor.job, supervisor.conflict_probe, supervisor.process_observations = 1, None, []
        listed = subprocess.CompletedProcess([], 0, '"clang-cl.exe","123","Console","1","1 K"\n', '')
        absent = subprocess.CompletedProcess([], 0, '', '')
        with patch.object(job.subprocess, 'run', side_effect=[listed, absent]), \
             patch.object(job, 'live_job_membership', side_effect=[OSError(5, 'fixture access denied'), None]) as probe:
            self.assertIsNone(supervisor.conflicts('build'))
            self.assertEqual(probe.call_count, 2)
        self.assertEqual(supervisor.process_observations[0]['pid'], 123)
        self.assertIn('proved gone', supervisor.process_observations[0]['outcome'])
        for fresh, next_probe in ((listed, None), (absent, False), (absent, True), (absent, OSError(5, 'still inaccessible'))):
            with self.subTest(fresh=fresh.stdout, next_probe=str(next_probe)), \
                 patch.object(job.subprocess, 'run', side_effect=[listed, fresh]), \
                 patch.object(job, 'live_job_membership', side_effect=[OSError(5, 'fixture access denied'), next_probe]):
                with self.assertRaises(OSError):
                    supervisor.conflicts('build')

    def test_conflict_other_identity_errors_and_live_foreign_processes_still_stop(self):
        supervisor = job.WindowsJob.__new__(job.WindowsJob)
        supervisor.job, supervisor.conflict_probe, supervisor.process_observations = 1, None, []
        listed = subprocess.CompletedProcess([], 0, '"client.exe","123","Console","1","1 K"\n', '')
        with patch.object(job.subprocess, 'run', return_value=listed) as listing, \
             patch.object(job, 'live_job_membership', side_effect=OSError(6, 'unknown handle')):
            with self.assertRaises(OSError):
                supervisor.conflicts('selftest')
            self.assertEqual(listing.call_count, 1)
        with patch.object(job.subprocess, 'run', return_value=listed), \
             patch.object(job, 'live_job_membership', return_value=False):
            self.assertEqual(supervisor.conflicts('selftest'), 'foreign workload appeared')

    def test_partial_json_and_missing_cpu_output_fail_closed(self):
        with self.assertRaises(json.JSONDecodeError):
            results.normalized(b'{"results":', Path('m2-bridge-check.json'), self.root)
        evidence = self.root/'cpu'
        evidence.mkdir()
        (evidence/'stdout.txt').write_text('')
        (evidence/'stderr.txt').write_text('')
        with self.assertRaisesRegex(ValueError, 'CPU semantic'):
            results.classify(dict(play=str(self.root), run=str(self.root)), 'play3dcpu', evidence,
                             dict(exit=0, stop_reason=None, samples=1, owned_children_gone=True))

    def generation_inputs(self):
        host = self.root/'host'
        source = self.root/'candidate'
        source.mkdir()
        for index in range(2638):
            (source/(str(index)+'.txt')).write_text('harmless source inventory fixture')
        inventory = self.root/'source-inventory.json'
        route.write_new(inventory, dict(source_root=str(source), commit=route.SOURCE_BASE, source_files=route.source_files(source),
                                       branch='codex/fixture', approved_git_status=['?? fixture']))
        review = self.root/'source-review.json'
        route.write_new(review, {'status':'PASS_INDEPENDENT_SOURCE_REVIEW','source_inventory_sha256':route.sha(inventory),'findings':[]})
        p = host/'astra-focus-fixture-preparation-20261102'
        gp = host/'astra-focus-fixture-gate-preparation-20261102'
        gates = host/'astra-focus-fixture-gates-20261102'
        base = host/'playable-3d-da0f7ab-build-01'
        for folder in (p,gp,gates,base):
            folder.mkdir(parents=True)
        storage = self.root/'storage.json'
        route.write_new(storage, dict(budget_gib=100, scope_roots=[str(host)]))
        route.write_new(p/'prep-plan.json', dict(source_inventory_sha256='old candidate inventory', source_review_sha256='old candidate review',
                                              storage_admission_path=str(storage), storage_admission_sha256=route.sha(storage)))
        for file in (p/'prep-supervisor-candidate.py', gp/'prepare-gate.DISABLED.py', base/'build-supervisor-candidate.py'):
            file.write_text('# fixture only; never executed\n')
        route.write_new(p/'c5z-preparation-inputs-cl11.json', {})
        baseline = self.root/'accepted-display-init'
        baseline.mkdir()
        (baseline/'vectors').mkdir()
        (baseline/'sv-vectors').mkdir()
        (baseline/'stdout.txt').write_text('recorded fixture')
        for phase in route.PHASES[3:]:
            route.write_new(gates/(phase+'-plan.json'), {'comparison_baseline':dict(runtime_out=str(baseline),
                evidence=[{'path':str(baseline/'stdout.txt'),'sha256':route.sha(baseline/'stdout.txt')}])})
        return host, source, inventory, review, baseline

    def test_generated_manifest_freezes_actual_inputs_not_hand_entered_hashes(self):
        host, source, inventory, review, baseline = self.generation_inputs()
        target = self.root/'delivery'
        bundle = self.root/'cl30-fixture'
        bundle.mkdir()
        (bundle/'SHA256SUMS').write_text('inert bundle fixture')
        with patch.object(route,'HOST',host):
            path = route.generate(inventory,review,target,'tooltip-test', bundle_dir=bundle, powershell=sys.executable,
                                  bundle_tag=bundle.name, bundle_manifest_sha256=route.sha(bundle/'SHA256SUMS'))
        manifest = route.load(path)
        route.validate_manifest(manifest)
        self.assertEqual(manifest['source_files'],route.source_files(source))
        self.assertNotIn('commands',manifest)
        self.assertEqual(route.command(manifest, 'prep')[0][0], sys.executable)
        self.assertEqual(manifest['bundle'], route.identity(bundle/'SHA256SUMS'))
        self.assertEqual(Path(manifest['play']).name, bundle.name)
        self.assertEqual(manifest['bundle_tag'], bundle.name)
        # Host executables and bundle location are pinned, not silently re-resolved.
        (bundle/'SHA256SUMS').write_text('changed bundle fixture')
        with self.assertRaisesRegex(ValueError,'Changed/missing'):
            route.validate_manifest(manifest)
        (bundle/'SHA256SUMS').write_text('inert bundle fixture')
        # Changing a frozen baseline cannot be silently adopted by the existing manifest.
        (baseline/'stdout.txt').write_text('changed after freeze')
        with self.assertRaisesRegex(ValueError,'Changed/missing'):
            route.validate_manifest(manifest)

    def test_integrated_source_commit_and_full_count_remain_review_bound(self):
        host, source, inventory, review, _ = self.generation_inputs()
        (source/'new-main-runner.txt').write_text('preserved main infrastructure')
        doc = route.load(inventory)
        doc.update(commit='a'*40, source_files=route.source_files(source), source_file_count=2639,
                   approved_git_status=[])
        inventory.write_text(json.dumps(doc))
        bundle = self.root/'cl30-fixture'
        bundle.mkdir()
        (bundle/'SHA256SUMS').write_text('inert bundle fixture')
        def generate(target):
            return route.generate(inventory, review, self.root/target, 'tooltip-integrated',
                                  bundle_dir=bundle, powershell=sys.executable, bundle_tag=bundle.name,
                                  bundle_manifest_sha256=route.sha(bundle/'SHA256SUMS'))
        with patch.object(route, 'HOST', host):
            with self.assertRaisesRegex(ValueError, 'Source review must bind'):
                generate('unreviewed')
            review.write_text(json.dumps(dict(status='PASS_INDEPENDENT_SOURCE_REVIEW', findings=[],
                                              source_inventory_sha256=route.sha(inventory))))
            manifest = route.load(generate('reviewed'))
            self.assertEqual(manifest['source_commit'], 'a'*40)
            self.assertEqual(len(manifest['source_files']), 2639)
            self.assertEqual(manifest['git_status'], [])
            doc['source_file_count'] = 2638
            inventory.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError, 'inventory differs'):
                generate('wrong-count')
            doc['source_file_count'] = 2639
            doc['commit'] = 'main'
            inventory.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError, 'exact source commit'):
                generate('moving-ref')

    def test_new_bundle_requires_separate_expected_identity_and_actual_tag(self):
        bundle = self.root/'cl30-new'
        bundle.mkdir()
        (bundle/'SHA256SUMS').write_text('approved fixture manifest')
        expected = route.sha(bundle/'SHA256SUMS')
        self.assertEqual(route.bundle_inputs(bundle, bundle.name, expected)['bundle_tag'], bundle.name)
        for tag, digest in ((bundle.name, None), (bundle.name, '0'*64), ('cl30-other', expected),
                            ('../cl30-new', expected), ('cl30-r1', expected)):
            with self.subTest(tag=tag, digest=digest), self.assertRaises(ValueError):
                route.bundle_inputs(bundle, tag, digest)
        # Moving the published bytes never grants permission to replace their identity.
        self.assertEqual(route.PUBLISHED_BUNDLE_SHA,
                         'd40c77abdb33af30f657ff48b43bc764c1fb93a6fe972e5bed934f8b2b435116')
        pin = dict(path=str(bundle/'SHA256SUMS'), bytes=1, sha256=route.PUBLISHED_BUNDLE_SHA)
        with patch.object(route, 'identity', return_value=pin):
            self.assertEqual(route.bundle_inputs(bundle)['bundle'], pin)
        with self.assertRaisesRegex(ValueError, 'CL12 preparation'):
            route.bundle_inputs(self.root/'cl12', 'cl12', expected)

    def test_preparation_verifies_all_eighteen_files_before_output_junction(self):
        bundle = self.root/'cl30-new'
        bundle.mkdir()
        rows = []
        for index in range(18):
            path = bundle/('part'+str(index)+'.bin')
            path.write_bytes(('bundle fixture '+str(index)).encode())
            rows.append(route.sha(path)+'  '+path.name+'\n')
        sums = bundle/'SHA256SUMS'
        sums.write_text(''.join(rows))
        preparation = (Path(__file__).parent/'tooltip_prepare.ps1').read_text()
        script = preparation.split("@'\n", 1)[1].split("\n'@ |", 1)[0]
        verify = runpy.run_path(str(Path(__file__).parents[2]/'client/tools/play.py'))['verify']
        deployed = []
        module = types.SimpleNamespace(verify=verify, junction=deployed.append)
        env = dict(CIV5_C5H_BUNDLE_DIR=str(bundle), CIV5_PLAY_ROOT=str(self.root/'play'),
                   CIV5_C5H_BUNDLE=bundle.name, CIV5_C5H_EXPECTED_SUMS_SHA=route.sha(sums))
        def prepare():
            with patch.dict(sys.modules, play=module), patch.dict(os.environ, env):
                exec(script, {})
        prepare()
        self.assertEqual(deployed, [self.root/'play/out'])
        deployed.clear()
        # Older manifests could pin self-consistent impostor bytes; deployment still protects the published bundle.
        env['CIV5_C5H_BUNDLE'] = 'cl30-r1'
        with self.assertRaisesRegex(AssertionError, 'published cl30-r1 manifest identity'):
            prepare()
        self.assertEqual(deployed, [])
        env['CIV5_C5H_BUNDLE'] = bundle.name
        (bundle/'part17.bin').write_bytes(b'changed undeployed payload')
        with self.assertRaisesRegex(AssertionError, 'bundle file differs'):
            prepare()
        self.assertEqual(deployed, [])
        sums.write_text(''.join(rows[:17]))
        env['CIV5_C5H_EXPECTED_SUMS_SHA'] = route.sha(sums)
        with self.assertRaises(AssertionError):
            prepare()
        self.assertEqual(deployed, [])

    @unittest.skipUnless(os.name == 'nt', 'Preparation uses PowerShell on Windows')
    def test_preparation_source_pins_require_exact_unique_reviewed_bytes(self):
        shell = route.shutil.which('pwsh')
        if not shell:
            self.skipTest('PowerShell is unavailable')
        source = self.root/'candidate'
        source.mkdir()
        helper = source/'helper.py'
        helper.write_bytes(b'reviewed LF fixture\n')
        manifest = self.root/'manifest.json'
        manifest.write_text(json.dumps({'source_files':[route.identity(helper)]}))
        script = self.root/'check.ps1'
        script.write_text('''param($sourceRoot, $Manifest, $Preparation)
$ErrorActionPreference = 'Stop'
$delivery = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Preparation, [ref]$null, [ref]$null)
$functions = $ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -in @('Assert-Hash','Assert-ReviewedSource') }, $true)
foreach ($f in $functions) { Invoke-Expression $f.Extent.Text }
Assert-ReviewedSource 'helper.py'
''')
        def check():
            return subprocess.run([shell, '-NoProfile', '-NonInteractive', '-File', str(script), str(source),
                                   str(manifest), str(Path(__file__).parent/'tooltip_prepare.ps1')],
                                  capture_output=True, text=True)
        self.assertEqual(check().returncode, 0)
        helper.write_bytes(b'changed CRLF fixture\r\n')
        self.assertNotEqual(check().returncode, 0)
        pin = route.identity(helper)
        for rows in ([], [pin, pin]):
            manifest.write_text(json.dumps({'source_files':rows}))
            self.assertNotEqual(check().returncode, 0)

    @unittest.skipUnless(os.name == 'nt', 'Retained output identity requires a Windows junction')
    def test_retained_generation_preserves_candidate_name_and_evidence(self):
        host, source, inventory, review, _ = self.generation_inputs()
        name = 'tooltip-fixture-01'
        play = host/'play-cycle-20261101'/name/'cl30-r1'
        (play/'out').mkdir(parents=True)
        (source/'client').mkdir()
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(source/'client/out'), str(play/'out')],
                       check=True, capture_output=True)
        self.addCleanup((source/'client/out').rmdir)
        outputs = {}
        for filename in ('client.exe', 'build.json', 'r1_lua.dll'):
            (play/'out'/filename).write_text('inert retained output; never executed')
            outputs[filename] = route.identity(play/'out'/filename)
        evidence = {'prep':host/'tooltip-fixture-prep-evidence-01', 'build':host/'retained-build',
                    'gate-prep':host/'tooltip-fixture-gate-prep-evidence-01', 'play3dcpu':host/'retained-cpu'}
        for directory in evidence.values():
            directory.mkdir()
            for filename in ('receipt.json', 'resources.csv', 'stdout.txt', 'stderr.txt'):
                (directory/filename).write_text('retained evidence fixture')
        prep = host/'astra-focus-fixture-preparation-20261102/prepared-tooltip-fixture-receipt.json'
        prep.write_text('retained preparation fixture')
        independent = self.root/'independent-build-review.json'
        route.write_new(independent, {'status':'PASS'})
        accepted = self.root/'accepted-build.json'
        route.write_new(accepted, dict(status='BUILD_PASS_NATIVE_GATES_PENDING', outputs=outputs,
            source_inventory_sha256=route.sha(inventory), independent_review_path=str(independent),
            independent_review_sha256=route.sha(independent), terminal_sha256=route.sha(evidence['build']/'receipt.json')))
        build = host/'astra-focus-fixture-build-20261102'
        build.mkdir()
        route.write_new(build/'build-plan.json', {'environment':dict(CIV5_PLAY_ROOT=str(play),
            CIV5_PRIVATE_SAVES=str(host/(name+'-saves')))})
        cpu_path = host/'astra-focus-fixture-gates-20261102/play3dcpu-plan.json'
        cpu = route.load(cpu_path)
        cpu.update(source_inventory_sha256=route.sha(inventory), build_review_path=str(accepted),
            build_review_sha256=route.sha(accepted), build_receipt=str(evidence['build']/'receipt.json'),
            evidence=str(evidence['play3dcpu']), inventory_path=str(inventory), inventory_sha256=route.sha(inventory),
            prepared_gate_receipt_path=str(evidence['gate-prep']/'receipt.json'),
            prepared_gate_receipt_sha256=route.sha(evidence['gate-prep']/'receipt.json'))
        cpu_path.write_text(json.dumps(cpu))
        with patch.object(route, 'HOST', host):
            manifest = route.load(route.generate(inventory, review, self.root/'delivery', name, retained=True))
        route.validate_manifest(manifest)
        self.assertEqual(manifest['name'], name)
        self.assertEqual(manifest['root'], str(play/'runs/core/runs'/('gates-'+name)))
        self.assertEqual(manifest['imports']['prep']['prepared'], route.identity(prep))
        for phase, directory in evidence.items():
            self.assertEqual(manifest['imports'][phase]['receipt.json'], route.identity(directory/'receipt.json'))
        for filename, row in outputs.items():
            self.assertEqual(manifest['imports']['build'][filename], row)

    def test_retained_receipt_rejects_bad_binding_and_resource_rows(self):
        evidence = self.root/'retained'
        evidence.mkdir()
        terminal = dict(status='PROCESS_COMPLETE_SEMANTIC_REVIEW_REQUIRED',phase='prep',cwd=str(self.root),exit=0,stop_reason=None,
                        primary_frozen_before={'status':'PASS'},primary_frozen_after={'status':'PASS'},
                        input_before={'source_inventory_sha256':'source-a'},input_after={'source_inventory_sha256':'source-a'},
                        sample_count=1,elapsed_s=1)
        route.write_new(evidence/'receipt.json',terminal)
        (evidence/'resources.csv').write_text('system_commit_limit_bytes,system_committed_bytes,c_free_bytes,d_free_bytes,peak_process_bytes_job\n1,1,1,1,1\n')
        for name in ('stdout.txt','stderr.txt'):
            (evidence/name).write_text('')
        manifest=dict(run=str(self.root),source=str(self.root),refs={'source_inventory':{'sha256':'source-a'}},
                      imports={'prep':{name:route.identity(evidence/name) for name in ('receipt.json','resources.csv','stdout.txt','stderr.txt')}})
        with self.assertRaisesRegex(ValueError,'resource violation'):
            results.import_terminal(manifest,'prep',self.root)
        manifest['refs']['source_inventory']['sha256']='source-b'
        with self.assertRaisesRegex(ValueError,'another source'):
            results.import_terminal(manifest,'prep',self.root)

    def test_fresh_build_requires_header_link_and_exact_executable(self):
        source = self.root/'build-source'
        src, out = source/'client/src', source/'client/out'
        host = self.root/'build-host'
        src.mkdir(parents=True)
        out.mkdir()
        lua = host/'overlay/lua'
        lua.mkdir(parents=True)
        (src/'assets.cpp').write_text('recorded-command fixture source')
        (src/'test.h').write_text('required header')
        (out/'assets.obj').write_bytes(b'fixture object, never linked')
        (lua/'r1_lua.lib').write_bytes(b'fixture library')
        (out/'r1_lua.dll').write_bytes(b'fixture library')
        image = bytearray(256)
        image[:2] = b'MZ'
        struct.pack_into('<I',image,0x3c,128)
        image[128:132] = b'PE\0\0'
        struct.pack_into('<H',image,132,0x8664)
        struct.pack_into('<H',image,152,0x20b)
        (out/'client.exe').write_bytes(image)  # inert bytes; never executed
        fixture = route.load(Path(__file__).parent/'fixtures/tooltip/build-commands.json')
        def substitute(value):
            if isinstance(value,str):return value.replace('{SOURCE}',str(source)).replace('{HOST}',str(host))
            if isinstance(value,list):return [substitute(x) for x in value]
            if isinstance(value,dict):return {k:substitute(v) for k,v in value.items()}
            return value
        fixture = substitute(fixture)
        report = dict(completed=True,commands=[fixture['compile'],fixture['link']],
            objects={'assets':dict(source_sha256=route.sha(src/'assets.cpp'),sha256=route.sha(out/'assets.obj'),
                                   argv=fixture['compile']['argv'],include=fixture['include'])},
            inputs={str(p.relative_to(source/'client')):route.sha(p) for p in src.iterdir()},
            executable_sha256=route.sha(out/'client.exe'))
        report['inputs'].update({'r1_lua.lib':route.sha(lua/'r1_lua.lib'),'r1_lua.dll':route.sha(out/'r1_lua.dll')})
        path = out/'build.json'
        path.write_text(json.dumps(report))
        manifest = dict(source=str(source),play=str(source/'client'))
        with patch.object(results,'HOST',host):
            self.assertEqual(len(results.validate_build(manifest)),3)
            header = str((src/'test.h').relative_to(source/'client'))
            removed = report['inputs'].pop(header)
            path.write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError,'input set'):
                results.validate_build(manifest)
            report['inputs'][header] = removed
            report['commands'][-1]['name']='not-link'
            path.write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError,'compile/link'):
                results.validate_build(manifest)
            report['commands'][-1]['name']='link'
            path.write_text(json.dumps(report))
            (out/'client.exe').write_bytes(bytes(image)+b'stale replacement')
            with self.assertRaisesRegex(ValueError,'EXE does not match'):
                results.validate_build(manifest)

    def test_retained_cpu_cannot_cross_build_or_route_identity(self):
        old = self.root/'old-cpu'
        target = self.root/'imported-cpu'
        old.mkdir()
        target.mkdir()
        manifest=dict(source=str(self.root/'source'),run=str(self.root),root=str(self.root/'runtime'),
                      play=str(self.root/'play'),saves=str(self.root/'saves'),python={'path':sys.executable},
                      refs={'source_inventory':{'sha256':'source-a'}},
                      imports={'build':{'receipt.json':{'sha256':'accepted-build'}}})
        argv,cwd,_ = route.command(manifest,'play3dcpu')
        terminal=dict(phase='play3dcpu',command=argv,cwd=cwd,status='PROCESS_COMPLETE_SEMANTIC_REVIEW_REQUIRED',
                      exit=0,stop_reason=None,primary_frozen_before={'status':'PASS'},primary_frozen_after={'status':'PASS'},
                      input_before={'source_inventory_sha256':'source-a','build_receipt_sha256':'accepted-build'},
                      input_after={'source_inventory_sha256':'source-a','build_receipt_sha256':'accepted-build'},
                      sample_count=1,elapsed_s=.5)
        (old/'resources.csv').write_text('system_commit_limit_bytes,system_committed_bytes,c_free_bytes,d_free_bytes,peak_process_bytes_job\n'+
            ','.join(map(str,(20*1024**3,1024**3,50*1024**3,200*1024**3,1024**2)))+'\n')
        (old/'stdout.txt').write_text('PASS Play3D CPU self-test\n')
        (old/'stderr.txt').write_text('')
        for problem in ('build','phase','command','cwd'):
            bad=json.loads(json.dumps(terminal))
            if problem=='build':
                for key in ('input_before','input_after'):bad[key]['build_receipt_sha256']='different-build-same-source'
            elif problem=='command':bad['command'][-1]='--self-test'
            elif problem=='phase':bad['phase']='selftest'
            else:bad['cwd']=str(self.root/'other-runtime')
            (old/'receipt.json').write_text(json.dumps(bad))
            manifest['imports']['play3dcpu']={name:route.identity(old/name) for name in ('receipt.json','resources.csv','stdout.txt','stderr.txt')}
            with self.subTest(problem=problem),self.assertRaises(ValueError):
                results.import_terminal(manifest,'play3dcpu',target)


def job_fixture(directory, mode):
    """Executed only by this test, in its own harmless supervisor process."""
    directory = Path(directory)
    healthy = (1, 20*1024**3, 8*1024**3, 50*1024**3, 200*1024**3)
    calls = [0]
    def sample():
        calls[0] += 1
        if mode == 'resource' and (directory/'ready.json').exists():
            return (20*1024**3,20*1024**3,0,0,0)
        return healthy
    def conflicts():
        return 'directed foreign conflict' if mode == 'conflict' and (directory/'ready.json').exists() else None
    supervisor = job.WindowsJob('test-'+str(os.getpid()), sample=sample, conflicts=conflicts)
    route.write_new(directory/'owner.json', supervisor.owner())
    code = ('import subprocess,sys,json,os,time;'
            'p=subprocess.Popen([sys.executable,"-B","-c","import time;time.sleep(30)"]);'
            'open(sys.argv[1],"w").write(json.dumps([os.getpid(),p.pid]));time.sleep(30)')
    evidence = directory/'evidence'
    evidence.mkdir()
    terminal = supervisor.run([sys.executable,'-B','-c',code,str(directory/'ready.json')], directory,
                              dict(os.environ), evidence, 10, (directory/'PAUSE').exists, lambda:True, 'selftest')
    route.write_new(directory/'terminal.json', terminal)


@unittest.skipUnless(os.name == 'nt', 'Actual Windows Job Object wiring requires Windows')
class WindowsOwnershipTests(unittest.TestCase):
    def test_owned_child_and_descendant_stop_foreign_child_survives(self):
        for mode in ('resource','conflict','pause','owner-loss'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                unrelated = subprocess.Popen([sys.executable,'-B','-c','import time;time.sleep(30)'])
                supervisor = subprocess.Popen([sys.executable,'-B',__file__,'--job-fixture',directory,mode], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                try:
                    deadline = time.monotonic()+15
                    while not (root/'ready.json').exists() and supervisor.poll() is None and time.monotonic()<deadline:
                        time.sleep(.02)
                    self.assertTrue((root/'ready.json').exists(), supervisor.communicate(timeout=2) if supervisor.poll() is not None else 'no child')
                    if mode in ('pause','owner-loss'):
                        self.assertEqual(job.observe(route.load(root/'owner.json')), 'RUNNING')
                        if mode == 'pause':
                            (root/'PAUSE').touch()
                        else:
                            supervisor.terminate()
                    stdout, stderr = supervisor.communicate(timeout=15)
                    if mode != 'owner-loss':
                        self.assertEqual(supervisor.returncode, 0, (stdout,stderr))
                        terminal = route.load(root/'terminal.json')
                        self.assertTrue(terminal['owned_children_gone'])
                        self.assertIsNotNone(terminal['stop_reason'])
                    for pid in route.load(root/'ready.json'):
                        self.assertIsNone(job.process_identity(pid))
                    self.assertIsNone(unrelated.poll(), 'foreign process was stopped')
                    self.assertEqual(job.observe(route.load(root/'owner.json')), 'OWNER_GONE_NO_CHILDREN')
                finally:
                    if supervisor.poll() is None:
                        supervisor.terminate()
                        supervisor.wait(timeout=5)
                    unrelated.terminate()
                    unrelated.wait(timeout=5)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--job-fixture']:
        job_fixture(sys.argv[2], sys.argv[3])
    else:
        unittest.main()
