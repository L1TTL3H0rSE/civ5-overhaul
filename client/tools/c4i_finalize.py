"""Assemble C4i's final evidence and requested status without changing old reports."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from c3g_check import BASELINE
from c4b_profile import OUT, REPO, identity
from c4i_report import ROLE, counts

STORAGE = Path('D:/civ5-c4i-20261012')
EVIDENCE = REPO / 'stand/evidence/c4i-m2.json'
STATUS = Path('C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/C4i/impl-status.md')
START = datetime.fromisoformat('2026-10-12T00:39:36+00:00').timestamp()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def gate_report():
    unique, logs = {}, []
    paths = [OUT / name for name in ('memory-gates.jsonl', 'disk-gates.jsonl')]
    for name in ('memory-gates.jsonl', 'disk-gates.jsonl'):
        paths.extend(STORAGE.rglob(name))
    for path in paths:
        if not path.is_file():
            continue
        logs.append(identity(path))
        for line in path.read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            if row['time'] >= START:
                unique[json.dumps(row, sort_keys=True)] = row
    rows = list(unique.values())
    admitted = [r for r in rows if not r['wait_seconds']]
    assert all(r.get('free_commit_mb', 6144) >= 6144 and r.get('free_c_gb', 10) >= 10 and
               r.get('free_d_gb', 60) >= 60 for r in admitted)
    return dict(distinct_observations=len(rows), waits=[r for r in rows if r['wait_seconds']],
        required=dict(free_commit_mb=6144, free_c_gb=10, free_d_gb=60),
        nominal_wait_seconds=sum(r['wait_seconds'] for r in rows), artifacts=logs,
        admitted_minima={k: min(r[k] for r in admitted if k in r)
                         for k in ('free_commit_mb', 'free_c_gb', 'free_d_gb')})


def regression_report(evidence):
    baseline = read(evidence['stages']['baseline']['sv-vectors']['artifact']['path'])
    expected = sorted((r['id'], r['status']) for r in baseline['vectors'])
    sv = [Path(evidence['stages']['baseline']['sv-vectors']['artifact']['path']),
          *OUT.glob('sv-vectors-c4i*.json')]
    by_build = {}
    for path in sv:
        result = read(path)
        assert len(result['vectors']) == 1068 and sorted((r['id'], r['status']) for r in result['vectors']) == expected
        by_build[result['executable']['sha256']] = dict(artifact=identity(path), **counts(result))
    checkpoints = []
    for path in sorted((OUT / 'c3g').glob('c4b-c4i*/checkpoint.json')):
        result = read(path)
        assert result['self_test_exit'] == 0 and result['vectors']['PASS'] == 707 and result['vectors']['FAIL'] == 0
        assert len(result['frames']) == 3 and all(r['sha256'] == BASELINE for r in result['frames'])
        sha = result['executable']['sha256']
        assert sha in by_build, ('successful build missing SV check', path, sha)
        checkpoints.append(dict(checkpoint=path.parent.name, executable_sha256=sha,
            artifact=identity(path), self_test='PASS', m1='707/707', frame_sha256=BASELINE, sv=by_build[sha]))
    return checkpoints


def cause(row):
    text = json.dumps([row.get('first_failure'), row.get('diagnostics'), row.get('source_error')])
    for needle, identifier in (
        ('CL6-LOCALIZATION-FLOAT', 'CL6-LOCALIZATION-FLOAT'),
        ('GameEvents', 'CL-C4G-GAMECORE-SURFACE'),
        ('IsVictory', 'CL-C4G-PREGAME'),
        ('MEASURE-C4G-MOTION', 'MEASURE-C4G-MOTION'),
        ('owner art override', 'CL-C4G-UI-SELECTION'),
        ('INCLUDE-SECOND-PASS', 'MEASURE-C4J-INCLUDE-SECOND-PASS'),
        ('IsPlayerKicked', 'CL-C4G-NETWORK-COMMANDS'),
        ('SESSION-REMOTE-WAIT', 'SESSION-REMOTE-WAIT'),
        ('C6', 'CL-C4G-WORLD-C6'),
        ('water resource', 'CL-C4G-WORLD-C6'),
        ('RequestYieldDisplay', 'CL-C4G-WORLD-C6'),
        ('localization', 'CL-C4G-LOCALIZATION'),
        ('rich-text', 'C4i-RICH-TEXT'),
        ('mixed', 'C4i-RICH-TEXT'),
        ('RegisterCallback', 'MEASURE-C4G-RECEIVER'),
        ('boolean value', 'MEASURE-C4G-RECEIVER'),
        ('ART-DATA', 'CL6-02 / MEASURE-C4J-ART-MODE'),
        ('Civ5Map', 'CL-C4G-MAPLOADER'),
    ):
        if needle in text:
            return identifier
    return 'C4i-DEFERRED-CONTEXTS' if row.get('deferred_reason') else 'C4i-OTHER-OBSERVED'


def coverage_signature(stage):
    return [(r['id'], r['complete'], r.get('chunk_completed'), r['source_status'], r['phases'])
            for r in stage['contexts']['ledger']]


def attempt_history():
    attempts = []
    for directory in sorted(OUT.glob('m2-c4i-*')):
        commands = directory / 'commands.json'
        if not commands.exists():
            continue
        calls = read(commands)
        core = [row for row in calls if row['name'] == 'core']
        if not core:
            continue
        row = dict(checkpoint=directory.name, exit=core[-1]['exit'], seconds=core[-1]['seconds'],
                   commands=identity(commands))
        for name in ('core.log', 'm2-core.json', 'm2-render.json', 'c4h-observed.json'):
            path = directory / name
            if path.exists():
                row[name] = identity(path)
        if (directory / 'c4h-observed.json').exists():
            observed = read(directory / 'c4h-observed.json')
            row['complete_contexts'] = observed['contexts']['complete']
            row['frames'] = len(observed['frames'])
        attempts.append(row)
    return dict(core_attempts=attempts,
        retained_build_manifests=[identity(p) for p in sorted(OUT.glob('build-c4i*.json'))],
        limits='Failed builds and core attempts are retained, not counted as passed runs. Exit 78 is CL6 float localization; the first T129 capture stopped on unqualified OneBounce after one frame.')


def final_evidence():
    evidence = read(EVIDENCE)
    final, repeat, resumed = (evidence['stages'][name] for name in ('final', 'repeat', 't129'))
    assert final['m1']['executable']['sha256'] == repeat['m1']['executable']['sha256'] == resumed['m1']['executable']['sha256']
    for stage in (final, repeat, resumed):
        assert stage['core']['load_success'] and stage['core']['close_success']
        assert stage['core']['core_sha256'] == '399c2bb6bdf26107debff9e5003a6b0b567a69de68754d3562685a539684b3c3'
        assert stage['core']['save_before'] == stage['core']['save_after'] == '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'
        assert stage['core']['lua_sha256'] == 'a97cb9f7047db619edc27d63360438b8f4dbd44a9930d7c17b3bf3e158ce288b'
        assert len([r for r in stage['core']['loaded_modules'] if r['name'].lower() == 'r1_lua.dll']) == 1
    vectors = read(final['c4-vectors']['artifact']['path'])
    assert len(vectors['vectors']) == 1840
    for group in ('launch_families', 'c4j_families'):
        for outcome in ('PASS', 'FAIL', 'NOT RUN'):
            final['c4-vectors'][group].setdefault(outcome, 0)
    assert vectors['executable_sha256'] == final['m1']['executable']['sha256']
    evidence['regressions_every_successful_build'] = regression_report(evidence)
    evidence['runtime_environment'] = dict(CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')
    evidence['final_build'] = dict(manifest=identity(OUT / 'build-c4i-motion.json'),
        executable=final['m1']['executable'], lua_import_library=identity(OUT / 'core/r1_lua.lib'))
    assert evidence['final_build']['lua_import_library']['sha256'] == '251b9159cc22a7aa2495fc902da4741a0facb224a34fa1e62cc565cb217838cf'
    evidence['attempt_history'] = attempt_history()
    evidence['animation_containment'] = read(OUT / 'c4i-animation-check.json')
    evidence['gates'] = gate_report()
    usage = sum(p.stat().st_size for p in STORAGE.rglob('*') if p.is_file())
    assert usage < 40 * 1024**3
    evidence['storage'] = dict(root=str(STORAGE), bytes=usage, gib=usage / 1024**3, limit_gib=40,
        policy='Own large run directories and previews on D: through junctions; no deletion or process termination')
    evidence['captures'] = dict(artifact=identity(OUT / 'c4i-captures.json'),
        preview_directory='host/work/astra/20261012-c4i/', owner_pixels='NOT VERIFIED until the Astra M2 reference')
    captures = read(OUT / 'c4i-captures.json')
    for name in ('t128', 't129', 'repeat'):
        capture = captures[name]
        evidence['captures'][name] = dict(frames=capture['frames'], within_run=capture['within_run'],
            within_run_pixels=capture['within_run_pixels'],
            values_snapshot=capture['values_snapshot'],
            unsupported_animation_branches=capture['unsupported_animation_branches'],
            core_date=capture['core'].get('hud_date'),
            independent_core_hud_values=capture['core']['state']['hud_values'],
            values_boundary='Core readback is not the contents of failed/default HUD labels',
            top_panel_labels=[dict(id=r['id'], text=r['text'], draw_status=r['draw_status'])
                for r in capture['visible_hud_controls'] if r['context'] == 'InGame/TopPanel' and r.get('text') is not None],
            date_controls=[r for r in capture['panels']['TopPanel']['stored_controls'] if r['id'] in ('CurrentDate', 'CurrentTurn')],
            visible_panel_counts={panel: len(value['visible_draw_controls']) for panel, value in capture['panels'].items()})
    evidence['repeatability'] = dict(fixed_lifecycle_signature_equal=coverage_signature(final) == coverage_signature(repeat),
        core_state_equal=final['core']['state'] == repeat['core']['state'],
        addin_root_outcomes_equal=[(r['id'], r['completed']) for r in final['addins']['ledger']] ==
                                 [(r['id'], r['completed']) for r in repeat['addins']['ledger']],
        pixels=captures['repeat_pixel_comparisons'],
        pixelwise_equal_all_three=all(r['changed_pixels'] == 0 for r in captures['repeat_pixel_comparisons']),
        boundary='All RGBA pixels compared without masking. C4i leaves supplied clock/provider state unchanged; native timing is unqualified. Stable own frames are not native acceptance.')
    groups = defaultdict(list)
    for row in final['contexts']['ledger']:
        if not row['complete']:
            groups[cause(row)].append(dict(id=row['id'], context=row['instance'],
                failure=row['first_failure'], diagnostics=row['diagnostics'], deferred=row.get('deferred_reason')))
    evidence['remaining_context_groups'] = dict(groups)
    final_by_id = {row['id']: row for row in final['contexts']['ledger']}
    resumed_groups = defaultdict(list)
    for row in resumed['contexts']['ledger']:
        previous = final_by_id[row['id']]
        if not row['complete'] and any(row[k] != previous[k] for k in ('complete', 'first_failure', 'diagnostics')):
            resumed_groups[cause(row)].append(dict(id=row['id'], context=row['instance'],
                failure=row['first_failure'], diagnostics=row['diagnostics'], t128_complete=previous['complete']))
    evidence['t129_changed_failure_groups'] = dict(resumed_groups)
    evidence['c4j'] = dict(contract_commits=['0f3ae4b', '8584c01', '9effd50', '0222ad5'],
        vfs=identity(OUT / 'c4i-vfs-profile.json'), art=identity(OUT / 'c4i-art-inputs.json'),
        conflict=read(OUT / 'c4i-art-contract-conflict.json'),
        scope='Only published client/spec contracts read; 75 new runtime vectors; expectations remain Python-only')
    evidence['additional_packed_source_gap'] = dict(artifact=identity(OUT / 'c4i-dlc04-inspection.json'),
        observation=read(OUT / 'c4i-dlc04-inspection.json')['reached_asset'])
    effects = read(Path(final['c4-vectors']['artifact']['path']).parent / 'm2-effects.json')
    maps = effects.get('map_reads', [])
    assert any(r.get('sha256') == 'cef5c38ba72832794fc33b38c45a10e9d6cedbd336e81066f49eb0a0f5c6a033' and
               r['decoded_header']['version'] == 12 and r['decoded_header']['width'] == 166 and
               r['decoded_header']['height'] == 118 for r in maps)
    evidence['absolute_map_preview'] = dict(status='EXECUTED', reads=maps,
        scope='Bounded C2-GAME-menu DATA decoder on the explicit absolute map path; native mounted-mod selection remains unmeasured')
    provider = OUT / 'm2-c4i-provider-final/cl6-binding-check.json'
    evidence['final_cl6_bindings'] = read(provider)
    assert evidence['final_cl6_bindings']['executable']['sha256'] == final['m1']['executable']['sha256']
    evidence['final_cl6_bindings']['artifact'] = identity(provider)
    evidence['dimensions'] = dict(
        execution='EXECUTED PARTIAL: actual shared CL6 and source-owned Lua; captures exit 2 with named unsupported paths and clean core close',
        repeatability='See same-build lifecycle comparison, all three frame hashes per run and unmasked pixel difference',
        bounded_conformance=dict(c4=counts(vectors), total=1840, owner_pixels='NOT VERIFIED until the Astra M2 reference'),
        coverage=dict(contexts=final['contexts']['complete'], denominator=125,
            addins_executed=final['addins']['executed'], addins_root_completed=final['addins']['completed'], addin_denominator=22,
            completed_roots_without_observed_descendant_failures=final['addins']['completed_roots_without_observed_descendant_failures'],
            full_addin_lifecycle='NOT VERIFIED; descendant failures remain explicit'))
    evidence['review'] = dict(kind='IMPLEMENTER and Ponytail self-review, not independent native acceptance',
        scope='Shared callers and source selection, provider boundaries, unchanged expected vectors, full fixed ledger, M1/SV regressions, and retained frame readback',
        timing_limit='Frame intervals include large trace serialization; native cadence and accepted-frame phase are NOT VERIFIED')
    evidence['review']['visual'] = read(OUT / 'c4i-visual-review.json')
    evidence['role_boundary'] = ROLE
    evidence['status'] = 'PARTIAL'
    evidence['recorded_utc'] = datetime.now(timezone.utc).isoformat()
    data = json.dumps(evidence, ensure_ascii=False, separators=(',', ':')) + '\n'
    assert len(data.encode('utf-8')) <= 1 << 20
    EVIDENCE.write_text(data, encoding='utf-8')
    return evidence


def status_text(evidence):
    final = evidence['stages']['final']
    c4 = final['c4-vectors']
    lines = ['STATUS: PARTIAL',
        f"in-game contexts {final['contexts']['complete']} complete of 125; addins {final['addins']['executed']} of 22 executed, {final['addins']['completed']} completed; C4 vectors {c4['PASS']}/{c4['FAIL']}/{c4['NOT RUN']} of {c4['total']}; SV 1068 kept; M1 707/707 kept", '',
        'C4i, IMPLEMENTER 14a, codex/C4i. The 125/125 and 22/22 completion targets are not achieved.',
        'Addin completed means the unchanged C4h root-chunk count. Descendant/callback failures are not hidden; full addin lifecycle acceptance is NOT VERIFIED.', '',
        f"Completed roots without observed root/descendant failures: {final['addins']['completed_roots_without_observed_descendant_failures']} of 22. This does not exercise every possible callback.", '',
        '| Checkpoint | Complete / 125 | Attempted | Addins executed / 22 | Root chunks complete |',
        '|---|---:|---:|---:|---:|']
    for name, stage in evidence['stages'].items():
        lines.append(f"| {name} | {stage['contexts']['complete']} | {stage['contexts']['attempted']} | {stage['addins']['executed']} | {stage['addins']['completed']} |")
    lines += ['', 'CL6 providers and actual values:', json.dumps(evidence['final_cl6_bindings'], ensure_ascii=False), '',
        'Engine mod registry is its three actual rows; the nine-active UI DATA profile is separately qualified by C4j. Native activation chronology remains CL6-03 / MEASURE-C4J-ACTIVATION.',
        'C4 launch families (1765): ' + json.dumps(c4['launch_families']) + '; new C4j families (75): ' + json.dumps(c4['c4j_families']) + '.',
        'Two inherited UV failures are fixed; pre-init execution is measured on a real loaded checkpoint. Live-unit/minimap fixture prerequisites are NOT RUN, not repaired by stubs.',
        'Two C4j failures are the Under Construction / UnderConstruction contract conflict (141 selector nodes; diagnostic-only relabelling reproduces the alternate hash). Expectations are unchanged.', '',
        'Execution / repeatability / bounded conformance / coverage:', json.dumps(evidence['dimensions'], ensure_ascii=False),
        json.dumps(evidence['repeatability'], ensure_ascii=False), '', 'Remaining fixed-ledger contexts grouped by cause:']
    for name, rows in evidence['remaining_context_groups'].items():
        lines += ['', name + ': ' + ', '.join(str(r['id']) for r in rows), json.dumps(rows, ensure_ascii=False)]
    lines += ['', 'T129 changed/additional failure causes (full separate 125-row ledger retained):',
              json.dumps(evidence['t129_changed_failure_groups'], ensure_ascii=False)]
    lines += ['', 'Additional packed-source boundary:', json.dumps(evidence['additional_packed_source_gap'], ensure_ascii=False),
              'MEASURE-C2D-TOOLTIP: duplicate/multiple-root tooltip declarations remain unqualified. C4i-IGE-CALLBACK: a nonfunction Add argument follows earlier failed includes; no replacement callback is fabricated.',
              'The two absent VPUI_loader.lua diagnostics retain the constructed contexts/environments under C4-PROFILE-06; they are not failed context creation.']
    lines += ['', 'Addin root and descendant failures:']
    for row in final['addins']['ledger']:
        if row['observed_failure_count']:
            lines.append(json.dumps({k: row[k] for k in ('id', 'request', 'completed', 'observed_failure_count', 'root_or_descendant_failures')}, ensure_ascii=False))
    lines += ['', 'HUD controls WITH VALUES (retained third-frame tree/draw snapshot; defaults are not live core numbers):']
    for name in ('t128', 't129'):
        capture = evidence['captures'][name]
        lines += ['', name + ': within-run ' + capture['within_run'],
            'Independent core date/values: ' + str(capture['core_date']) + '; ' + json.dumps(capture['independent_core_hud_values']),
            'Stored date controls: ' + json.dumps(capture['date_controls']),
            'Visible panel counts: ' + json.dumps(capture['visible_panel_counts']),
            'Explicitly unsupported animation branches: ' + json.dumps(capture['unsupported_animation_branches']),
            '| Control | Text | Numeric value | Draw result |', '|---|---|---:|---|']
        stage = evidence['stages']['final' if name == 't128' else 't129']
        for row in stage['visible_hud_controls']:
            label = row['context'].rsplit('/', 1)[-1] + '/' + (row['id'] or row['type'] + '#' + str(row['ordinal']))
            value = json.dumps(row['text'], ensure_ascii=False).replace('|', '\\|')
            lines.append(f"| {label} | {value} | {row['value']} | {row['draw_status']} |")
        lines += ['', 'Frames and 1917x1060 previews:']
        for frame in capture['frames']:
            lines.append(json.dumps(frame, ensure_ascii=False))
    lines += ['', 'Notification/unit content and minimap legend remain incomplete; a frame image is not a live map texture. CurrentDate null remains null despite the independent real core date.',
        'Previews: own host/work/astra/20261012-c4i/; three 1917x1060 PNGs per capture. Full frames are 3834x2120.',
        'Build hashes and checks after each successful build:']
    for build in evidence['regressions_every_successful_build']:
        lines.append(build['checkpoint'] + ': ' + build['executable_sha256'] + '; self-test PASS; M1 707/707 + 3 matching P2 frames; SV ' + json.dumps(counts(build['sv'])))
    lines += ['Gates:', json.dumps({k: v for k, v in evidence['gates'].items() if k != 'artifacts'}, ensure_ascii=False),
        'Full gate-log hashes and per-build artifacts are in stand/evidence/c4i-m2.json.', 'D: usage:', json.dumps(evidence['storage']),
        'Role boundary:', ROLE, '', 'Local commits at report generation (no push/merge; external status is refreshed after the final commit):',
        subprocess.check_output(['git', 'log', '--reverse', '--format=%h %s', evidence['launch_head'] + '..HEAD'], cwd=REPO, text=True).strip(),
        '', 'Limits: named provider/contract gaps in client/spec/c4i-open-questions.md; inherited SV baseline is 915 PASS / 22 FAIL / 131 NOT RUN. No full native/client compatibility or owner pixel PASS is claimed.',
        evidence['attempt_history']['limits'],
        'Runtime environment: ' + json.dumps(evidence['runtime_environment']),
        json.dumps(evidence['review']),
        'Evidence: ' + json.dumps(identity(EVIDENCE)), 'Recorded UTC: ' + datetime.now(timezone.utc).isoformat(), '']
    return '\n'.join(lines)


def insert_after_title(path, paragraph):
    text = path.read_text(encoding='utf-8')
    title, rest = text.split('\n', 1)
    assert title.startswith('# ')
    marker = '<!-- C4i -->'
    end = '<!-- /C4i -->'
    if marker in rest:
        before, old = rest.split(marker, 1)
        rest = before + old.split(end, 1)[1]
    path.write_text(title + '\n\n' + marker + '\n' + paragraph + '\n' + end + '\n' + rest.lstrip('\n'), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--status-only', action='store_true', help='refresh external status with the final local commit without altering tracked files')
    args = parser.parse_args()
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C4i'
    evidence = read(EVIDENCE) if args.status_only else final_evidence()
    text = status_text(evidence)
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    STATUS.write_text(text, encoding='utf-8')
    if not args.status_only:
        final = evidence['stages']['final']; c4 = final['c4-vectors']
        paragraph = (f"**C4i — PARTIAL, pinned CL6, IMPLEMENTER 14a.** Baseline 30/125 → bound 78/125 → final {final['contexts']['complete']}/125 clean lifecycles; "
            f"22/22 addins executed, {final['addins']['completed']} root chunks completed (descendant failures retained). "
            f"C4: {c4['PASS']} PASS / {c4['FAIL']} FAIL / {c4['NOT RUN']} NOT RUN of 1840, including C4j's 75 new vectors. "
            "M1 stays 707/707, self-test and P2 `8f206612…`; SV stays 915/22/131 of 1068. Owner M2 pixels are **NOT VERIFIED**.")
        insert_after_title(REPO / 'HANDOFF.md', paragraph + ' See [evidence](stand/evidence/c4i-m2.json) and [remaining gaps](client/spec/c4i-open-questions.md).')
        insert_after_title(REPO / 'client/README.md', paragraph + ' See [evidence](../stand/evidence/c4i-m2.json) and [remaining gaps](spec/c4i-open-questions.md).')
        report = REPO / 'host/REPORT.md'; previous = report.read_text(encoding='utf-8')
        end = '<!-- /C4i report -->'
        if previous.startswith('# C4i\n'):
            previous = previous.split(end, 1)[1].lstrip('\n')
        report.write_text('# C4i\n\n' + text + '\n' + end + '\n\n' + previous, encoding='utf-8')
    print('PASS C4i status written;', identity(EVIDENCE)['bytes'], 'evidence bytes')


if __name__ == '__main__':
    assert cause(dict(first_failure={'diagnostic': 'CL6-LOCALIZATION-FLOAT'})) == 'CL6-LOCALIZATION-FLOAT'
    main()
