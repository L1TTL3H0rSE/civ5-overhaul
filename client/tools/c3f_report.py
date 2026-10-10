"""C2e handoff step 6: checked C3f evidence from actual outputs and fixed regions."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from c3f_check import OUT, REPO, ROOT, REFERENCE, REFERENCE_SHA, load, sha, write
from c3e_report import vector_accounting
from c3d_measure import definitions


def identity(path):
    return dict(bytes=path.stat().st_size, sha256=sha(path))


def metrics(value):
    return f'{value["max_channel_diff"]} / {value["rgb_rmse"]:.6f} / {value["pixels_over_2"]}'


def main():
    # This audit retains its named cycles; later diagnostic runs are separate evidence.
    directories = [ROOT / name for name in ('baseline', 'step1', 'step1b', 'step2', 'step3', 'step3b', 'step4', 'step5', 'step6')]
    starts = [load(p / 'commands.json')[0]['started'] for p in directories]
    assert starts == sorted(starts)
    baseline, final = [load(p / 'comparison.json') for p in (directories[0], directories[-1])]
    frozen = definitions(load(REPO / 'stand/evidence/a4c-m1-comparison.json'))
    steps = []
    for directory in directories:
        comparison = load(directory / 'comparison.json')
        assert [(r['name'], r['rect']) for r in comparison['regions']] == [(r['name'], r['rect']) for r in frozen]
        assert comparison['own_stability']['status'] == 'STABLE'
        for name, digest in comparison['hashes'].items():
            assert sha(directory / name) == digest, (directory, name)
        accounting = vector_accounting(REPO / 'client/spec/contract-vectors', directory / 'vectors', 650)
        accounting['NOT RUN'] = 0
        accounting['families'] = {k: dict(v, **{'NOT RUN': 0}) for k, v in accounting['families'].items()}
        steps.append(dict(step=directory.name, commands=load(directory / 'commands.json'),
            build=load(directory / 'build.json'), vectors=accounting,
            input_profile=identity(directory / 'input-profile.json'),
            own_render_profile=load(directory / 'closure/m1-profile.json'),
            regions=comparison['regions'], label_offsets=comparison['label_offsets'],
            frame_hashes=comparison['hashes'], own_stability=comparison['own_stability'],
            contexts=load(directory / 'contexts.json')['counts']))
    build = load(OUT / 'build.json')
    # Step 5 tests isolated arithmetic; it must not retune the displayed pipeline.
    assert load(ROOT / 'step4/comparison.json')['hashes']['own-p2-1.png'] == load(ROOT / 'step5/comparison.json')['hashes']['own-p2-1.png']
    assert sha(OUT / 'client.exe') == build['executable_sha256'] == steps[-1]['build']['executable_sha256']
    for name, digest in build['inputs'].items():
        path = REPO / 'client' / name if name.replace('\\', '/').startswith('src/') else OUT / name
        assert sha(path) == digest, name
    assert sha(REFERENCE) == REFERENCE_SHA
    gates = [json.loads(line) for line in (OUT / 'memory-gates.jsonl').read_text().splitlines()]
    waits = [row for row in gates if row['wait_seconds']]
    admitted = [row for row in gates if not row['wait_seconds']]
    assert admitted and all(row['free_commit_mb'] >= 6144 for row in admitted)
    assert all(row['wait_seconds'] == 60 for row in waits)
    closure = directories[-1] / 'closure'
    mounts = load(closure / 'm1-mounts.json')
    profile = load(directories[-1] / 'input-profile.json')
    assert profile['selected_ui_set'] == 'Expansion2' and profile['current_platform'] == 'PC'
    rows = [dict(name=a['name'], rect=a['rect'], before=b['metrics'], after=a['metrics'])
            for b, a in zip(baseline['regions'], final['regions'])]
    labels = [dict(name=a['name'], before=b['own_minus_reference_xywh'], after=a['own_minus_reference_xywh'])
              for b, a in zip(baseline['label_offsets'], final['label_offsets'])]
    preview = ROOT / 'preview.html'
    preview.write_text('''<!doctype html><meta charset="utf-8"><title>C3f P2 measurement preview</title>
<style>body{font:16px sans-serif;background:#171717;color:white}main{display:flex;gap:20px}figure{margin:0}
figcaption{padding:12px}img{display:block;max-width:none}</style>
<h1>C3f P2 — original pixels, no resampling</h1>
<p>Reference: authorized A4b measurement frame. Own: C3f step 6. Diff: absolute RGB difference.
This preview is not native source/pipeline verification; all metrics use the unchanged 45 A4c rectangles.</p>
<main>''' + ''.join(f'<figure><figcaption>{title}</figcaption><img src="step6/{name}"></figure>'
        for title, name in [('A4b reference (read-only measurement)', 'ref-1.png'),
                            ('C3f own P2', 'own-p2-1.png'), ('Absolute RGB difference', 'diff.png')]) + '</main>\n', encoding='utf-8')
    commits = subprocess.check_output(['git', 'log', '--format=%H %s', 'a2a2359..HEAD'], cwd=REPO, text=True).splitlines()
    report = dict(schema='C3f-m1-pixels-1', task='C3f', status='PARTIAL', P2=final['verdict'],
        utc=datetime.now(timezone.utc).isoformat(), branch='codex/C3f', base='a2a2359827a803e2646e6edaf8f2fd21e79b7232',
        acceptance='FAIL where measured; source/provider/GPU UNKNOWNs prevent PASS',
        execution_notes=['The first baseline wrapper rejected the expected vector exit 1; checks resumed against the unchanged executable.',
            'The first step-1 source-facts adapter missed a directory-qualified detail texture name; basename normalization was corrected without changing the source or expectations.',
            'The first selected-source measurement hit obsolete Grid9Detail162 tree discovery before applying fixed regions. The tool now bypasses discovery when fixed definitions are supplied; all 45 rectangles and metric calculations are unchanged.',
            'Step 3 was rebuilt as step3b to restrict the contracted TextOffset flooring to GridButton, preserving other button behavior.'],
        reference=dict(path=str(REFERENCE), sha256=REFERENCE_SHA,
            repeated_frame_inputs='ref-1 is copied three times for the measurement tool; not a new native stability capture'),
        regions=rows, label_offsets=labels, discrepancies=final['discrepancies'],
        vectors=steps[-1]['vectors'], steps=steps,
        context_ledger_after_step1=load(ROOT / 'step1b/contexts.json'),
        final_contexts=load(directories[-1] / 'contexts.json')['counts'],
        selected_sources=dict(selected_ui_set=profile['selected_ui_set'], current_platform=profile['current_platform'],
            styles=profile['styles'], colors=profile['colors'],
            mounts=[{k:v for k,v in m.items() if k != 'entries'} | {'entries':len(m['entries'])} for m in mounts['ordered_mounts']],
            selections=mounts['selections'], reads=load(closure / 'm1-assets.json')),
        data_drift=dict(frozen_debug='d8a50c5a386b3c650791d15fb336af2aaa657e704ec8ca3076d54df77dea49bd',
            runtime_debug=profile['database'], policy='immutable hash-named copies; vectors and snapshots unchanged'),
        build=build, frame_hashes=final['hashes'], own_stability=final['own_stability'],
        memory_gate=dict(threshold_mb=6144, checks=len(gates), admissions=len(admitted), waits=waits,
            nominal_wait_seconds=sum(r['wait_seconds'] for r in waits), minimum_admitted_mb=min(r['free_commit_mb'] for r in admitted),
            log=identity(OUT / 'memory-gates.jsonl'), processes_killed=0),
        artifacts={str(p.relative_to(REPO)):identity(p) for p in [preview, OUT/'c3f-progress.md', closure/'m1-mounts.json',
            closure/'m1-lua.json', closure/'m1-providers.json', closure/'m1-provider-effects.json']},
        open_questions='client/spec/c3f-open-questions.md; MEASURE-C2E-SOURCES/PIPELINE/BC1 remain open',
        role_boundary='14a COMPLIED: no analysis artifacts, Firaxis EXE/DLL inspection, .env, game/engine runs, Computer Use, downloads, installed-game/mod/save/launcher changes, fixture/pin/reference/vp-src edits, push or merge. DATA only through own loaders. Only outside-worktree write: authorized C3f impl-status.md.',
        review='combined implementer/Ponytail self-review; not independent acceptance', commits=commits)
    encoded = (json.dumps(report, separators=(',', ':'), ensure_ascii=False) + '\n').encode('utf-8')
    assert len(encoded) <= 1 << 20, len(encoded)
    (REPO / 'stand/evidence/c3f-m1-pixels.json').write_bytes(encoded)
    lines = ['# C3f', '', f'**STATUS: PARTIAL. P2: {final["verdict"]}.**', '',
             '| Region | Fixed physical rectangle | Before max / RMSE / px>2 | After max / RMSE / px>2 |',
             '|---|---|---|---|']
    lines += [f'| {r["name"]} | {r["rect"]} | {metrics(r["before"])} | {metrics(r["after"])} |' for r in rows]
    lines += ['', '| Label | Before x,y,w,h | After x,y,w,h |', '|---|---|---|']
    lines += [f'| {r["name"]} | {r["before"]} | {r["after"]} |' for r in labels]
    (OUT / 'c3f-final-tables.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('C3f evidence', len(encoded), 'bytes;', steps[-1]['vectors']['PASS'], 'PASS;', final['verdict'])


if __name__ == '__main__':
    main()
