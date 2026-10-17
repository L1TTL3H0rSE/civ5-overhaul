"""Collect C5i receipts into stand/evidence/c5i-m3.json (bounded; hashes, no game files)."""
import datetime
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5g_check import STORAGE, usage
from c5h_evidence import gates, m3, prefix, read

RUNS = STORAGE / 'runs/core/runs'


def tree_nodes(path):
    nodes, parents = [], {}

    def walk(node, parent):
        parents[id(node)] = parent
        nodes.append(node)
        for child in node.get('children', []):
            walk(child, node)
    walk(read(path), None)
    return nodes, parents


def action_row(path):
    nodes, _ = tree_nodes(path)
    stack = next(n for n in nodes if n.get('id') == 'DiploCornerStack')
    cells = [dict(id=c['id'], texture=c.get('texture'), rect=c['rect']) for c in stack['children']
             if not c['hidden'] and c['rect'][2] and c['rect'][3]]
    return dict(count=len(cells), left_to_right=sorted(cells, key=lambda c: c['rect'][0]),
                span=[min(c['rect'][0] for c in cells), max(c['rect'][0] + c['rect'][2] for c in cells)] if cells else None)


def city_ribbon(path):
    nodes, parents = tree_nodes(path)
    rows = []
    for n in nodes:
        if n.get('id') == 'Name' and n.get('font') == 'TwCenMT14' and not n.get('hidden'):
            button = parents[id(parents[id(n)])]
            stacks = [c for c in button['children'] if c.get('type') == 'Stack']
            if len(stacks) != 2 or not any(c.get('id') == 'BuildIcon' for c in button['children']):
                continue
            rows.append(dict(name=n.get('text'), stacks=[dict(rect=s['rect'], labels=[dict(id=l['id'], text=l.get('text'), rect=l['rect'])
                for l in s['children'] if not l.get('hidden')]) for s in stacks],
                row_center_separation=(stacks[1]['rect'][1] + stacks[1]['rect'][3] / 2) - (stacks[0]['rect'][1] + stacks[0]['rect'][3] / 2),
                label_row_gap=min(l['rect'][1] for l in stacks[1]['children'] if not l.get('hidden') and l['rect'][3]) -
                    max(l['rect'][1] + l['rect'][3] for l in stacks[0]['children'] if not l.get('hidden') and l['rect'][3])))
    return rows


def notifications(out):
    effects = read(out / 'm2-bridges.json')
    callbacks = effects.get('cl4_callbacks') or []
    calls = read(out / 'm2-calls.json')
    rebroadcasts = [json.loads(l) for l in (out / 'm2-core-calls.jsonl').read_text(encoding='utf-8').splitlines()
                    if 'RebroadcastNotifications' in l and '"core return"' in l]
    return dict(native_cache=effects.get('cl4_notifications'), client_initial_rebroadcast=effects.get('cl4_initial_rebroadcast'),
        lua_rebroadcasts=[dict(context=r['context'], line=r['line']) for r in rebroadcasts],
        listeners=[dict(api=c['api'], context=c['context']) for c in calls if c.get('api') in ('Events.NotificationAdded.Add', 'Events.NotificationRemoved.Add')],
        add_rows=[dict(seq=r.get('seq'), disposition=r.get('disposition'), args=r.get('lua_args')) for r in callbacks if r.get('name') == 'ui.AddNotification'],
        remove_rows=[dict(seq=r.get('seq'), disposition=r.get('disposition'), args=r.get('lua_args')) for r in callbacks if r.get('name') == 'ui.RemoveNotification'],
        save_data=effects.get('c5i_save_data'))


