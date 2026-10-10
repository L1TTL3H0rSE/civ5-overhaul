"""Verify C3g outputs and write the bounded provider checkpoint evidence."""
from collections import Counter
from datetime import datetime, timezone
import json
import subprocess

from c3c_report import event_observation, load, write
from c3e_report import frontier_observation, identity, ledger, vector_accounting
from c3g_check import BASELINE, OUT, REPO


def main():
    sources, calls, missing = [load(OUT / f'm1-{name}.json') for name in ('lua', 'providers', 'missing')]
    manifest = load(REPO / 'client/spec/m1-main-menu-assets.json')
    contexts = ledger(sources, load(OUT / 'm1-tree.json'), load(OUT / 'm1-tooltip-tree.json'), calls, missing,
                      [r['instance_path'] for r in manifest['startup_postorder_conditional']])
    write(OUT / 'm1-contexts.json', contexts)
    vectors = vector_accounting(REPO / 'client/spec/contract-vectors', OUT / 'vectors', 707)
    vectors['NOT RUN'] = 0
    vectors['outcomes'] = [dict(id=r['id'], status=r['status']) for r in load(OUT / 'vectors/summary.json')['vectors']]
    effects = load(OUT / 'm1-provider-effects.json')
    profile = load(OUT / 'c3c-profile.json')
    capture = load(OUT / 'm1-profile.json')
    build = load(OUT / 'build.json')
    assert build['completed'] and identity(OUT / 'client.exe')['sha256'] == build['executable_sha256']
    for name, digest in build['inputs'].items():
        path = REPO / 'client' / name if name.replace('\\', '/').startswith('src/') else OUT / name
        assert identity(path)['sha256'] == digest, 'compiled input changed: ' + name
    checkpoints = [load(p) for p in sorted((OUT / 'c3g').glob('*/checkpoint.json'), key=lambda p: p.stat().st_mtime)]
    final = checkpoints[-1]
    assert final['self_test_exit'] == 0, 'final self-test did not pass'
    assert final['vectors'] == {k:vectors[k] for k in ('total', 'actual_outcomes', 'PASS', 'FAIL')}
    assert final['executable'] == identity(OUT / 'client.exe') and final['profile'] == identity(OUT / 'c3c-profile.json')
    final_dir = OUT / 'c3g' / final['step']
    commands = load(final_dir / 'commands.json')
    started = next(c['started'] for c in commands if c['name'] == 'capture')
    assert all((OUT / f'm1-{n}.json').stat().st_mtime >= started for n in ('lua', 'tree', 'providers', 'missing', 'profile'))
    assert capture['physical_client'] == [3834, 2120] and capture['logical_screen'] == [1917, 1060]
    assert capture['capture_frames'] == final['frames']
    for frame in capture['capture_frames']:
        assert identity(REPO / frame['file'])['sha256'] == frame['sha256']
    gates = [json.loads(line) for line in (OUT / 'memory-gates.jsonl').read_text().splitlines()]
    admitted = [r for r in gates if not r['wait_seconds']]
    waits = [r for r in gates if r['wait_seconds']]
    assert admitted and all(r['free_commit_mb'] >= 6144 for r in admitted)
    assert all(r['wait_seconds'] == 60 and r['free_commit_mb'] < 6144 for r in waits)
    # EULA and newly reached hidden-map text diagnostics remain outside provider closure.
    unknown = [r for r in calls if r.get('diagnostic')]
    unresolved = load(OUT / 'm1-unresolved-includes.json')
    complete = (contexts['counts']['completed'] == 45 and vectors['PASS'] == 707 and
        vectors['actual_outcomes'] == 707 and not unknown and not unresolved and
        contexts['include_environment_verified'] and all(r['completed'] for r in contexts['includes']) and
        contexts['tooltip_support']['completed'])
    for call in calls:
        if call['api'] == 'OptionsManager.SetTurnNotifySmtpPassword_Cached':
            assert all(a.get('redacted') is True and 'value' not in a for a in call['args']), 'SMTP trace not redacted'
    maps = [r for r in calls if r['api'] == 'Modding.GetMapFiles']
    map_routes = [r['context'] for r in maps]
    assert len(map_routes) == 3 and len(set(map_routes)) == 3
    assert all(len(r['results'][0]['value']) == 29 for r in maps), 'map listings were reduced'
    map_calls = {route:[r for r in calls if r['api'] == 'UI.GetMapPreview' and r['context'] == route] for route in map_routes}
    for route, rows in map_calls.items():
        assert len(rows) == 23 and sum(r.get('return_arity') == 0 for r in rows) == 18, 'Map_Sizes/Lua filtering changed'
        assert sum(r.get('return_arity') == 1 and r['results'][0]['type'] == 'table' for r in rows) == 5
    assert len(effects.get('map_reads', [])) == 15
    forbidden = ('Steam.GetCloudSaves', 'UI.SaveFileList', 'UI.GetCurrentGameState', 'Modding.UpdateModdingSystem', 'Modding.InstallMods',
                 'OptionsManager.CommitGameOptions', 'OptionsManager.SaveAudioOptions')
    assert not any(r['api'] in forbidden for r in calls), 'deferred provider invoked during eager checkpoint'
    for key in ('store_writes', 'backend_calls', 'downloads_started', 'resolution_changes'):
        assert effects[key] == [], 'unexpected eager side effect: ' + key
    frozen = load(REPO / 'client/spec/contract-vectors/C2-DB.json')['vectors'][0]['input']['sqlite_snapshot']
    paths = [OUT / n for n in ('client.exe', 'build.json', 'c3c-profile.json', 'memory-gates.jsonl')]
    paths += sorted(OUT.glob('m1-*.json')) + sorted((OUT / 'vectors').glob('*.json'))
    paths += sorted((REPO / 'client/spec/contract-vectors').glob('C2-*.json'))
    paths += [REPO / 'client/tools' / name for name in ('c3g_check.py', 'c3g_report.py', 'run_vectors.py')]
    paths += sorted((OUT / 'c3g').glob('*.log')) + sorted((OUT / 'c3g').glob('*/self-test.log'))
    commits = subprocess.check_output(['git', 'log', '--format=%H %s', '3e6c423774141578331d4344db15ef2de844a48a..HEAD'], cwd=REPO, text=True).splitlines()
    report = dict(schema='C3g-m1-1', task='C3g', status='DONE' if complete else 'PARTIAL',
        recorded_utc=datetime.now(timezone.utc).isoformat(), branch='codex/C3g',
        base='3e6c423774141578331d4344db15ef2de844a48a',
        declared_profile_checkpoint='COMPLETE' if complete else 'PARTIAL',
        owner_M1_acceptance='NOT VERIFIED; Astra MEASURE-C2E-SOURCES/PIPELINE/BC1 and pixels remain open',
        profile=dict(schema=profile['schema'], name=profile['name'], owner_parity=profile['owner_parity'],
            identities={k:profile[k] for k in ('database', 'localization', 'history')},
            data_copies=profile['copy_inputs'], provenance=profile['provenance']),
        data_drift=dict(vector_debug_snapshot=frozen, runtime_debug_snapshot=profile['database'],
            differs=frozen['sha256'] != profile['database']['sha256'], handling='frozen copies and expectations preserved'),
        vectors=vectors, contexts=contexts, events=event_observation(calls, effects),
        diagnostics=dict(total=len(missing), labels=dict(Counter(r['api'] for r in missing)), records=missing),
        provider_records=len(calls), provider_failures=unknown, unresolved_includes=unresolved,
        map_routes={route:dict(listing_rows=29, preview_calls=len(rows), lua_zero_results=sum(r['return_arity'] == 0 for r in rows),
            successful_file_previews=sum(r['return_arity'] == 1 for r in rows)) for route, rows in map_calls.items()},
        deferred_provider_invocations=[],
        frontier=frontier_observation(calls),
        side_effects={k:effects.get(k) for k in ('store_writes', 'backend_calls', 'downloads_started', 'resolution_changes')},
        capture=dict(physical=capture['physical_client'], logical=capture['logical_screen'], frames=capture['capture_frames'],
            c3f_sha256=BASELINE, changed_vs_c3f=not final['matches_c3f'], pixel_acceptance='NOT VERIFIED'),
        build=build, checkpoints=checkpoints, commits=commits,
        runs={p.parent.name:load(p) for p in sorted((OUT / 'c3g').glob('*/commands.json'))},
        memory_gate=dict(threshold_mb=6144, checks=len(gates), admissions=len(admitted), waits=waits,
            nominal_wait_seconds=sum(r['wait_seconds'] for r in waits), minimum_admitted_mb=min(r['free_commit_mb'] for r in admitted),
            log=identity(OUT / 'memory-gates.jsonl'), processes_killed=0),
        role_boundary='14a COMPLIED: no host/work/analysis, Firaxis EXE/DLL inspection, .env, Computer Use, game/engine runs, downloads, protected-input changes, push or merge. DATA through own loaders. Only external write: owner C3g impl-status.md.',
        review='implementer and Ponytail self-review, not independent acceptance',
        limits=['Deferred interaction/update/cloud/save callbacks NOT RUN', 'Owner native profile and malformed-input equivalence NOT VERIFIED'],
        artifacts={str(p.relative_to(REPO)).replace('\\', '/'):identity(p) for p in paths})
    data = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    assert len(data.encode()) <= 1024*1024, 'evidence exceeds 1 MiB'
    (REPO / 'stand/evidence/c3g-m1.json').write_text(data, encoding='utf-8')
    print(json.dumps(dict(status=report['status'], contexts=contexts['counts'], vectors=final['vectors'], frame=final['matches_c3f'])))


if __name__ == '__main__':
    main()
