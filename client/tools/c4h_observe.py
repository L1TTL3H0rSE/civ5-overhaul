"""Fixed C4h context/addin envelope and separate lifecycle evidence, never inferred execution."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from c4b_profile import OUT, identity
from c4b_report import read
from c4d_report import short_source
from c4f_report import observed
from sv_storage import write


def lifecycle(directory):
    phases = defaultdict(lambda: defaultdict(list))
    sources = []
    path = directory / 'm2-execution.jsonl'
    if not path.exists():
        return phases, sources
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            event = json.loads(line)
            stage, value = event['stage'], event.get('value', {})
            context = value.get('context')
            if not context:
                continue
            phase = {'context registration': 'registration', 'initialization exit': 'init',
                     'chunk exit': 'top_level', 'native-event callback': 'native_event',
                     'context teardown': 'teardown'}.get(stage)
            if stage == 'callback exit':
                phase = value.get('phase', 'callback')
            if phase:
                record = {k: short_source(value[k]) for k in ('source', 'event', 'completed', 'diagnostic',
                    'failure', 'sequence', 'environment_identity', 'listener_pending',
                    'shutdown_handler_registered', 'failed_source') if k in value}
                phases[context][phase].append(record)
                if stage == 'chunk exit':
                    sources.append(dict(context=context, **record))
    return phases, sources


def summarize(directory):
    run = observed(directory)
    profile = read(directory / 'm2-profile.json', read(directory / 'sv-profile.json', {}))
    declared = profile['context_manifest']['contexts']
    fixed = [r for r in declared if r['phase'] == 'XML eager' and r['id'] < 125]
    assert len(fixed) == 125 and {r['id'] for r in fixed} == set(range(125))
    actual = {r['instance']: r for r in run['contexts']['ledger']}
    phases, sources = lifecycle(directory)
    fresh = any('registration' in value for value in phases.values())
    # Decision 130: a context that was issued or consumed an unresolved world Z is never complete.
    unresolved = defaultdict(list)
    for row in read(directory / 'm2-effects.json', {}).get('unresolved_z', {}).values():
        unresolved[row['context']].append(row)
    ledger = []
    for source in fixed:
        ancestors = sorted((r for r in fixed if r['route'] == source['route'] or source['route'].startswith(r['route'] + '/')),
                           key=lambda r: len(r['route']))
        name = '/'.join(r['route'].rsplit('/', 1)[-1].lstrip('@') for r in ancestors)
        row = actual.get(name, dict(instance=name, complete=False, source_status='NOT RUN',
                                  chunk_completed=False, capture_complete=False))
        row = dict(row, manifest_id=source['id'], manifest_route=source['route'], phases=dict(phases[name]))
        if fresh:
            registered = row['phases'].get('registration', [])
            initialized = row['phases'].get('init', [])
            row['complete'] &= bool(registered) and all(r.get('completed') for r in registered)
            row['complete'] &= bool(initialized) and all(r.get('completed') for r in initialized)
            row['complete'] &= bool(row['phases'].get('teardown'))
        if unresolved.get(name):
            row.update(complete=False, ledger_class='UNRESOLVED-Z', unresolved_z=sum(r['count'] for r in unresolved[name]))
        ledger.append(row)
    chunks = read(directory / 'm2-lua.json', [])
    loads = read(directory / 'm2-context-loads.json', [])
    addins = []
    for source in declared:
        if not source['phase'].startswith('InGame addin'):
            continue
        # A declaration, captured loader or include is not execution of the addin root.
        attempts = [r for r in loads if r.get('manifest_id') == source['id']]
        executed = [r for r in chunks if not r.get('include') and
                    r.get('path') in source['lua'] and
                    r.get('sha256') == source['source_hashes'].get(r.get('path'))]
        addins.append(dict(id=source['id'], request=source['request'], route=source['route'],
            attempted=len(attempts), executed=len(executed), completed=sum(r.get('completed', False) for r in executed),
            records=[{k:r[k] for k in ('context', 'path', 'sha256', 'completed', 'failure') if k in r} for r in executed],
            lifecycles=[dict(context=name, phases=dict(phases[name]))
                        for name in sorted({r['context'] for r in executed})],
            status='EXECUTED' if executed else 'NOT RUN'))
    assert len(addins) == 22
    return dict(directory=run['directory'], legacy_c4f_counts={k:v for k,v in run['contexts'].items() if k != 'ledger'},
        contexts=dict(target=125, complete=sum(r['complete'] for r in ledger),
        capture_complete=sum(r.get('capture_complete', False) for r in ledger),
        attempted=sum(r['source_status'] != 'NOT RUN' for r in ledger), ledger=ledger,
        unresolved_z=dict(manifests=sorted(r['manifest_id'] for r in ledger if r.get('ledger_class') == 'UNRESOLVED-Z'),
            rows=sorted(sum(unresolved.values(), []), key=lambda r: r['first_sequence']))),
        addins=dict(target=22, executed=sum(bool(r['executed']) for r in addins),
            completed=sum(bool(r['completed']) for r in addins), ledger=addins),
        phases_meaning='Absent phase is NOT RUN; no-handler context teardown is recorded separately. Clean lifecycle includes shutdown failures.',
        source_execution=sources, core=run['core'], frames=run['frames'], frame_stability=run['frame_stability'],
        frame_intervals=run['frame_intervals'], visible_hud_controls=run['visible_hud_controls'],
        draw_statuses=run['draw_statuses'], diagnostics=run['diagnostics'], failures=run['frontier'],
        callback_counts={k:run['callbacks'][k] for k in ('total', 'completed')},
        native_callback_names=dict(Counter(r['name'] for r in run['bridges'].get('cl4_callbacks', []))),
        cl5_ui=read(directory / 'm2-effects.json', {}).get('cl5_ui_readback'),
        cl5_timer=read(directory / 'm2-effects.json', {}).get('cl5_timer_readback'),
        artifacts=[identity(directory / name) for name in ('m2-context-loads.json', 'm2-lua.json',
            'm2-calls.json', 'm2-execution.jsonl', 'm2-draw-ownership.json', 'm2-core.json') if (directory / name).exists()])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint')
    args = parser.parse_args()
    assert args.checkpoint.replace('-', '').isalnum()
    result = summarize(OUT / ('m2-' + args.checkpoint))
    target = OUT / ('m2-' + args.checkpoint) / 'c4h-observed.json'
    write(target, result)
    print(json.dumps({k:{a:b for a,b in result[k].items() if a != 'ledger'} for k in ('contexts', 'addins')}))
