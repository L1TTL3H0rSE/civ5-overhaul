"""C6d evidence from actual run receipts; no native acceptance is inferred."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from c4b_profile import OUT, REPO, identity
import sv_report
from sv_report import read, summarize, gates
from sv_storage import relocate

BASE = '382970915d89a854bc1e0e3ce644cb8cd7bb8b11'
EVIDENCE = REPO / 'stand/evidence/c6d-strategic-terrain.json'
STATUS = REPO.parent / 'civ5/host/work/pipeline/C6d/impl-status.md'


def status(e):
    c, t = e['c6'], e['coverage']['terrain']
    commits = subprocess.check_output(['git', 'log', '--reverse', '--format=%h %s', BASE+'..HEAD'], cwd=REPO, text=True).strip()
    text = '\n'.join([
        'STATUS: DONE',
        f"C6 vectors {c['PASS']} PASS/{c['FAIL']} FAIL/{c['NOT RUN']} NOT RUN of 435; terrain plots drawn {t['drawn_plots']} of visible {e['plot_counts']['visible']}; frames stable YES; M1 707/707 kept",
        '', 'C6d: bounded declared-camera implementation complete. Native conformance NOT VERIFIED until A6.',
        f"Execution: {e['execution']}", f"Repeatability: {e['repeatability']}",
        'Camera: C6c-declared-C6b-camera-v1, declared test camera; pan=(14669,16448), zoom=1, phaseU=0, HD, normal, grid off; 3834x2120 RGBA8 UNORM, one sample.',
        '', 'Steps:',
        '1. Accepted C6b CL3 copies, one Lua hash checked, unchanged main baseline 135/0/300 of 435; M1 707/707 and 8f206612... retained.',
        '2. Same-profile terrain joins, six-vertex/four-triangle hex, global parity/H-y, map-space UV, declared camera and normal D3D11 pass. C6-TERRAIN-01..05, C6-CAMERA, C6-PIPELINE-01..06.',
        '3. Feature/wonder/relief quads and conditional relief suppression; supplied-cell river UV; real river topology omitted. Grid inset shares the terrain lattice. C6-TERRAIN-03/06..08, C6-ART-04, C6-LAYERS-04.',
        '4. Visible/revealed knowledge gate and explicit omissions; no remembered terrain fabricated from world state. C6-PLOT/C6-TERRAIN-12. Boundary and GPU checks recorded separately.',
        '5. Two fresh T129 processes, three P2 frames each; counts, draw ownership, hashes, frozen inputs and 1917x1060 preview recorded.',
        '6. Evidence, README, HANDOFF below H1, REPORT top C6d, open questions and this status.',
        '', 'Per-layer counts: '+json.dumps(e['layer_counts']),
        'Coverage: '+json.dumps(e['coverage']),
        'Frame hashes: '+json.dumps(e['frames']),
        'Boundary/GPU checks: '+json.dumps({k:e['boundary_gpu_checks'][k] for k in ('status','knowledge_cases','gpu_cases','gpu_pixels')}),
        'Build: '+json.dumps(e['executable']),
        'Preview: '+json.dumps(e['preview']),
        'Existing-file edits: '+', '.join(e['existing_file_edits']),
        'Merge note for Fable: render.h adds one friend declaration for SvPipeline. m2.cpp, lua_host.*, main.cpp and build.py unchanged; CL3 remains the --sv bundle.',
        'Role boundary: '+e['role_boundary'],
        'Gate receipts: '+json.dumps(e['gates']),
        '', 'Commits (local codex/C6d; no push/merge):', commits,
        '', 'Limits / open questions: client/spec/c6d-open-questions.md. '+ '; '.join(e['limits']),
        'Evidence: '+str(EVIDENCE),
        'Completed UTC: '+datetime.now(timezone.utc).isoformat(), ''
    ])
    STATUS.write_text(text, encoding='utf-8')


def main():
    previous = read(EVIDENCE)
    baseline = previous['baseline']
    first, second = [OUT / 'sv-runs' / ('c6d-'+name) for name in ('final', 'repeat')]
    scene, plots = read(first / 'sv-draw-ownership.json'), read(first / 'sv-plots.json')
    executable = identity(OUT / 'client.exe')
    build = read(OUT / 'build.json')
    assert build['completed'] and build['executable_sha256'] == executable['sha256']
    for name, digest in build['inputs'].items():
        path = REPO / 'client' / name if name.replace('\\', '/').startswith('src/') else OUT / name
        if name == 'r1_lua.lib': path = OUT / 'core/r1_lua.lib'
        assert identity(path)['sha256'] == digest, 'compiled input changed: '+name
    m1 = read(OUT / 'c3g/c4b-c6d-final/checkpoint.json')
    assert m1['executable']['sha256'] == executable['sha256']
    assert m1['vectors']['PASS'] == 707 and m1['vectors']['FAIL'] == 0 and m1['self_test_exit'] == 0 and m1['matches_c3f']
    c6 = read(OUT / 'sv-vectors.json')
    assert c6['executable']['sha256'] == executable['sha256'] and c6['FAIL'] == 0
    assert len(c6['vectors']) == sum(c6[k] for k in ('PASS', 'FAIL', 'NOT RUN')) == 435
    receipts = [summarize(p) for p in (first, second)]
    lua_modules = []
    for directory, receipt in zip((first, second), receipts):
        assert read(directory / 'identity.json')['executable']['sha256'] == executable['sha256']
        assert read(directory / 'save-identity.json')['unchanged']
        assert all(p['before'] == p['after'] for p in read(directory / 'protected-inputs.json'))
        session = read(directory / 'sv-session.json')
        assert session['checkpoint'] == dict(active_player=0, human=True, team=0, turn=129, turn_active=True, year=-775)
        assert session['read_only_state_unchanged'] and not session['commands']
        assert receipt['core']['load_success'] and receipt['core']['close_success']
        assert receipt['core']['lua_sha256'] == 'b40e1ed6b8f03a4e461dfd27cb33439341620ec6b6e1bbd3aa89c73b78b6a11f'
        modules = read(directory / 'sv-lua-modules.json')
        assert modules['pid'] == receipt['core']['pid'] and modules['count'] == len(modules['modules']) == 1
        assert modules['modules'][0]['sha256'] == receipt['core']['lua_sha256']
        lua_modules.append(modules)
        assert len(receipt['frames']) == 3
        for frame in receipt['frames']:
            assert identity(directory / Path(frame['path']).name)['sha256'] == frame['sha256']
    comparisons = {name: identity(first / name)['sha256'] == identity(second / name)['sha256']
                   for name in ('sv-plots.json', 'sv-observation.json', 'sv-legal.json')}
    manifests = []
    for directory in (first, second):
        runtime_out = Path(read(directory / 'sv-profile.json')['core']['database']['path']).parent.parent
        manifests.append(relocate(read(directory / 'sv-draw-ownership.json'),runtime_out,Path('C:/C6d-run/client/out')))
    comparisons['draw_ownership_equal_after_private_run_path_normalization'] = manifests[0] == manifests[1]
    comparisons['six_frames_equal'] = len({f['sha256'] for r in receipts for f in r['frames']}) == 1
    assert all(comparisons.values()), 'implementation repeatability mismatch'
    assert scene['layers']['terrain'] > 0 and scene['terrain_coverage']['drawn_plots'] > 0
    assert scene['camera']['name'] == 'C6c-declared-C6b-camera-v1'
    assert scene['camera']['pan'] == [14669, 16448] and scene['camera']['zoom'] == 1
    assert scene['camera']['renderer_viewport'] == [3834, 2120] and scene['camera']['phaseU'] == 0 and not scene['camera']['grid']
    assert scene['camera']['HD'] and scene['camera']['overlay'] == 'normal'
    for draw in scene['draws']:
        plot = plots['plots'][draw['plot_index']]
        assert plot['revealed'] and plot['visible'] and plot['index'] == plot['x']+plot['y']*plots['width']
    for plot in plots['plots']:
        if not plot['visible']:
            assert not {'terrain', 'feature', 'resource', 'city', 'units', 'river', 'plot_type'} & plot.keys()
    sv_report.START = datetime.fromisoformat('2026-10-11T03:48:29+00:00').timestamp()
    checks = read(OUT / 'sv-c6d-tests.json')
    assert checks['status'] == 'PASS' and checks['executable']['sha256'] == executable['sha256']
    inherited = read(REPO / 'stand/evidence/c6b-strategic-view.json')['final']
    hud = {key:receipts[0][key] == inherited[key] for key in ('diagnostics','contexts','draw_statuses')}
    assert all(hud.values()), 'inherited HUD behavior changed'
    e = dict(schema='C6d-strategic-terrain-1', status='DONE: bounded implementation and requested deliverables',
        recorded_utc=datetime.now(timezone.utc).isoformat(), base_commit=BASE,
        task_started_utc='2026-10-11T03:48:29+00:00',
        elapsed_seconds=datetime.now(timezone.utc).timestamp()-sv_report.START,
        implementation_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip(),
        baseline=baseline, checkpoints=previous.get('checkpoints',{k:v for k,v in previous.items() if k.endswith('_checkpoint')}),
        executable=executable, build=identity(OUT / 'build.json'),
        execution='PASS: visible qualified terrain and bounded layers on real CL3 human-active T129; inherited HUD remains PARTIAL',
        repeatability=comparisons, conformance='NOT VERIFIED until A6; declared test camera is not native restored view',
        camera=scene['camera'], plot_counts=plots['counts'], layer_counts=scene['layers'],
        coverage=dict(terrain=scene['terrain_coverage'], resource=scene['resource_coverage'], **scene.get('layer_coverage', {})),
        frames=[[f['sha256'] for f in r['frames']] for r in receipts], final=receipts[0], repeat=receipts[1], m1=m1,
        c6={k:c6[k] for k in ('PASS','FAIL','NOT RUN','families')}, c6_outcomes=c6['vectors'],
        vector_scope='Actual C++ computational outputs; Python alone receives expectations. Procedural/calibration and supplied river cells are supplied-input calculations, not world producers or native GPU acceptance.',
        c6_runtime_receipt=identity(first / 'sv-vectors.json'), pipeline=read(first / 'sv-pipeline.json'),
        boundary_gpu_checks=checks,
        live_lua_modules=lua_modules,
        inherited_hud_matches_c6b=hud,
        self_review='IMPLEMENTER/Ponytail self-review: inspected scope, same-profile joins, current-knowledge omissions, geometry/UV, sampler/mips/blend/depth, HUD state restoration and test outputs. Independent/native acceptance NOT RUN.',
        ownership=identity(first / 'sv-draw-ownership.json'), art_reads=scene['art_reads'],
        data_requalification=scene['data_requalification'], inputs=read(OUT / 'sv-c6d-inputs.json'),
        gates=dict(memory=gates('memory',6144,'free_commit_mb'), disk=gates('disk',10,'free_c_gb')),
        role_boundary='IMPLEMENTER under 14a. No host/work/analysis reads, native Firaxis DLL/EXE or compiled game shader inspection. No original game, x86 engine, Computer Use, .env, downloads, installed-input changes, fixtures/pins edits, push or merge. DATA via own loaders; only requested impl-status.md written in main worktree.',
        limits=['Native camera, target/view formats, complete GPU order and pixel conformance await A6',
                'Cold-load remembered terrain/features unavailable; hidden plots omitted and counted',
                'Real river edge/cell/anchor/join mapping, roads, borders and fog topology unresolved',
                'Native wonder list/variants/fallback and mount profile need A6 qualification',
                'CL3 HUD/selection/picking/minimap/world-anchor gaps retained; C4d/CL4 integration is separate'])
    preview = REPO / 'host/work/astra/20261011-c6d/preview.png'
    assert preview.exists()
    e['preview'] = identity(preview)
    from PIL import Image
    with Image.open(preview) as image:
        assert image.size == (1917,1060)
    e['preview']['dimensions'] = [1917,1060]
    e['preview']['source'] = identity(first / 'sv-frame-1.png')
    e['preview']['resampling'] = 'Pillow LANCZOS; owner preview only, hashes refer to original full-size frames'
    e['schema_validation'] = read(OUT / 'sv-c6d-schema.json')
    e['contract_inputs'] = [identity(REPO / 'client/spec' / name) for name in ('c6d-handoff.md','c6c-contract.md',
        'c6c-unresolved.md','c6c-source-profile.json','sv-source-profile.json','sv-assets.json',
        'contracts/C6-TERRAIN.md','contracts/C6-PIPELINE.md','contracts/C6-CAMERA.md')]
    e['vector_inputs'] = c6['inputs']
    containers = {r.get('container') for r in scene['art_reads']}
    e['asset_containers'] = [row for row in read(REPO / 'client/spec/sv-assets.json')['containers'] if row['path'] in containers]
    e['existing_file_edits'] = subprocess.check_output(['git','diff','--name-only','--diff-filter=M',BASE],cwd=REPO,text=True).splitlines()
    payload=json.dumps(e,indent=2,ensure_ascii=False)+'\n'
    assert len(payload.encode('utf-8')) <= 1024**2, 'public evidence size limit'
    EVIDENCE.write_text(payload,encoding='utf-8')
    print('C6d evidence:',len(payload.encode('utf-8')),'bytes')


if __name__ == '__main__':
    main()