def refuse_prefix(left, right):
    a, b = read(left), read(right)
    same = lambda f: f(a) == f(b)
    fields = dict(
        france_legal=same(lambda r: r['checkpoints']['T128-leader-1']['legal']),
        france_ui=same(lambda r: r['checkpoints']['T128-leader-1']['ui']),
        france_observation=same(lambda r: r['checkpoints']['T128-leader-1']['observation_sha256']),
        france_frame=same(lambda r: r['frames']['T128-leader-1']['sha256']),
        back_callbacks=same(lambda r: [(c['context'], c['completed'], c.get('diagnostic')) for c in r['attempts'][0]['callbacks']]),
        response_refusals=same(lambda r: [x.get('request') for x in r.get('response_refusals') or []]),
        venice_legal=same(lambda r: r['checkpoints']['T128-leader-2']['legal']),
        venice_ui=same(lambda r: r['checkpoints']['T128-leader-2']['ui']),
        venice_observation=same(lambda r: r['checkpoints']['T128-leader-2']['observation_sha256']),
        venice_frame=same(lambda r: r['frames']['T128-leader-2']['sha256']),
        answer_frame=same(lambda r: r['frames']['T128-leader-1-answer']['sha256']),
        commands=same(lambda r: [x.get('request') for x in r.get('commands') or []]),
        refuse_request=same(lambda r: r['attempts'][1].get('pending_request')),
        refuse_callbacks=same(lambda r: [(c['context'], c['completed'], c.get('diagnostic')) for c in r['attempts'][1]['callbacks']]),
        refuse_answer_frame=same(lambda r: r['frames'].get('T128-leader-2-answer', {}).get('sha256')),
        continuations=same(lambda r: [(c.get('decision_kind'), c.get('blocking_type'), [x['request'] for x in (c.get('legal') or {}).get('commands', [])])
                                      for c in r.get('continuations') or []]),
        final=same(lambda r: (r['status'], r.get('reason'), r['decisions_completed'], r['actions_completed'])))
    return dict(fields=fields, equal=all(fields.values()),
                scope='Prefix through the original Refuse (TradeLogic.lua:517) and, where reached, the following continuation.')


