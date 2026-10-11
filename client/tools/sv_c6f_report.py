"""Publish bounded C6f receipts from real runs; fail on missing or stale evidence."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from PIL import Image
from c4b_profile import OUT, REPO, identity
from c4b_report import observe
from sv_gate import disk_gate
import sv_report

BASE = 'e62a62ea6353765201c5d429bf2e67822b78777e'
START = '2026-10-11T05:54:33+00:00'
M1_FRAME = '8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d'
BOUNDARY = ('14a COMPLIED: no host/work/analysis in any worktree; no original game, Firaxis EXE/DLL '
    'or compiled game shader inspection; no x86, Computer Use, downloads, .env, push or merge. '
    'Game DATA only through own loaders. No host implementation, client-bevy, fixture, pin, VP '
    'source, reference bundle, installed game/mod/save or other-worktree edits. Only the exact '
    'owner-authorized impl-status.md is written outside this worktree. Local codex/C6f commits only.')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO, text=True).strip()


def run_receipt(directory, sv=True):
    result = observe(directory)
    result = {k: result[k] for k in ('core', 'chunks', 'diagnostics', 'frames', 'frame_intervals',
                                   'frame_stability', 'draw_statuses', 'contexts', 'commands')}
    result['contexts'].pop('ledger')
    assert result['frame_stability'] == 'STABLE'
    assert read(directory/'save-identity.json')['unchanged']
    core = result['core']
    assert core['load_success'] and core['close_success'] and core['cl4_ui_installed_before_drain']
    lua = [r for r in core['loaded_modules'] if r['name'].lower() == 'r1_lua.dll']
    assert len(lua) == 1 and lua[0]['sha256'] == '71bec27634187bc4ae754d79f3f2091a537496bee293b40c7a0b70a13162fbc2'
    if sv:
        assert all(row['before'] == row['after'] for row in read(directory/'protected-inputs.json'))
        session = read(directory/'sv-session.json')
        assert session['checkpoint'] == dict(active_player=0, human=True, team=0, turn=129, turn_active=True, year=-775)
        assert session['read_only_state_unchanged']
        result['session'] = {k: session[k] for k in ('checkpoint', 'commands', 'plot_counts', 'read_only_state_unchanged')}
    result['artifacts'] = [identity(p) for p in sorted(directory.iterdir()) if p.is_file()]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('capture', 'repeat', 'click', 'm2', 'm1'):
        parser.add_argument(name)
    args = parser.parse_args()
    assert all(v.replace('-', '').isalnum() for v in vars(args).values())
    assert git('branch', '--show-current') == 'codex/C6f'
    executable, build = identity(OUT/'client.exe'), read(OUT/'build.json')
    assert build['completed'] and build['executable_sha256'] == executable['sha256']
    for name, digest in build['inputs'].items():
        source = REPO/'client'/name if name.replace('\\', '/').startswith('src/') else OUT/name
        if name == 'r1_lua.lib':
            source = OUT/'core/r1_lua.lib'
        assert identity(source)['sha256'] == digest, 'compiled input changed: '+name
    first, second, clicks = [OUT/'sv-runs'/getattr(args, k) for k in ('capture', 'repeat', 'click')]
    for directory in (first, second, clicks):
        assert read(directory/'identity.json')['executable']['sha256'] == executable['sha256']
    final, repeat, click_run = map(run_receipt, (first, second, clicks))
    assert final['session']['commands'] == repeat['session']['commands'] == []
    hud = run_receipt(OUT/('m2-'+args.m2), False)
    assert read(OUT/('m2-'+args.m2)/'m1.json')['executable']['sha256'] == executable['sha256']
    c4d = read(REPO/'stand/evidence/c4d-m2.json')
    hud_comparison = dict(frames=[f['sha256'] for f in hud['frames']] == [f['sha256'] for f in c4d['final']['frames']],
        contexts=hud['contexts'] == {k:v for k,v in c4d['final']['contexts'].items() if k != 'ledger'})
    assert all(hud_comparison.values()), 'C4d HUD baseline changed'
    comparisons = {name: identity(first/name)['sha256'] == identity(second/name)['sha256']
                   for name in ('sv-plots.json', 'sv-observation.json', 'sv-legal.json')}
    comparisons['frames'] = [f['sha256'] for f in final['frames']] == [f['sha256'] for f in repeat['frames']]
    comparisons['contexts'] = final['contexts'] == repeat['contexts']
    comparisons['layer_counts'] = read(first/'sv-draw-ownership.json')['layers'] == read(second/'sv-draw-ownership.json')['layers']
    assert all(comparisons.values()), 'independent fresh runs differ'
    m1 = read(OUT/'c3g'/('c4b-'+args.m1)/'checkpoint.json')
    assert m1['executable']['sha256'] == executable['sha256']
    checkpoints = []
    for path in sorted((OUT/'c3g').glob('c4b-c6f-*/checkpoint.json')):
        row = read(path)
        assert row['vectors']['PASS'] == 707 and row['vectors']['FAIL'] == 0 and row['self_test_exit'] == 0 and row['matches_c3f']
        assert len(row['frames']) == 3 and all(f['sha256'] == M1_FRAME for f in row['frames'])
        checkpoints.append(dict(receipt=identity(path), build=identity(path.parent/'build.json'), **row))
    c6, c4 = read(OUT/'sv-vectors.json'), read(OUT/'m2-c4-vectors.json')
    assert c6['executable']['sha256'] == c4['executable_sha256'] == executable['sha256']
    assert len(c6['vectors']) == sum(c6[k] for k in ('PASS', 'FAIL', 'NOT RUN')) == 1068
    assert [c4[k] for k in ('PASS', 'FAIL', 'NOT RUN')] == [181, 3, 32]
    assert {r['id'] for r in c4['vectors'] if r['status']=='FAIL'} == {r['id'] for r in c4d['vector_outcomes'] if r['status']=='FAIL'}
    assert c6['FAIL'] == 0
    baseline = read(OUT/'sv-baseline-vectors.json')
    added = {'C6-'+name for name in ('UNITS','CITIES','RIVERS','ROUTES','BORDERS','FOG','GRID','PICK')}
    assert all(counts == baseline['families'][family] for family,counts in c6['families'].items() if family not in added)
    rules = {}
    for row in c6['vectors']:
        for rule in row['rules']:
            rules.setdefault(rule, Counter())[row['status']] += 1
    tests = [read(OUT/name) for name in ('sv-c6d-tests.json', 'sv-c6f-tests.json')]
    assert all(r['status'] == 'PASS' and r['executable']['sha256'] == executable['sha256'] for r in tests)
    scene, plots, click = read(first/'sv-draw-ownership.json'), read(first/'sv-plots.json'), read(clicks/'sv-clicks.json')
    assert click['status'] == 'PASS' and click['click_to_move'] and click['hud_interception'] and click['cold_load']['knowledge_unchanged']
    assert click['move_from'] == [68,32] and click['move_to'] == [69,32]
    assert click['clicks'][-1]['request'] == '1 4 129 human_active 0 1002 move 69 32 -'
    assert click['clicks'][-1]['selection_after'] == dict(id=1002, owner=0, x=69, y=32)
    for row in click['frames'].values():
        assert identity(clicks/Path(row['path']).name)['sha256'] == row['sha256']
    click_layers = {stage:read(clicks/('sv-click-'+stage+'-draw.json'))['layers'] for stage in ('before','after')}
    assert all(row['selection'] == 1 for row in click_layers.values())
    forbidden = ('terrain', 'plot_type', 'feature', 'river', 'pillaged', 'city', 'units', 'resource')
    for plot in plots['plots']:
        if not plot['visible']:
            assert all(k not in plot for k in forbidden), ('hidden current fact', plot['index'])
    assert scene['layer_coverage']['fog']['hidden_terrain_restored'] == 0
    for draw in scene['draws']:
        if draw['layer'] == 'river':
            assert all(p is None or plots['plots'][p[0]+p[1]*plots['width']]['visible'] for p in draw['dependencies'])
        elif draw['layer'] not in ('fog', 'unknown-background', 'borders'):
            assert plots['plots'][draw['plot_index']]['visible']
    preview = REPO/'host/work/astra/20261011-c6f/preview.png'
    assert preview.parent.is_dir() and preview.parent.resolve().drive.upper() == 'D:', 'prepare own D: preview junction'
    disk_gate('C6f preview and evidence publication')
    with Image.open(first/'sv-frame-1.png') as image:
        assert image.size == (3834,2120)
        image.resize((1917,1060), Image.Resampling.LANCZOS).save(preview)
    schema = []
    for argv in (['--suite', 'sv'], ['--suite', 'sv', '--self-test']):
        result = subprocess.run(['python', 'client/tools/contract_vectors.py', *argv], cwd=REPO, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        schema.append(dict(argv=argv, exit=result.returncode, stdout=result.stdout))
    failures = []
    for step in ('c6f-layers', 'c6f-layers2'):
        directory = OUT/('m2-'+step)
        failures.append(dict(step=step, commands=read(directory/'commands.json'), log=identity(directory/'build.log'),
            outcome='compile failed before link; corrected forward declaration / finite-input validation; no core run'))
    failed_runtime = OUT/'sv-runs/c6f-final-click'
    runtime_failure = dict(commands=read(failed_runtime/'commands.json'), log=identity(failed_runtime/'core.log'),
        reason='Diagnostic fog toggle used the core Lua root; StrategicViewShowFogOfWar exists only in the UI-context environment. Corrected to existing LuaHost.evaluate; this failed run is not acceptance.',
        grid_fog_on=identity(failed_runtime/'sv-click-grid-fog-on-draw.json'))
    sv_report.START = datetime.fromisoformat(START).timestamp()
    gates = dict(memory=sv_report.gates('memory', 6144, 'free_commit_mb'), disk=sv_report.gates('disk', 10, 'free_c_gb'))
    edits = git('diff', '--name-only', '--diff-filter=M', BASE).splitlines()
    data = dict(schema='C6f-strategic-layers-1', status='DONE: bounded implementation and requested deliverables',
        base_commit=BASE, task_started_utc=START, recorded_utc=datetime.now(timezone.utc).isoformat(),
        implementation_commit=git('rev-parse', 'HEAD'), branch='codex/C6f',
        environment=dict(CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0'),
        elapsed_seconds=(datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds(),
        execution='EXECUTED: fresh authorized T129 core, qualified layers, real own-window CL4 selection and CL3 move',
        repeatability=comparisons, conformance='NOT VERIFIED until A6; no native pixel equivalence claimed',
        executable=executable, build=build, m1_checkpoints=checkpoints, failed_builds=failures, failed_runtime=runtime_failure,
        baseline=dict(c6={k:baseline[k] for k in ('PASS','FAIL','NOT RUN','families')},
                      frame=identity(OUT/'sv-runs/c6f-baseline/sv-frame-1.png'),
                      deployment=read(OUT/'sv-deployment.json')),
        final=final, repeat=repeat, click_run=click_run, click=click, click_layers=click_layers, m2=hud, m2_matches_c4d=hud_comparison,
        camera=scene['camera'], layer_counts=scene['layers'], coverage=scene['layer_coverage'], plot_counts=plots['counts'],
        coverage_units=dict(layer_counts='submitted primitives; selection is also included in units',
            rivers='junctions; candidate_junctions includes unavailable and empty junctions',
            borders='eligible/drawn/offscreen are plots; draws/strips/corners are primitives',
            entities='eligible/drawn/offscreen are entities; unknown_knowledge counts unavailable plots, not inferred entities',
            fog='eligible/drawn/offscreen are cells; *_draws count submitted masks/backgrounds',
            grid='terrain inset, no standalone primitive; native clear/coverage unknown'),
        selected_providers={k:scene[k] for k in ('database','data_requalification','view_options','owner_palettes','unit_art_joins','unit_refusals','unit_descriptor_policy','art_reads')},
        ownership=identity(first/'sv-draw-ownership.json'), pipeline=read(first/'sv-pipeline.json'),
        knowledge=dict(hidden_current_facts_absent=True, qualified_river_dependencies_only=True, hidden_terrain_restored=0),
        c6={k:c6[k] for k in ('PASS','FAIL','NOT RUN','families','inputs')}, c6_outcomes=c6['vectors'], c6_rules=rules,
        c4={k:c4[k] for k in ('PASS','FAIL','NOT RUN','families','inputs')}, c4_outcomes=[r for r in c4['vectors'] if r['status']=='FAIL'],
        boundary_gpu_checks=tests, schema_validation=schema, gates=gates, preview=identity(preview),
        preview_workspace_path=str(preview), preview_dimensions=[1917,1060],
        commits=git('log','--reverse','--format=%H %s',BASE+'..HEAD').splitlines(), existing_file_edits=edits,
        shared_hooks=dict(m2_cpp='include sv_click.h and call svInteract after strategic captures; no host/HUD implementation changes',
                          tools='sv_profile shares the existing C4d deployment; run_sv_vectors executes all 1068; sv_check adds click/viewport arguments'),
        self_review='Ponytail implementation and connected-code self-review; no independent reviewer or A6 acceptance',
        role_boundary=BOUNDARY,
        handoff_steps=[
            '1 EXECUTED: inherited C6d state/camera recorded, switched CL4 baseline 345/0/723 and M1/C4 preserved.',
            '2 EXECUTED: current visible and remembered owner/improvement/route separated; same-profile DB joins.',
            '3 EXECUTED: 64/64 exact picking vectors; actual HWND origin/resize/HUD interception; selected 1002 and moved to 69,32.',
            '4 EXECUTED: full-hex fog and terrain inset; cold-load fog/grid on/off preserves unknown contents; native cache/clear STOP.',
            '5 EXECUTED: qualified junctions and atlas/parity/anchors/seams; unavailable dependencies omitted.',
            '6 EXECUTED: owner masks, all corners, runtime PlayerColor, same-DB colors, minor swap and byte quantization.',
            '7 EXECUTED base and supplied-metric geometry; native label font/text/switch STOP; no replacement labels.',
            '8 EXECUTED bounded awake stationary art, slots, tint, health and explicit selection; unknown representatives/art/history STOP.',
            '9 EXECUTED route color/refusal and reporting; mesh generation STOP (UNKNOWN).'],
        limits=['Declared camera and own diagnostic background; A6 native camera, clear, coverage and pixels unverified.',
                'Native city labels are omitted; 7 of 12 visible units have unqualified descriptors, 3 qualified units are offscreen.',
                'Routes, WorldAnchors, minimap, path and inherited feature/wonder/event providers remain open.',
                'Real click exercise covers move only; attack/ranged routes retain existing CL3 gates, no available enemy target was invented.',
                'Own hidden-window Win32 input tested; human live-window usability and full C5/WorldView precedence NOT VERIFIED.',
                'C4d inherited 3 FAIL / 32 NOT RUN are unchanged; native conformance remains NOT VERIFIED until A6.'])
    encoded = json.dumps(data, ensure_ascii=False, indent=2)+'\n'
    assert len(encoded.encode('utf-8')) <= 1024*1024, 'evidence exceeds 1 MiB'
    (REPO/'stand/evidence/c6f-strategic-layers.json').write_text(encoded, encoding='utf-8')
    print(json.dumps(dict(bytes=len(encoded.encode('utf-8')), c6={k:c6[k] for k in ('PASS','FAIL','NOT RUN')},
                         layers=scene['layers'], repeatability=comparisons, click_to_move=True, gates=gates), indent=2))


if __name__ == '__main__':
    main()
