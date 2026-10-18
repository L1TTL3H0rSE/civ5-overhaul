"""Collect C5j receipts into stand/evidence/c5j-m3.json (bounded; hashes, no game files)."""
import datetime
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5g_check import STORAGE, usage
from c5h_evidence import gates, m3, read
from c5i_evidence import action_row, city_ribbon, refuse_prefix

RUNS = STORAGE / 'runs/core/runs'


def short(call):
    return dict(context=call.get('context'), source=call.get('handler_source'), line=call.get('handler_line'),
                phase=call.get('phase'), completed=call.get('completed'), diagnostic=call.get('diagnostic'))


def stage(run, out):
    """The C5j R129 stage of one report: leftover panel, refusals, notification, choice responses."""
    leftover = run.get('leftover_leader') or {}
    notes = []
    bridges = out / 'm2-bridges.json'
    if bridges.exists():
        notes = [dict(args=r.get('lua_args'), disposition=r.get('disposition'), push=r.get('current_cache_push_count'))
                 for r in read(bridges).get('cl4_callbacks') or [] if r.get('name') == 'ui.AddNotification']
    operations = out / 'm3-choice-operations.json'
    return dict(
        r129_decision_kind=run.get('r129_decision_kind'),
        leftover_leader=dict(leader_root_visible=leftover.get('leader_root_visible'), popups=leftover.get('popups'),
            leaving_deliveries=[dict(after=d.get('delivered_after'), listeners=[short(l) for l in d.get('listeners', [])])
                                for d in leftover.get('leaving_leader_deliveries') or []]),
        live_refusals=[dict(kind=r['kind'], status=r['status'], phase=r.get('phase'), error=r.get('error'),
            commands_submitted=r['commands_submitted'], sequence_unchanged=r['sequence_unchanged'], where=r.get('where'),
            callbacks=[short(c) for c in r.get('callbacks', [])]) for r in run.get('live_refusals') or []],
        production_notification=run.get('production_notification'), choice_ids=run.get('choice_ids'),
        notifications_delivered=notes,
        choice_operations=identity(operations) if operations.exists() else None,
        choice_operation_counts={k: len(v) for k, v in read(operations).items()} if operations.exists() else None,
        choice_ui_operations=read(operations).get('ui') if operations.exists() else None,
        last_control_query=run.get('last_control_query'),
        attempts=[dict(step=a['step'], status=a.get('status'), reason=a.get('reason'), control=a.get('control'),
            context=a.get('context'), mandatory_choice=a.get('mandatory_choice'),
            callbacks=[short(c) for c in a.get('callbacks', [])],
            commands=[c.get('request') for c in a.get('commands', [])]) for a in run.get('attempts', [])],
        checkpoints={k: dict(turn=v['legal'].get('turn'), phase=v['legal'].get('phase'), next_sequence=v['legal'].get('next_sequence'),
                             observation_sha256=v.get('observation_sha256'), state_sha256=v.get('state_sha256'))
                     for k, v in run.get('checkpoints', {}).items()},
        frames={k: v['sha256'] for k, v in run.get('frames', {}).items()},
        status=run.get('status'), reason=run.get('reason'), decisions=run.get('decisions_completed'), actions=run.get('actions_completed'))


