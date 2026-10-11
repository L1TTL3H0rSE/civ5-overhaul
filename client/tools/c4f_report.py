"""Assemble bounded C4f evidence from completed, identity-checked runs."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops
import c4d_report
from c4b_profile import OUT, REPO, identity
from c4b_report import read
from sv_gate import disk_gate
from sv_storage import STORAGE, copy_file

BASE = 'c434f50199953061597b1e8f09148b6549056bf4'
START = '2026-10-11T06:37:00+00:00'
SLICES = {
    'baseline': 'Launch HEAD unchanged: all C4/C6 counts, eager M2 and M1 baseline.',
    'providers': 'C4-EXPORTS-01..05; C4-OPTIONS-01..04; C4-SESSION-01/02/03/06/07/11 with explicit missing-producer errors; C4-PROFILE-04..07 support-context creation.',
    'controls': 'C4-CONTROL-01..13/15..17; C4-DATA-01..05; C4-CALLBACKS-09. C4-CONTROL-14 UNKNOWNs retained.',
    'animation': 'C4-ANIMATION-01..09 explicit AlphaAnim state, eligible traversal and positive supplied-delta steps; rule 10 remains a stop.',
    'callbacks': 'C4-CALLBACKS-03..08 and C4-PROFILE-02/03 conditional providers/probes; compile failed, no runtime claim.',
    'callbacks-b': 'Same provider/probe slice compiled; M1 regression detected and core run withheld.',
    'session': 'M1 provider-state insertion fixed; C4-SESSION-08 ordinary legal-boundary dispatch; M2 resume and core audit. GetTurnString audit aborted.',
    'final': 'Date-format probe removed after native abort; direct core year retained. Hidden-receiver animation probe corrected; T128/T129 capture and full shutdown accounting.'
}
ROLE = ('14a COMPLIED: no host/work/analysis in any worktree, Firaxis executable/DLL inspection, '
        'original game, x86 engine, Computer Use, .env, downloads, protected input changes, push or merge. '
        'Installed game/mod DATA read through own loaders; one pinned CL4 Lua per process. '
        'Only local codex/C4f commits. No sv_* or host implementation changes. '
        'The external impl-status.md and own host/REPORT.md/ignored previews are expressly requested deliverables.')


def counts(run):
    return {k: v for k, v in run['contexts'].items() if k != 'ledger'}


def observed(directory):
    run = c4d_report.observed(directory)
    run['capture_context_counts'] = counts(run)
    shutdown, failures = [], []
    path = directory / 'm2-execution.jsonl'
    active = False
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            record = json.loads(line)
            row = record.get('value', {})
            active |= record['stage'] == 'callback enter' and row.get('phase') == 'shutdown'
            if record['stage'] == 'callback exit' and row.get('phase') == 'shutdown':
                shutdown.append(row)
            if active and record['stage'] in ('provider exit', 'callback exit') and row.get('diagnostic'):
                failures.append(dict({k:c4d_report.short_source(row[k]) for k in
                    ('api','context','source','line','diagnostic') if k in row}, phase='shutdown'))
    run['shutdown_callbacks'] = shutdown
    run['frontier'] += failures
    run['callbacks']['total'] += len(shutdown)
    run['callbacks']['completed'] += sum(r.get('completed', False) for r in shutdown)
    for row in run['contexts']['ledger']:
        row['capture_complete'] = row['complete']
        callbacks = [r for r in shutdown if r['context'] == row['instance']]
        failed = [r for r in failures if r['context'] == row['instance']]
        row['callbacks'] += len(callbacks)
        row['callback_failures'] += sum(not r.get('completed') for r in callbacks)
        row['failures'] += failed
        row['complete'] &= not failed
    run['contexts']['complete'] = sum(r['complete'] for r in run['contexts']['ledger'])
    run['contexts']['in_game_complete'] = sum(r['complete'] for r in run['contexts']['ledger'] if r['scope'] == 'in-game')
    return run


def pixels(first, second):
    with Image.open(first) as a, Image.open(second) as b:
        assert a.size == b.size == (3834, 2120)
        bands = ImageChops.difference(a.convert('RGBA'), b.convert('RGBA')).split()
        changed = bands[0]
        for band in bands[1:]:
            changed = ImageChops.lighter(changed, band)
        changed = changed.point(lambda value: 255 if value else 0)
        return dict(first=str(first), second=str(second), changed_pixels=changed.histogram()[255],
                    bounding_box=changed.getbbox(), scope='all RGBA pixels; no region excluded or accepted by masking')


def vector_counts(doc):
    return {k: doc[k] for k in ('PASS', 'FAIL', 'NOT RUN', 'families')}


def session(directory):
    row = read(directory / 'sv-session.json', {})
    return {k:row[k] for k in ('checkpoint', 'resume_reply', 'resume_reason', 'read_only_state_unchanged',
                               'legal_phase', 'next_sequence', 'diplomacy') if k in row}


def retained(run, full=False):
    result = {k: run[k] for k in ('directory', 'core', 'chunks', 'diagnostics', 'frames',
                                  'frame_intervals', 'frame_stability', 'draw_statuses', 'commands')}
    result['contexts'] = run['contexts'] if full else counts(run)
    result['capture_context_counts'] = run['capture_context_counts']
    result['shutdown_callbacks'] = run['shutdown_callbacks']
    result['frontier'] = run['frontier']
    result['callbacks'] = {k: run['callbacks'][k] for k in ('total', 'completed')}
    result['native_notification_cache'] = run['bridges'].get('cl4_notifications')
    callbacks = run['bridges'].get('cl4_callbacks', [])
    result['native_callback_names'] = dict(Counter(r['name'] for r in callbacks))
    result['callback_dispositions'] = dict(Counter(r['disposition'] for r in callbacks))
    result['delivery_semantics'] = 'transport delivery attempts; Lua completion/failures are counted separately'
    result['visible_hud_controls'] = run['visible_hud_controls'] if full else [
        {k: row.get(k) for k in ('context', 'id', 'type', 'ordinal', 'text', 'value', 'percent', 'checked', 'draw_status')}
        for row in run['visible_hud_controls']]
    result['top_panel_values'] = [{k: row[k] for k in ('id', 'text', 'value', 'draw_status')}
        for row in run['visible_hud_controls'] if row['context'] == 'InGame/TopPanel' and row['id']]
    return result


def previews(runs):
    target = STORAGE / 'c4f-preview'
    link = REPO / 'host/work/astra/20261011-c4f'
    if not link.exists():
        disk_gate('C4f preview junction')
        target.mkdir(parents=True, exist_ok=True)
        link.parent.mkdir(parents=True, exist_ok=True)
        quote = lambda p: "'" + str(p).replace("'", "''") + "'"
        subprocess.run(['powershell', '-NoProfile', '-Command',
                        'New-Item -ItemType Junction -Path ' + quote(link) + ' -Target ' + quote(target) + ' | Out-Null'], check=True)
    assert link.resolve() == target.resolve()
    files = []
    for label, directory, frames in runs:
        for frame in frames:
            source = directory / Path(frame['path']).name
            dest = link / (label + '-' + source.name)
            copy_file(source, dest)
            files.append(identity(dest))
        disk_gate('C4f 1917x1060 own-frame preview')
        dest = link / (label + '-owner-1917x1060.png')
        with Image.open(directory / Path(frames[0]['path']).name) as image:
            assert image.size == (3834, 2120)
            image.resize((1917, 1060), Image.Resampling.LANCZOS).save(dest)
        with Image.open(dest) as image:
            assert image.size == (1917, 1060)
        files.append(identity(dest))
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('run', 'repeat', 'resume', 'sv_run'):
        parser.add_argument(name)
    args = parser.parse_args()
    assert all(name.replace('-', '').isalnum() for name in vars(args).values())
    directories = [OUT / ('m2-' + name) for name in (args.run, args.repeat, args.resume)]
    sv_directory = OUT / 'sv-runs' / args.sv_run
    final, repeated, resumed = [observed(path) for path in directories]
    sv = observed(sv_directory)
    executable = identity(OUT / 'client.exe')
    build = read(OUT / 'build.json', {})
    assert build['completed'] and build['executable_sha256'] == executable['sha256']
    for name, digest in build['inputs'].items():
        source = REPO / 'client' / name if name.replace('\\', '/').startswith('src/') else OUT / name
        if name == 'r1_lua.lib':
            source = OUT / 'core/r1_lua.lib'
        assert identity(source)['sha256'] == digest, 'compiled input changed: ' + name
    for run in (final, repeated, resumed):
        assert run['core']['load_success'] and run['core']['close_success'] and run['core']['attached']
        assert len(run['frames']) == 3 and run['m1']['executable']['sha256'] == executable['sha256']
        assert run['m1']['vectors']['PASS'] == 707 and run['m1']['vectors']['FAIL'] == 0 and run['m1']['self_test_exit'] == 0
        assert all(f['sha256'] == '8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d' for f in run['m1']['frames'])
    assert final['core']['state']['turn'] == repeated['core']['state']['turn'] == 128
    assert resumed['core']['state']['turn'] == 129
    assert read(directories[2] / 'sv-session.json', {})['read_only_state_unchanged']
    assert read(sv_directory / 'sv-session.json', {})['read_only_state_unchanged']
    c4, c6 = read(OUT / 'm2-c4-vectors.json', {}), read(sv_directory / 'sv-vectors.json', {})
    assert c4['executable_sha256'] == c6['executable']['sha256'] == executable['sha256']
    profile = read(directories[0] / 'm2-profile.json', {})
    calls = read(directories[0] / 'm2-calls.json', [])
    addin_calls = [r for r in calls if r.get('api') == 'Control.LoadNewContext' and
                   str(r.get('source', '')).endswith('/InGame.lua') and 1325 <= (r.get('line') or 0) <= 1349]
    addins = [dict(request=r['request'], route=r['route'], status='NOT RUN: InGame startup fails before addin loop')
              for r in profile['context_manifest']['contexts'] if r['phase'].startswith('InGame addin')]
    assert len(addins) == 22 and not addin_calls, 'update addin accounting for the newly reached loop'
    preview_files = previews([('t128', directories[0], final['frames']), ('t129', directories[2], resumed['frames'])])
    checkpoints = []
    for path in sorted((OUT / 'c3g').glob('c4b-c4f-*/checkpoint.json')):
        row = read(path, {})
        checkpoints.append(dict(checkpoint=identity(path), executable=row['executable'], vectors=row['vectors'],
                                self_test_exit=row['self_test_exit'], matches_m1_frame=row['matches_c3f']))
    slices = []
    for name in dict.fromkeys(('baseline', 'providers', 'controls', 'animation', 'callbacks', 'callbacks-b', 'session', args.run.removeprefix('c4f-'))):
        directory = OUT / ('m2-c4f-' + name)
        if not directory.exists():
            continue
        row = dict(name=name, implementation=SLICES.get(name, SLICES['final']), commands=read(directory / 'commands.json', []))
        if (directory / 'm2-core.json').exists():
            run = observed(directory)
            row.update(contexts=counts(run), capture_context_counts=run['capture_context_counts'], frames=run['frames'], state=run['core'].get('state'))
            row['context_ledger'] = [{k:entry[k] for k in ('instance', 'scope', 'source_status', 'chunk_completed',
                'complete', 'capture_complete', 'include_failures', 'callback_failures', 'provider_failures')}
                for entry in run['contexts']['ledger']]
            row['ledger_artifacts'] = [identity(directory / name) for name in
                ('m2-context-loads.json', 'm2-lua.json', 'm2-calls.json', 'm2-execution.jsonl') if (directory / name).exists()]
        if (directory / 'c4-vectors.json').exists():
            row['c4'] = vector_counts(read(directory / 'c4-vectors.json', {}))
        slices.append(row)
    repeatability = dict(t128_frames=final['frame_stability'], t129_frames=resumed['frame_stability'],
        same_core_state=final['core']['state'] == repeated['core']['state'],
        same_context_ledger=final['contexts']['ledger'] == repeated['contexts']['ledger'],
        same_frame_hashes=[f['sha256'] for f in final['frames']] == [f['sha256'] for f in repeated['frames']])
    repeatability['within_runs'] = [{"run":run['directory'], "comparisons":[pixels(directory / Path(run['frames'][0]['path']).name,
        directory / Path(frame['path']).name) for frame in run['frames'][1:]]} for directory,run in zip(directories,(final,repeated,resumed))]
    repeatability['fresh_load_pixels'] = [pixels(directories[0] / Path(a['path']).name, directories[1] / Path(b['path']).name)
        for a,b in zip(final['frames'],repeated['frames'])]
    c4d_report.START = START
    gate_dirs = list(OUT.glob('m2-c4f-*')) + list((OUT / 'sv-runs').glob('c4f-*'))
    gates = c4d_report.gates(gate_dirs)
    commits = subprocess.check_output(['git', 'log', '--reverse', '--format=%H %s', BASE + '..HEAD'], cwd=REPO, text=True).splitlines()
    changed = subprocess.check_output(['git', 'diff', '--name-only', BASE], cwd=REPO, text=True).splitlines()
    shared = [p for p in changed if Path(p).name in ('main.cpp', 'build.py', 'render.h', 'common.cpp', 'common.h')]
    assert not any(p.startswith(('client/src/sv_', 'client-bevy/')) for p in changed)
    assert not any(p.startswith('host/') and p != 'host/REPORT.md' for p in changed)
    assert not any(p.startswith('client/spec/') and p != 'client/spec/c4f-open-questions.md' for p in changed)
    limits = [
        'Owner HUD incomplete: addin loop, TopPanel real-number update and source-owned notification init still have named frontiers.',
        'Core HUD values are independent read-only observations, never substitute labels or proof of TopPanel update completion.',
        'Native animation initial phase, timing, nonlinear/non-Alpha effects, source winners and missing providers remain UNKNOWN.',
        'Three legacy C4 isolated-probe FAILs remain; live CL4 checks are separate. NOT RUN is never promoted to PASS.',
        'Intermediate callbacks build failed to compile (readText typo); callbacks-b had M1 703/707 and core execution was blocked. Both attempts retained; the final executable restores all M1 checks.',
        'The session audit exited 78 at native GetTurnString localization transform number #. Later captures retain direct core year and mark date formatting NOT RUN; the failed audit is not a completed core run.',
        'Baseline --sv resumed T129 but capture stopped on a stale declared-camera shape; final camera is explicitly diagnostic, not native restoration.',
        'Animation probe initially omitted receiver_hidden; final probe supplies it. No implementation expectation is embedded in C4 executable inputs.',
        'Ordinary research mapping/refusals checked; real research command submission NOT RUN. Wider tuples await merged R12.',
        'Context completeness includes traced shutdown callbacks; capture-only completeness is also retained. UnitFlagManager shutdown reaches the uncontracted Context-parent ChangeParent route.',
        'Frame comparisons include every RGBA pixel. Wall-clock text can change between captures; no clock masking or phase substitution is counted as stability.',
        'Visual inspection of the T129 own frame: overlapping default TopPanel labels, clipped notification titles, empty minimap and absent unit action content. DRAWN means submission, not correct visible geometry or native acceptance.',
        'Ponytail/implementer self-review only; independent Astra M2 pixel conformance NOT VERIFIED.'
    ]
    evidence = dict(schema='C4f-M2-implementation-3', status='PARTIAL', branch='codex/C4f', launch_head=BASE,
        started_utc=START, recorded_utc=datetime.now(timezone.utc).isoformat(), role_boundary=ROLE,
        results=dict(execution='PARTIAL', repeatability=repeatability,
                     conformance='NOT VERIFIED: independent Astra M2 reference absent',
                     coverage=dict(contexts=counts(final), addins=addins, source_identities=len(profile['source_hashes']),
                                   source_conflict_groups=len(profile['source_conflicts']), missing_imports=len(profile['missing_declared_imports']))),
        final=retained(final, True), t129=retained(resumed), sv=retained(sv), slices=slices,
        t129_session=session(directories[2]), sv_session=session(sv_directory),
        vectors=dict(**vector_counts(c4), inputs=c4['inputs'], outcomes=[{k:r[k] for k in ('id','status','errors')} for r in c4['vectors']]),
        c6=vector_counts(c6), executable=executable, build=identity(OUT / 'build.json'), build_inputs=build['inputs'],
        m1_checkpoints=checkpoints, previews=preview_files, preview_directory='host/work/astra/20261011-c4f/',
        gates=gates, commits=commits, shared_file_edits=shared,
        research_refusals=read(OUT / 'c4f-research-refusals.json', {}), limits=limits,
        schema_validation=read(OUT / 'c4f-schema-validation.json', []),
        baseline_c6=vector_counts(read(OUT / 'm2-c4f-baseline/c6-vectors.json', {})),
        baseline_sv=dict(commands=read(OUT / 'sv-runs/c4f-baseline/commands.json', []),
                         checkpoint=read(OUT / 'sv-runs/c4f-baseline/sv-session.json', {}).get('checkpoint'),
                         capture='NOT RUN: named declared test camera required'),
        source_check=identity(OUT / 'c4f-source-check.json'),
        artifacts=[identity(p) for directory in [*directories, sv_directory] for p in directory.iterdir() if p.is_file()])
    payload = json.dumps(evidence, ensure_ascii=False, separators=(',', ':')) + '\n'
    assert len(payload.encode()) <= 1 << 20, 'evidence exceeds 1 MiB'
    (REPO / 'stand/evidence/c4f-m2.json').write_text(payload, encoding='utf-8')
    total = sum(c4[k] for k in ('PASS', 'FAIL', 'NOT RUN'))
    line = (f"in-game contexts {counts(final)['in_game_complete']} complete of {counts(final)['in_game_attempted']} attempted; "
            f"addins {len(addin_calls)} of 22 run; C4 vectors {c4['PASS']}/{c4['FAIL']}/{c4['NOT RUN']} of {total}; M1 707/707 kept")
    status = ['STATUS: PARTIAL', line, '', 'PASS/FAIL/NOT RUN counts; final M1 restored, intermediate failures retained below.',
              '', ROLE, '', 'Shared-file edits for Fable: ' + (', '.join(shared) or 'NONE: main.cpp, build.py, render.h, common.* unchanged.'),
              'Slices: C4-EXPORTS/OPTIONS/SESSION providers; C4-CONTROL/DATA typed operations; C4-ANIMATION explicit state/steps; '
              'C4-CALLBACKS/PROFILE bounded exports and selection; ordinary C4-SESSION-08 research; M2 T129 resume and read-only HUD audit.',
              '', 'Checkpoint history:', *[json.dumps(row, ensure_ascii=False) for row in slices],
              '', 'M1 checkpoints:', *[json.dumps(row) for row in checkpoints],
              '', 'Results: ' + json.dumps(evidence['results'], ensure_ascii=False),
              'C6 final: ' + json.dumps(vector_counts(c6)), 'C6 baseline: ' + json.dumps(evidence['baseline_c6']),
              'SV frames: ' + json.dumps(sv['frames']), 'SV session: ' + json.dumps(evidence['sv_session']),
              'T129 session: ' + json.dumps(evidence['t129_session']),
              'T129 independent core values: ' + json.dumps(resumed['core']['state'], ensure_ascii=False),
              'T128 independent core values: ' + json.dumps(final['core']['state'], ensure_ascii=False),
              'Build: ' + json.dumps(executable), 'Frames: ' + json.dumps(final['frames']),
              'T129 frames: ' + json.dumps(resumed['frames']), 'Previews: ' + json.dumps(preview_files),
              'Gates: ' + json.dumps(gates), '', 'Context ledger:',
              *[json.dumps(row, ensure_ascii=False) for row in final['contexts']['ledger']],
              '', 'T129 context ledger:', *[json.dumps(row, ensure_ascii=False) for row in resumed['contexts']['ledger']],
              '', 'Visible HUD controls WITH VALUES (T128):',
              *[json.dumps(row, ensure_ascii=False) for row in final['visible_hud_controls']],
              '', 'Visible HUD controls WITH VALUES (T129):',
              *[json.dumps(row, ensure_ascii=False) for row in resumed['visible_hud_controls']],
              '', 'Native notifications:', json.dumps(evidence['final']['native_notification_cache'], ensure_ascii=False),
              json.dumps(evidence['t129']['native_notification_cache'], ensure_ascii=False),
              '', 'Next frontier:', *[json.dumps(row, ensure_ascii=False) for row in final['frontier']],
              '', 'T129 frontier:', *[json.dumps(row, ensure_ascii=False) for row in resumed['frontier']],
              '', 'Open questions: client/spec/c4f-open-questions.md', 'Evidence: stand/evidence/c4f-m2.json',
              '', 'Commits:', *commits, '', 'Limits:', *limits]
    text = '\n'.join(status) + '\n'
    if len(text.encode()) >= 1 << 20:
        disk_gate('C4f status write')
    Path('C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/C4f/impl-status.md').write_text(text, encoding='utf-8')
    print(line)
    print('Evidence bytes:', len(payload.encode()))
    print(json.dumps(repeatability))


if __name__ == '__main__':
    main()
