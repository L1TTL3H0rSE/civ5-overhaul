"""Summarize fresh C4b run artifacts without turning missing execution into PASS."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess

from c4b_profile import OUT, REPO, identity, write


def read(path, default):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def walk(node):
    if not isinstance(node, dict):
        return
    yield node
    for key in ('children', 'chrome'):
        for child in node.get(key, []):
            yield from walk(child)


def context_ledger(loads, tree, chunks, calls, missing):
    contexts = {n['instance']: n for n in walk(tree) if n.get('type') in ('Context', 'LuaContext')}
    result = []
    for attempt in loads:
        name = attempt['instance']
        node = contexts.get(name, {})
        paired = [r for r in chunks if r.get('context') == name and not r.get('include')]
        includes = [r for r in chunks if r.get('context') == name and r.get('include')]
        callbacks = [r for r in calls if r.get('context') == name and r.get('api') == 'Lua.callback']
        issues = [r for r in missing if r.get('context') == name]
        failures = [r for r in calls if r.get('context') == name and r.get('diagnostic')]
        finished = attempt['status'] == 'CONSTRUCTED' and node.get('initialized', False) and not node.get('lua_failed', False)
        clean = finished and all(r.get('completed') for r in paired + includes + callbacks) and not issues and not failures
        result.append(dict(ordinal=attempt['ordinal'], instance=name, parent=attempt.get('parent'),
            scope='support' if name == 'ToolTips' or name.startswith('ToolTips/') else 'in-game',
            source_status=attempt['status'], xml=attempt.get('xml'), lua=attempt.get('lua'),
            xml_sha256=attempt.get('xml_sha256'), lua_sha256=attempt.get('lua_sha256'),
            source_error=attempt.get('error'), visible=node.get('visible'), deferred=node.get('deferred', False),
            chunk_completed=bool(finished), complete=bool(clean), paired=len(paired), includes=len(includes),
            include_failures=sum(not r.get('completed') for r in includes), callbacks=len(callbacks),
            callback_failures=sum(not r.get('completed') for r in callbacks), diagnostics=len(issues),
            provider_failures=len(failures)))
    return result


def observe(directory):
    get = lambda name, fallback: read(directory / ('m2-' + name + '.json'), fallback)
    calls, missing, chunks = get('calls', []), get('missing', []), get('lua', [])
    trees = dict(children=[get('tree', {}), get('tooltip-tree', {})])
    ledger = context_ledger(get('context-loads', []), trees, chunks, calls, missing)
    in_game = [r for r in ledger if r['scope'] == 'in-game']
    render = get('render', {})
    frames = render.get('frames', [])
    for frame in frames:
        assert identity(directory / Path(frame['path']).name)['sha256'] == frame['sha256']
    stable = len(frames) == 3 and len({f['sha256'] for f in frames}) == 1
    intervals = [b['qpc_seconds']-a['qpc_seconds'] for a, b in zip(frames, frames[1:])]
    assert not frames or all(t >= .5 for t in intervals)
    native = Counter()
    native_returns = 0
    last_native = None
    path = directory / 'm2-core-calls.jsonl'
    if path.exists():
        with path.open(encoding='utf-8') as stream:
            for line in stream:
                row = json.loads(line)
                if row['stage'] == 'core enter':
                    native[' | '.join(row['registered_aliases'])] += 1
                    last_native = row
                elif row['stage'] == 'core return':
                    native_returns += 1
    unknown = [r for r in calls if r.get('diagnostic')]
    callbacks = [r for r in calls if r.get('api') == 'Lua.callback']
    draws = [r for r in get('draw-ownership', []) if r['included']]
    if frames:
        assert all(r.get('draw_status') in ('DRAWN', 'FAILED', 'SKIPPED after geometry failure') for r in draws), 'missing draw outcome'
    return dict(directory=str(directory.relative_to(REPO)), core=get('core', {}),
        contexts=dict(attempted=len(ledger), complete=sum(r['complete'] for r in ledger),
                      in_game_attempted=len(in_game), in_game_complete=sum(r['complete'] for r in in_game),
                      support_attempted=len(ledger)-len(in_game),
                      chunk_completed=sum(r['chunk_completed'] for r in ledger), ledger=ledger),
        chunks=dict(total=len(chunks), completed=sum(r.get('completed', False) for r in chunks),
            paired=sum(not r.get('include') for r in chunks),
            paired_completed=sum(r.get('completed', False) and not r.get('include') for r in chunks),
            includes=sum(bool(r.get('include')) for r in chunks),
            includes_completed=sum(r.get('completed', False) and bool(r.get('include')) for r in chunks)),
        callbacks=dict(total=len(callbacks), completed=sum(r.get('completed', False) for r in callbacks),
            event_deliveries=[r for r in callbacks if r.get('event')]),
        calls=len(calls), unsupported_calls=len(unknown),
        frontier=[{k:r[k] for k in ('api', 'context', 'source', 'line', 'diagnostic') if k in r} for r in unknown],
        core_calls=dict(entries=sum(native.values()), returns=native_returns, functions=dict(native), last_entry=last_native),
        diagnostics=dict(total=len(missing), labels=dict(Counter(r['api'] for r in missing))),
        events=get('events', []), frames=frames, frame_intervals=intervals,
        frame_stability=('STABLE' if stable else 'DIFFERENT') if len(frames) == 3 else 'NOT RUN',
        draw_statuses=dict(Counter(r['draw_status'] for r in draws)),
        visible_hud_controls=[{k:r[k] for k in ('context', 'id', 'type', 'ordinal', 'draw_status', 'draw_error') if k in r}
                              for r in get('draw-ownership', []) if r['included']],
        commands=read(directory / 'commands.json', []), m1=read(directory / 'm1.json', {}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--repeat', type=Path)
    args = parser.parse_args()
    directory = args.run.resolve()
    assert directory.is_relative_to(OUT.resolve()) and directory.is_dir()
    assert not args.repeat or args.repeat.resolve().is_relative_to(OUT.resolve())
    final = observe(directory)
    repeat = observe(args.repeat.resolve()) if args.repeat else None
    profile = read(directory / 'm2-profile.json', {})
    c4 = read(OUT / 'm2-c4-vectors.json', {})
    executable = identity(OUT / 'client.exe')
    build = read(OUT / 'build.json', {})
    assert build.get('completed') and build['executable_sha256'] == executable['sha256']
    for name, digest in build['inputs'].items():
        source = REPO / 'client' / name if name.replace('\\', '/').startswith('src/') else OUT / name
        if name == 'r1_lua.lib':
            linked = [Path(arg) for cmd in build['commands'] if cmd['name'] == 'link'
                      for arg in cmd['argv'] if Path(arg).name == name]
            assert len(linked) == 1, 'one explicit Lua import library required'
            source = linked[0]
        assert identity(source)['sha256'] == digest, 'compiled source changed: ' + name
    assert final['m1']['executable']['sha256'] == executable['sha256']
    assert c4.get('executable_sha256') == executable['sha256'], 'C4 outcomes must match the reported executable'
    assert final['m1']['vectors']['PASS'] == 707 and final['m1']['vectors']['FAIL'] == 0
    if repeat:
        assert repeat['m1']['executable']['sha256'] == executable['sha256'], 'repeat must use the same executable'
        assert repeat['m1']['vectors']['PASS'] == 707 and repeat['m1']['vectors']['FAIL'] == 0
    gates = [json.loads(line) for line in (OUT / 'memory-gates.jsonl').read_text().splitlines()]
    admitted = [r for r in gates if not r['wait_seconds']]
    waits = [r for r in gates if r['wait_seconds']]
    resume = read(OUT / 'm2-resume11.json', {})
    launch_gates = [r for r in gates if not resume or
                   r['time'] >= datetime.fromisoformat(resume['started_utc']).timestamp()]
    assert all(r['free_commit_mb'] >= 6144 for r in admitted)
    assert all(r['wait_seconds'] == 60 and r['free_commit_mb'] < 6144 for r in waits)
    preview = REPO / 'host/work/astra/20261011-c4b'
    preview.mkdir(parents=True, exist_ok=True)
    previews = []
    for frame in final['frames']:
        target = preview / Path(frame['path']).name
        shutil.copy2(directory / target.name, target)
        previews.append(identity(target))
    artifacts = {str(p.relative_to(REPO)): identity(p) for p in directory.iterdir() if p.is_file()}
    if args.repeat:
        artifacts.update({str(p.relative_to(REPO)): identity(p) for p in args.repeat.resolve().iterdir() if p.is_file()})
    artifacts['client/out/m2-c4-vectors.json'] = identity(OUT / 'm2-c4-vectors.json')
    results = dict(execution='PARTIAL' if final['contexts']['attempted'] else 'NOT RUN',
        repeatability=dict(frames=final['frame_stability'], repeated_load='NOT RUN' if not repeat else 'MEASURED',
            same_core_state=None if not repeat else final['core'].get('state') == repeat['core'].get('state'),
            same_context_ledger=None if not repeat else final['contexts']['ledger'] == repeat['contexts']['ledger'],
            same_frame_hashes=None if not repeat else [f['sha256'] for f in final['frames']] == [f['sha256'] for f in repeat['frames']]),
        conformance='NOT VERIFIED; independent owner-away Astra M2 reference, phase, regions and compositing absent',
        coverage=dict(source_identities=len(profile.get('source_hashes', {})),
            different_byte_import_names=len(profile.get('source_conflicts', [])),
            missing_import_declarations=len(profile.get('missing_declared_imports', [])),
            actual_context_attempts=final['contexts']['attempted'], unsupported_provider_calls=final['unsupported_calls']))
    report = dict(schema='C4b-M2-implementation-1', status='PARTIAL', recorded_utc=datetime.now(timezone.utc).isoformat(),
        branch='codex/C4b', stop_commit_preserved='430a84c', decision59='private CL2 Lua bundle; explicit --lua-dir; default unchanged',
        results=results, final=final, repeat=None if not repeat else {k:repeat[k] for k in
            ('directory', 'core', 'chunks', 'callbacks', 'calls', 'unsupported_calls', 'diagnostics', 'frames', 'frame_stability', 'commands')},
        vectors={k:c4[k] for k in ('PASS', 'FAIL', 'NOT RUN', 'families', 'executable_sha256', 'inputs')},
        vector_outcomes=[dict(id=r['id'], status=r['status'], errors=r['errors']) for r in c4['vectors']],
        executable=executable, build=build, deployment=read(directory / 'm2-deployment.json', []),
        previews=previews, memory_gate=dict(threshold_mb=6144, checks=len(gates), waits=waits,
            nominal_wait_seconds=sum(r['wait_seconds'] for r in waits), log=identity(OUT / 'memory-gates.jsonl')),
        resume=resume, launch_memory_gate=dict(checks=len(launch_gates),
            waits=sum(r['wait_seconds'] > 0 for r in launch_gates),
            nominal_wait_seconds=sum(r['wait_seconds'] for r in launch_gates)),
        commits=subprocess.check_output(['git', 'log', '--format=%H %s', '430a84c..HEAD'], cwd=REPO, text=True).splitlines(),
        role_boundary='14a COMPLIED: no host/work/analysis, Firaxis EXE/DLL inspection, original game, x86, Computer Use, downloads, protected input changes, .env, push or merge. Installed DATA through own loaders; runtime uses only private x64 CL2 copies. External status write is the exact owner-authorized C4b path.',
        limits=['Core callback transport and selected-object/scratch-deal bridge remain absent from supplied ABI.',
                'Progress raster, native source order and event order remain unresolved.',
                'Ponytail and implementer self-review; no independent M2 acceptance.'], artifacts=artifacts)
    serialized = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    assert len(serialized.encode('utf-8')) <= 1024*1024, 'evidence exceeds 1 MiB'
    (REPO / 'stand/evidence/c4b-m2.json').write_text(serialized, encoding='utf-8')
    write(OUT / 'm2-context-ledger.json', final['contexts'])
    print(json.dumps(dict(status=report['status'], contexts={k:v for k,v in final['contexts'].items() if k != 'ledger'},
        vectors=report['vectors']['families'], repeatability=results['repeatability'])))


if __name__ == '__main__':
    probe = context_ledger([dict(ordinal=0, instance='x', status='CONSTRUCTED')],
        dict(type='Context', instance='x', initialized=True, lua_failed=False), [], [], [dict(context='x', api='caught')])
    assert probe[0]['chunk_completed'] and not probe[0]['complete']
    assert probe[0]['scope'] == 'in-game'
    support = context_ledger([dict(ordinal=0, instance='ToolTips/child', status='DEFERRED')], {}, [], [], [])
    assert support[0]['scope'] == 'support' and not support[0]['complete']
    main()
