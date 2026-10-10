"""Account for the C2d provider closure using own-client outputs, never native acceptance."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from c3c_report import context_table, event_observation, load, write
from m1_report import nodes
from run_vectors import differences


def ledger(sources, tree, tooltip_tree, calls, missing, expected_routes):
    main = [row for row in sources if row['context'] != 'ToolTips']
    routes = [row['context'] for row in main if not row.get('include')]
    if routes != expected_routes:
        raise ValueError('eager route/order mismatch with the frozen 45-context manifest')
    result = context_table(main, list(nodes(tree)), calls, missing)
    counts = result['counts']
    callbacks = [row for row in calls if row['api'] == 'Lua.callback' and row['context'] in routes]
    counts.update(top_level_completed=sum(row['top_level_completed'] for row in result['contexts']),
                  callback_attempts=len(callbacks), callback_completed=sum(row.get('completed') is True for row in callbacks),
                  contexts_with_callbacks=sum(row['callback_count'] > 0 for row in result['contexts']),
                  contexts_with_failed_callbacks=sum(bool(row['failed_callbacks']) for row in result['contexts']))
    support = [row for row in sources if row['context'] == 'ToolTips' and not row.get('include')]
    if len(support) != 1 or not support[0].get('support_context'):
        raise ValueError('ToolTips must have its own single support-context record')
    support_callbacks = [row for row in calls if row['api'] == 'Lua.callback' and row['context'] == 'ToolTips']
    result['tooltip_support'] = dict(support[0], initialized=tooltip_tree['initialized'],
        diagnostic_free=not any(row['context'] == 'ToolTips' for row in missing),
        callbacks=support_callbacks,
        includes=[row for row in sources if row['context'] == 'ToolTips' and row.get('include')],
        denominator='separate support context; eager denominator remains 45')
    paired = {row['context']: row for row in sources if not row.get('include')}
    includes = [row for row in sources if row.get('include')]
    result['include_environment_verified'] = all(
        row.get('environment_ref') is not None and row['environment_ref'] == paired[row['context']].get('environment_ref')
        for row in includes)
    return result


def vector_accounting(spec, output, total=481):
    families, outcomes, computed, actual_count, errors = {}, [], [], 0, []
    for path in sorted(spec.glob('C2-*.json')):
        vectors = load(path)['vectors']
        response = load(output / (path.stem + '.result.json'))['results']
        if [row['id'] for row in response] != [row['id'] for row in vectors]:
            raise ValueError('missing/duplicate/out-of-order vector response: ' + path.stem)
        for row, vector in zip(response, vectors):
            if ('actual' in row) == ('error' in row):
                raise ValueError('vector needs exactly one actual result or execution error')
            actual_count += 'actual' in row
            if 'error' in row:
                errors.append(row)
            mismatches = [row['error']] if 'error' in row else differences(row['actual'], vector['expected'])
            computed.append(dict(id=row['id'], status='FAIL' if mismatches else 'PASS', errors=mismatches))
        outcomes.extend(row['id'] for row in response)
        family_results = computed[-len(response):]
        families[path.stem] = dict(PASS=sum(row['status'] == 'PASS' for row in family_results),
                                  FAIL=sum(row['status'] == 'FAIL' for row in family_results))
    summary = load(output / 'summary.json')
    # C2e ordered handoff step 6 adds 169 cases without changing C2d's audit.
    if len(outcomes) != total or len(set(outcomes)) != total or len(families) != 27:
        raise ValueError(f'requires {total} distinct outcomes in 27 families')
    if [row['id'] for row in summary['vectors']] != outcomes or summary['PASS'] + summary['FAIL'] != total:
        raise ValueError('vector summary does not account for every outcome')
    if summary['vectors'] != computed or summary['families'] != families or summary['PASS'] != sum(row['status'] == 'PASS' for row in computed):
        raise ValueError('vector summary disagrees with actual outcomes and unchanged expectations')
    return dict(total=total, families=summary['families'], PASS=summary['PASS'], FAIL=summary['FAIL'],
                actual_outcomes=actual_count, execution_errors=errors,
                failed=[row for row in summary['vectors'] if row['status'] != 'PASS'],
                expected_values='unchanged; native executable receives IDs and stimuli only')


def identity(path):
    return dict(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def frontier_observation(calls):
    result = {}
    for api in ('Modding.GetMapFiles', 'UI.GetMapPreview', 'Modding.GetModBrowserInstalledListings',
                'Modding.CanEnableMod', 'ContentManager.GetAllPackageIDs', 'Locale.Compare',
                'Control.BuildInstanceForControlAtIndex', 'Control.SetToolTipString',
                'UI.GetScratchDeal', 'OptionsManager.SetTurnNotifySmtpPassword_Cached'):
        rows = [row for row in calls if row['api'] == api]
        result[api] = dict(status='OBSERVED' if rows else 'NOT RUN', attempts=len(rows),
            per_context=dict(Counter(row['context'] for row in rows)),
            diagnostics=[row for row in rows if row.get('diagnostic')],
            table_results=[dict(context=row['context'], rows=len(value['value'])) for row in rows
                           for value in row.get('results', []) if isinstance(value.get('value'), list)])
    return result


def main():
    repo = Path(__file__).resolve().parents[2]
    out = repo / 'client/out'
    sources, calls, missing = [load(out / ('m1-' + name + '.json')) for name in ('lua', 'providers', 'missing')]
    unresolved_includes = load(out / 'm1-unresolved-includes.json')
    manifest = load(repo / 'client/spec/m1-main-menu-assets.json')
    contexts = ledger(sources, load(out / 'm1-tree.json'), load(out / 'm1-tooltip-tree.json'), calls, missing,
                      [row['instance_path'] for row in manifest['startup_postorder_conditional']])
    write(out / 'm1-contexts.json', contexts)
    effects = load(out / 'm1-provider-effects.json')
    events = event_observation(calls, effects)
    write(out / 'm1-events.json', events)
    vectors = vector_accounting(repo / 'client/spec/contract-vectors', out / 'vectors')
    gates = [json.loads(line) for line in (out / 'memory-gates.jsonl').read_text().splitlines()]
    admitted = [row for row in gates if not row['wait_seconds']]
    waits = [row for row in gates if row['wait_seconds']]
    if any(row['free_commit_mb'] < 6144 for row in admitted) or any(row['wait_seconds'] != 60 for row in waits):
        raise ValueError('memory gate violation')
    profile = load(out / 'c3c-profile.json')
    frozen_debug = load(repo / 'client/spec/contract-vectors/C2-DB.json')['vectors'][0]['input']['sqlite_snapshot']
    capture = load(out / 'm1-profile.json')
    run = load(out / 'c3e/step8/m1-command.json')
    if run['exit'] not in (0, 2) or run['executable_sha256'] != identity(out / 'client.exe')['sha256'] or run['profile_sha256'] != identity(out / 'c3c-profile.json')['sha256']:
        raise ValueError('final closure was not produced by the final executable/profile')
    if capture['physical_client'] != [3834, 2120] or capture['logical_screen'] != [1917, 1060] or capture['scale'] != 2:
        raise ValueError('final capture is not declared P2')
    for name in ('lua', 'providers', 'missing', 'tree', 'tooltip-tree', 'profile'):
        if (out / ('m1-' + name + '.json')).stat().st_mtime < run['started']:
            raise ValueError('stale closure output: ' + name)
    frames = capture.get('capture_frames', [])
    if not frames:
        raise ValueError('final own P2 frame missing')
    for frame in frames:
        path = (repo / frame['file']).resolve()
        if not path.is_relative_to(out.resolve()) or identity(path)['sha256'] != frame['sha256']:
            raise ValueError('own capture identity/path mismatch')
    baseline_png = 'fda8f35d9b92d8f4da935186539bda9528dd94c2b2f49d5366d6e40b629dc6e7'
    build = load(out / 'build.json')
    for name, digest in build['inputs'].items():
        path = repo / 'client' / name if name.replace('\\', '/').startswith('src/') else out / name
        if identity(path)['sha256'] != digest:
            raise ValueError('compiled input changed since final build: ' + name)
    if identity(out / 'client.exe')['sha256'] != build['executable_sha256']:
        raise ValueError('final executable changed')
    steps = []
    for directory in sorted((out / 'c3e').glob('step*')):
        step = dict(step=directory.name)
        for name, field in [('commands.json', 'commands'), ('m1-command.json', 'closure_command')]:
            if (directory / name).exists():
                step[field] = load(directory / name)
        if (directory / 'vector-summary.json').exists():
            summary = load(directory / 'vector-summary.json')
            step['vectors'] = {key: summary[key] for key in ('PASS', 'FAIL')}
        if (directory / 'build.json').exists():
            step['executable_sha256'] = load(directory / 'build.json')['executable_sha256']
        steps.append(step)
    complete = (contexts['counts']['completed'] == 45 and not missing and not unresolved_includes and contexts['include_environment_verified']
                and all(row['completed'] for row in contexts['includes']) and vectors['actual_outcomes'] == 481
                and vectors['FAIL'] == 0 and contexts['tooltip_support']['completed'])
    paths = [out / name for name in ('client.exe', 'build.json', 'c3c-profile.json', 'memory-gates.jsonl')]
    paths += sorted(out.glob('m1-*.json')) + sorted((out / 'vectors').glob('*.json'))
    paths += sorted((repo / 'client/spec/contract-vectors').glob('C2-*.json'))
    report = dict(schema='C3e-m1-1', task='C3e', status='DONE' if complete else 'PARTIAL',
        recorded_utc=datetime.now(timezone.utc).isoformat(), branch='codex/C3e', base='ede2caaa5f10fb189d5ce2c4cdbd8fccd9643886',
        owner_M1_acceptance='NOT VERIFIED; Astra/source/profile/pixel gates remain open',
        declared_profile_checkpoint='COMPLETE' if complete else 'PARTIAL',
        profile=dict(schema=profile['schema'], name=profile['name'], owner_parity=profile['owner_parity'],
            identities={name:profile[name] for name in ('database', 'localization', 'history')}, provenance=profile['provenance']),
        data_drift=dict(vector_debug_snapshot=frozen_debug, runtime_debug_snapshot=profile['database'],
            differs=profile['database']['sha256'] != frozen_debug['sha256'],
            handling='hash-identified frozen copies retained under own client/out/data; expectations and snapshots unchanged'),
        vectors=vectors, contexts=contexts, events=events,
        diagnostics=dict(total=len(missing), labels=dict(Counter(row['api'] for row in missing)), records=missing),
        provider_records=len(calls), member_captures=[row for row in calls if row.get('stage') == 'member capture'],
        gameplay_invocations=[row for row in calls if 'enter_sequence' in row and row['api'] in
                              ('UI.GetHeadSelectedCity', 'UI.GetNumCurrentDeals', 'UI.LoadCurrentDeal')],
        unresolved_includes=unresolved_includes,
        frontier=frontier_observation(calls),
        scratch_deal_calls=[row for row in calls if row['api'] == 'UI.GetScratchDeal'],
        locale_backend=effects.get('locale_backend'),
        side_effects={key:effects.get(key) for key in ('store_writes', 'backend_calls', 'downloads_started', 'resolution_changes')},
        capture=dict(run=run, physical=capture['physical_client'], logical=capture['logical_screen'], frames=frames, c3d_baseline_sha256=baseline_png,
            changed_vs_c3d=frames[0]['sha256'] != baseline_png if frames else None, pixel_acceptance='NOT VERIFIED; no pixel comparison/tuning in C3e'),
        build=build, steps=steps,
        memory_gate=dict(threshold_mb=6144, checks=len(gates), admissions=len(admitted), waits=waits,
            nominal_wait_seconds=sum(row['wait_seconds'] for row in waits), minimum_admitted_mb=min(row['free_commit_mb'] for row in admitted),
            log=identity(out/'memory-gates.jsonl'), processes_killed=0),
        role_boundary='14a COMPLIED: no analysis artifacts, Firaxis EXE/DLL inspection, .env, Computer Use, game/engine runs, downloads, protected-input changes, push or merge; game DATA only through own loaders; only authorized external write is C3e impl-status.md',
        review='implementer and Ponytail self-review, not independent acceptance',
        artifacts={str(path.relative_to(repo)).replace('\\','/'):identity(path) for path in paths})
    data = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    if len(data.encode()) > 1024*1024:
        raise ValueError('C3e evidence exceeds 1 MiB')
    (repo / 'stand/evidence/c3e-m1.json').write_text(data, encoding='utf-8')
    print(json.dumps(dict(status=report['status'], contexts=contexts['counts'], vectors={key:vectors[key] for key in ('total','actual_outcomes','PASS','FAIL')})))


if __name__ == '__main__':
    main()