def main():
    prep = read(OUT / 'c5h-preparation-cl14.json')
    evidence = dict(task='C5j', role='IMPLEMENTER 14a', branch='codex/C5j', bundle='cl14',
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), bundle_sums=prep['sums'],
        bundle_files={Path(r['copy']['path']).name: r['copy']['sha256'] for r in prep['copies']
                      if '\\core\\' in r['copy']['path'] and r['copy']['path'].endswith(('.dll', '.exe'))},
        preparation=identity(OUT / 'c5h-preparation-cl14.json'), builds={}, dev={}, c7d={}, frames={}, repeat={})
    cl15 = OUT / 'c5h-preparation-cl15.json'
    if cl15.exists():
        prep15 = read(cl15)
        evidence['cl15'] = dict(preparation=identity(cl15), sums=prep15['sums'], builds=['build-04'], dev=['dev-07'],
            cl14_core_and_receipts_set_aside=str(STORAGE / 'cl14-core-aside'),
            bundle_files={Path(r['copy']['path']).name: r['copy']['sha256'] for r in prep15['copies']
                          if '\\core\\' in r['copy']['path'] and r['copy']['path'].endswith(('.dll', '.exe'))})
    target = REPO / 'stand/evidence/c5j-m3.json'
    old = read(target) if target.exists() else {}
    for receipt_path in sorted(OUT.glob('c5j-build-[0-9][0-9].json')):
        step = receipt_path.stem[4:]
        receipt = read(receipt_path)
        for kind in ('accept', 'fresh'):
            path = OUT / ('c5j-m4-run-' + step + '-' + kind + '.json')
            if path.exists():
                r = read(path)
                evidence['c7d'].setdefault(step, {})[kind] = dict(exit=r['exit'], seconds=round(r['seconds']),
                    ui_result=r['ui_result'], owner_listing_equal=r['owner_listing']['equal'], receipt=identity(path))
        for path in sorted(OUT.glob('c5j-m4-' + step + '-*-equality.json')):
            evidence['c7d'].setdefault(step, {})[path.stem.split(step + '-')[1]] = dict(equal=read(path)['equal'], receipt=identity(path))
        frames = OUT / ('c5j-frames-m2-' + step + '-m3.json')
        if frames.exists():
            evidence['frames'][step] = [dict(phase=r['phase'], source_sha256=r['source']['sha256'],
                preview=Path(r['preview']['path']).name, preview_sha256=r['preview']['sha256']) for r in read(frames)]
        checks = RUNS / ('checks-' + step) / 'client/out'
        if not checks.exists():
            evidence['builds'][step] = dict(old.get('builds', {}).get(step, {}), run_storage='pruned after recording')
            continue
        if 'm3' not in receipt:
            evidence['builds'][step] = dict(status=receipt['status'], error=receipt.get('error'), receipt=identity(receipt_path))
            continue
        row = dict(executable=receipt['executable'], status=receipt['status'], m1=receipt['m1'], sv=receipt['sv'],
            m2={k: receipt['m2'][k] for k in ('count', 'gained', 'lost', 'addins_executed', 'addins_completed')},
            schema={c['name']: c['exit'] for c in receipt['commands'] if c['name'].startswith('schema')},
            m3=m3(step), receipt=identity(receipt_path))
        m2tree = checks / ('m2-' + step) / 'm2-tree.json'
        row['action_row_t128_m2'] = action_row(m2tree)['count']
        row['city_ribbon_rows_t128_m2'] = len(city_ribbon(m2tree))
        run = read(checks / ('m2-' + step + '-m3') / 'm3-ui-run.json')
        row['stage'] = stage(run, checks / ('m2-' + step + '-m3'))
        evidence['builds'][step] = row
    for path in sorted(OUT.glob('c5j-dev-*.json')):
        r = read(path)
        report = Path(r['report']['path']) if r.get('report') else None
        if report and report.exists():
            evidence['dev'][r['name']] = dict(executable=r['executable']['sha256'], exit=r['exit'], seconds=round(r['seconds']),
                receipt=identity(path), stage=stage(read(report), report.parent))
        else:
            evidence['dev'][r['name']] = dict(old.get('dev', {}).get(r['name'], {}), receipt=identity(path),
                status=r.get('status'), reason=r.get('reason'), run_storage='pruned after recording')
    for path in sorted(OUT.glob('c5j-repeat-*.json')):
        r = read(path)
        step = read(Path(r['parent_gates']['path']))['step']
        left = RUNS / ('checks-' + step) / 'client/out' / ('m2-' + step + '-m3') / 'm3-ui-run.json'
        right = Path(r['m3']['report']['path']) if 'm3' in r else None
        if not left.exists():
            evidence['repeat'][path.stem] = dict(old.get('repeat', {}).get(path.stem, {}), run_storage='pruned after recording')
            continue
        row = dict(receipt=identity(path), checked=step, refuse_prefix=refuse_prefix(left, right) if right and right.exists() else 'NOT RUN')
        if right and right.exists():
            a, b = read(left), read(right)
            sa, sb = stage(a, left.parent), stage(b, right.parent)
            row['r129'] = dict(
                checkpoint=sa['checkpoints'].get('R129') == sb['checkpoints'].get('R129'),
                frame=sa['frames'].get('R129') == sb['frames'].get('R129'),
                leftover=sa['leftover_leader'] == sb['leftover_leader'],
                refusals=[(x['kind'], x['status'], x['error']) for x in sa['live_refusals']] ==
                         [(x['kind'], x['status'], x['error']) for x in sb['live_refusals']],
                final=(sa['status'], sa['reason'], sa['decisions'], sa['actions']) == (sb['status'], sb['reason'], sb['decisions'], sb['actions']))
            row['r129']['equal'] = all(row['r129'].values())
        evidence['repeat'][path.stem] = row
    evidence['gates'] = dict(memory=gates('memory-gates.jsonl'), disk=gates('disk-gates.jsonl'))
    waits = OUT / 'native-process-waits.jsonl'
    evidence['gates']['native_process_waits'] = len(waits.read_text().splitlines()) if waits.exists() else 0
    evidence['storage_bytes'] = usage()
    data = json.dumps(evidence, indent=1) + '\n'
    assert len(data.encode()) < 1 << 20, 'evidence must stay below 1 MiB'
    target.write_text(data, encoding='utf-8')
    print('wrote', target, len(data))


if __name__ == '__main__':
    main()
