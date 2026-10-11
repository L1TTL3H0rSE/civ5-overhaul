"""C6b receipts: real execution, repeatability, bounded vectors and explicit gaps."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from c4b_profile import OUT, REPO, identity
from c4b_report import observe
from sv_gate import disk_gate

START = datetime.fromisoformat('2026-10-11T01:50:38+00:00').timestamp()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def summarize(directory):
    receipt = observe(directory)
    keep = ('core', 'chunks', 'calls', 'unsupported_calls', 'diagnostics', 'frames', 'frame_intervals',
            'frame_stability', 'draw_statuses', 'commands')
    result = {k: receipt[k] for k in keep}
    result['contexts'] = {k: v for k, v in receipt['contexts'].items() if k != 'ledger'}
    result['artifacts'] = [identity(p) for p in sorted(directory.iterdir()) if p.is_file()]
    return result


def gates(name, threshold, field):
    paths = [OUT / (name + '-gates.jsonl')]
    paths += sorted((OUT / 'core/runs').glob('*/client/out/' + name + '-gates.jsonl'))
    rows = []
    sources = []
    for path in paths:
        if not path.exists():
            continue
        sources.append(identity(path))
        for line in path.read_text().splitlines():
            row = json.loads(line)
            if row['time'] < START:
                continue
            assert (row[field] >= threshold and row['wait_seconds'] == 0) or (
                row[field] < threshold and row['wait_seconds'] == 60)
            rows.append(dict(source=str(path), **row))
    rows.sort(key=lambda r: r['time'])
    assert rows, 'missing admission receipts'
    log = OUT / ('sv-' + name + '-gates.jsonl')
    log.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    waits = [r for r in rows if r['wait_seconds']]
    return dict(threshold=threshold, checks=len(rows), waits=len(waits),
        nominal_wait_seconds=sum(r['wait_seconds'] for r in waits),
        minimum=min(r[field] for r in rows), log=identity(log), sources=sources)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture')
    parser.add_argument('repeat')
    parser.add_argument('commands')
    parser.add_argument('m2')
    parser.add_argument('m1')
    args = parser.parse_args()
    assert all(v.replace('-', '').isalnum() for v in vars(args).values())
    first = OUT / 'sv-runs' / args.capture
    second = OUT / 'sv-runs' / args.repeat
    command_run = OUT / 'sv-runs' / args.commands
    m2_run = OUT / ('m2-' + args.m2)
    final, repeat, hud = map(summarize, (first, second, m2_run))
    executable = identity(OUT / 'client.exe')
    build = read(OUT / 'build.json')
    assert build['completed'] and build['executable_sha256'] == executable['sha256']
    for name, digest in build['inputs'].items():
        path = REPO / 'client' / name if name.replace('\\', '/').startswith('src/') else OUT / name
        if name == 'r1_lua.lib':
            path = OUT / 'core/r1_lua.lib'
        assert identity(path)['sha256'] == digest, 'compiled input changed: ' + name
    m1 = read(OUT / 'c3g' / args.m1 / 'checkpoint.json')
    assert m1['executable']['sha256'] == executable['sha256']
    assert m1['vectors']['PASS'] == 707 and m1['vectors']['FAIL'] == 0 and m1['self_test_exit'] == 0 and m1['matches_c3f']
    c6, c4 = read(OUT / 'sv-vectors.json'), read(OUT / 'm2-c4-vectors.json')
    command_map = read(REPO / 'client/spec/sv-command-map.json')
    abi = []
    for file in command_map['cl3']['files']:
        path = REPO / file['path']
        normalized = hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
        assert normalized == file['sha256'], 'public CL3 boundary drift'
        abi.append(dict(current=identity(path), lf_sha256=normalized, pinned_sha256=file['sha256']))
    assert c6['executable']['sha256'] == c4['executable_sha256'] == executable['sha256']
    assert sum(c6[k] for k in ('PASS', 'FAIL', 'NOT RUN')) == 225
    assert sum(c4[k] for k in ('PASS', 'FAIL', 'NOT RUN')) == 84
    for directory in (first, second, command_run):
        assert read(directory / 'identity.json')['executable']['sha256'] == executable['sha256']
        assert read(directory / 'save-identity.json')['unchanged']
        assert all(r['before'] == r['after'] for r in read(directory / 'protected-inputs.json'))
    scene = read(first / 'sv-draw-ownership.json')
    plots = read(first / 'sv-plots.json')
    sessions = [read(p / 'sv-session.json') for p in (first, second)]
    assert all(s['checkpoint'] == dict(active_player=0, human=True, team=0, turn=129, turn_active=True, year=-775)
               and s['read_only_state_unchanged'] and s['commands'] == [] for s in sessions)
    assert scene['camera']['renderer_viewport'] == [3834, 2120]
    for draw in scene['draws']:
        plot = plots['plots'][draw['plot_index']]
        assert plot['visible'] and plot['revealed'] and plot['resource'] == draw['core_resource_id']
        assert plot['index'] == plot['x'] + plot['y'] * plots['width']
    coverage = scene['resource_coverage']
    assert sum(coverage[k] for k in ('drawn_plots', 'outside_viewport', 'no_primitive', 'refused')) == coverage['eligible_visible_plots']
    assert coverage['eligible_visible_plots'] == plots['counts']['resources']
    command = read(command_run / 'sv-commands.json')
    assert command['move']['reply']['status'] == 'ok' and command['move']['effect'] == [
        command['move']['candidate']['x'], command['move']['candidate']['y']]
    comparisons = {name: identity(first / name)['sha256'] == identity(second / name)['sha256']
                   for name in ('sv-plots.json', 'sv-observation.json', 'sv-legal.json')}
    comparisons['frames'] = [f['sha256'] for f in final['frames']] == [f['sha256'] for f in repeat['frames']]
    comparisons['context_counts'] = final['contexts'] == repeat['contexts']
    comparisons['both_triplets_stable'] = final['frame_stability'] == repeat['frame_stability'] == 'STABLE'
    rules = {}
    for row in c6['vectors']:
        for rule in row['rules']:
            rules.setdefault(rule, Counter())[row['status']] += 1
    preview = REPO / 'host/work/astra/20261011-c6b'
    assert preview.is_dir() and preview.resolve().drive.upper() == 'D:', 'prepare own preview junction on D:'
    disk_gate('C6 own preview and diagnostic publication')
    previews = []
    for frame in final['frames']:
        target = preview / Path(frame['path']).name
        shutil.copy2(first / target.name, target)
        previews.append(identity(target))
    (preview / 'index.html').write_text('<!doctype html><meta charset="utf-8"><title>C6b own diagnostic frame</title>'
        '<style>body{margin:24px;background:#17191c;color:#ddd;font:16px system-ui}img{width:100%;height:auto}</style>'
        '<h1>C6b: PARTIAL own T129 frame</h1><p>3834 × 2120. Resource primitives and inherited C4b HUD. '
        'Diagnostic camera; terrain and other map layers remain absent. Native pixels NOT VERIFIED.</p>'
        '<img src="sv-frame-1.png" alt="Own partial strategic resource layer and HUD">', encoding='utf-8')
    for name in ('sv-render.json', 'sv-session.json', 'sv-plots.json', 'sv-observation.json', 'sv-legal.json',
                 'sv-path.json', 'sv-draw-ownership.json'):
        shutil.copy2(first / name, OUT / name)
    shutil.copy2(command_run / 'sv-commands.json', OUT / 'sv-commands.json')
    disk_gate('C6 final evidence')
    evidence = dict(schema='C6b-strategic-view-1', status='PARTIAL', recorded_utc=datetime.now(timezone.utc).isoformat(),
        relaunch_started_utc='2026-10-11T01:50:38Z', relaunch_budget_hours=4,
        branch='codex/C6b', implementation_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
        execution='PARTIAL: real CL3 human-active T129, bounded resource drawing and inherited HUD',
        repeatability=comparisons,
        conformance='NOT VERIFIED: A6 strategic capture, restored camera, native sources/pipeline and active layers remain absent',
        executable=executable, build=identity(OUT / 'build.json'), report_tool=identity(Path(__file__)), public_abi=abi,
        deployment=read(OUT / 'sv-deployment.json'), final=final, repeat=repeat, m2=hud, m1=m1,
        c6={k: c6[k] for k in ('PASS', 'FAIL', 'NOT RUN', 'families', 'inputs')},
        c6_rules=rules, c6_outcomes=[{k: row[k] for k in ('id', 'rules', 'status', 'errors')} for row in c6['vectors']],
        c4={k: c4[k] for k in ('PASS', 'FAIL', 'NOT RUN', 'families', 'inputs')},
        c4_unpassed=[{k: row[k] for k in ('id', 'status', 'errors')} for row in c4['vectors'] if row['status'] != 'PASS'],
        command_experiment=dict(executable=executable, results=command, receipt=identity(command_run / 'sv-commands.json')),
        path_read=read(first / 'sv-path.json'), plot_counts=plots['counts'], canonical_plots=len(plots['plots']),
        layer_counts=scene['layers'], resource_coverage=coverage, art_reads=scene['art_reads'],
        data_requalification=scene['data_requalification'], camera=scene['camera'], gaps=scene['gaps'],
        command_map_counts=command_map['counts'],
        resume_choices=[dict(dialogue={k: row['dialogue'][k] for k in ('from', 'state')}, request=row['request'],
            reply_status=row['reply']['status'], provenance=row['provenance']) for row in sessions[0]['diplomacy']],
        event_count=sessions[0]['events'],
        event_scope='ordered stream drained during resume and refresh; not a completeness claim for later read-only callbacks',
        event_presentation=sessions[0]['event_presentation'], previews=previews,
        memory_gate=gates('memory', 6144, 'free_commit_mb'), disk_gate=gates('disk', 10, 'free_c_gb'),
        schema_validation=read(OUT / 'sv-validation-relaunch/results.json'),
        recovery=dict(initial_audit=identity(Path('D:/civ5-c6b-20261011-relaunch/recovery-audit.json')),
            final_audit=identity(OUT / 'sv-recovery-final-audit.json'), final_json_counts=read(OUT / 'sv-recovery-final-audit.json'),
            truncated_json='client/out/vectors/C2-GAME-menu.result.json; regenerated by fresh full M1 runs',
            interrupted_0131='NOT RUN; no interrupted outcome reused',
            storage='private D: runtime cwd and copies; ignored worktree junctions; database path guards unchanged'),
        role_boundary='14a complied: no private analysis, Firaxis binaries, original game, x86 engine, Computer Use, .env or downloads; no host/core, vp-src, pins or reference changes; local commits only')
    encoded = (json.dumps(evidence, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    assert len(encoded) <= 1 << 20, 'evidence cap'
    target = REPO / 'stand/evidence/c6b-strategic-view.json'
    target.write_bytes(encoded)
    assert read(target) == evidence
    print(json.dumps(dict(evidence=identity(target), c6=evidence['c6']['families'],
        repeatability=comparisons, resources=coverage, contexts=final['contexts'], memory=evidence['memory_gate']['waits'],
        disk=evidence['disk_gate']['waits']), indent=2))


if __name__ == '__main__':
    main()