def main():
    prep = read(OUT / 'c5h-preparation-cl13.json')
    evidence = dict(task='C5i', role='IMPLEMENTER 14a', branch='codex/C5i', bundle='cl13',
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), bundle_sums=prep['sums'],
        bundle_files={Path(r['copy']['path']).name: r['copy']['sha256'] for r in prep['copies']
                      if '\\core\\' in r['copy']['path'] and r['copy']['path'].endswith(('.dll', '.exe'))},
        preparation=identity(OUT / 'c5h-preparation-cl13.json'), builds={}, c7d={}, frames={})
    cl14 = OUT / 'c5h-preparation-cl14.json'
    if cl14.exists():
        prep14 = read(cl14)
        evidence['cl14'] = dict(preparation=identity(cl14), sums=prep14['sums'], builds=['build-07', 'build-08'],
            cl13_core_set_aside=str(STORAGE / 'cl13-core-aside'),
            bundle_files={Path(r['copy']['path']).name: r['copy']['sha256'] for r in prep14['copies']
                          if '\\core\\' in r['copy']['path'] and r['copy']['path'].endswith(('.dll', '.exe'))})
    target = REPO / 'stand/evidence/c5i-m3.json'
    old = read(target) if target.exists() else {}
    previous = old.get('builds', {})
    for receipt_path in sorted(OUT.glob('c5i-build-[0-9][0-9].json')):
        step = receipt_path.stem[4:]
        receipt = read(receipt_path)
        if not (RUNS / ('checks-' + step)).exists():  # pruned run storage: keep the recorded row
            evidence['builds'][step] = dict(previous[step], run_storage='pruned after recording')
            continue
        if 'm3' not in receipt:
            evidence['builds'][step] = dict(status=receipt['status'], error=receipt.get('error'), receipt=identity(receipt_path))
            continue
        checks = RUNS / ('checks-' + step) / 'client/out'
        row = dict(executable=receipt['executable'], status=receipt['status'], m1=receipt['m1'], sv=receipt['sv'],
            m2={k: receipt['m2'][k] for k in ('count', 'gained', 'lost', 'addins_executed', 'addins_completed')},
            schema={c['name']: c['exit'] for c in receipt['commands'] if c['name'].startswith('schema')},
            m3=m3(step), receipt=identity(receipt_path))
        m2tree = checks / ('m2-' + step) / 'm2-tree.json'
        row['action_row_t128_m2'] = action_row(m2tree)
        row['city_ribbon_t128_m2'] = city_ribbon(m2tree)
        clock = {n['id']: dict(text=n.get('text'), rect=n['rect'], font=n.get('font')) for n in tree_nodes(m2tree)[0]
                 if n.get('id') in ('CurrentTime', 'CurrentDate', 'CurrentTurn')}
        frame = read(checks / ('m2-' + step) / 'm2-render.json')['frames'][-1]
        clock['frame'] = dict(sha256=frame['sha256'], utc=datetime.datetime.fromtimestamp(frame['utc'], datetime.timezone.utc).isoformat(),
            local_offset=str(datetime.datetime.now().astimezone().utcoffset()),
            comparison='NOT SYNCHRONIZED with A5 (A5 23:54); local wall clock HH:MM at frame time')
        row['top_panel_clock_t128_m2'] = clock
        run = read(checks / ('m2-' + step + '-m3') / 'm3-ui-run.json')
        row['continuations'] = [dict(id=c.get('id'), decision_kind=c.get('decision_kind'), blocking_type=c.get('blocking_type'),
            error=c.get('error'), requests=[x['request'] for x in (c.get('legal') or {}).get('commands', [])][:8])
            for c in run.get('continuations') or []]
        row['r129_pending_decision'] = run.get('r129_pending_decision')
        row['notifications_m3'] = notifications(checks / 'core/runs' / (step + '-m3') / 'client/out')
        evidence['builds'][step] = row
    for receipt_path in sorted(OUT.glob('c5i-build-[0-9][0-9].json')):
        step = receipt_path.stem[4:]
        for kind in ('accept', 'fresh'):
            path = OUT / ('c5i-m4-run-' + step + '-' + kind + '.json')
            if path.exists():
                r = read(path)
                evidence['c7d'].setdefault(step, {})[kind] = dict(exit=r['exit'], seconds=round(r['seconds']),
                    ui_result=r['ui_result'], owner_listing_equal=r['owner_listing']['equal'], receipt=identity(path))
        for path in sorted(OUT.glob('c5i-m4-' + step + '-*-equality.json')):
            evidence['c7d'].setdefault(step, {})[path.stem.split(step + '-')[1]] = dict(equal=read(path)['equal'], receipt=identity(path))
        frames = OUT / ('c5i-frames-m2-' + step + '-m3.json')
        if frames.exists():
            evidence['frames'][step] = [dict(phase=r['phase'], source_sha256=r['source']['sha256'],
                preview=Path(r['preview']['path']).name, preview_sha256=r['preview']['sha256']) for r in read(frames)]
    evidence['repeat'] = {}
    for path in sorted(OUT.glob('c5i-repeat-*.json')):
        r = read(path)
        step = read(Path(r['parent_gates']['path']))['step']
        left = RUNS / ('checks-' + step) / 'client/out' / ('m2-' + step + '-m3') / 'm3-ui-run.json'
        right = Path(r['m3']['report']['path']) if 'm3' in r else None
        if not left.exists() and path.stem in old.get('repeat', {}):  # pruned run storage: keep the recorded row
            evidence['repeat'][path.stem] = dict(old['repeat'][path.stem], run_storage='pruned after recording')
            continue
        evidence['repeat'][path.stem] = dict(receipt=identity(path), checked=step,
            prefix=(prefix(left, right) if read(left).get('response_refusals') else 'see refuse_prefix (no response refusals on this bundle)')
                if right and right.exists() else 'NOT RUN',
            refuse_prefix=refuse_prefix(left, right) if right and right.exists() else 'NOT RUN')
    evidence['gates'] = dict(memory=gates('memory-gates.jsonl'), disk=gates('disk-gates.jsonl'))
    waits = OUT / 'native-process-waits.jsonl'
    evidence['gates']['native_process_waits'] = len(waits.read_text().splitlines()) if waits.exists() else 0
    evidence['storage_bytes'] = usage()
    path = REPO / 'stand/evidence/c5i-m3.json'
    data = json.dumps(evidence, indent=1) + '\n'
    assert len(data.encode()) < 1 << 20, 'evidence must stay below 1 MiB'
    path.write_text(data, encoding='utf-8')
    print('wrote', path, len(data))


if __name__ == '__main__':
    main()
