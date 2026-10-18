"""Collect C5n receipts into stand/evidence/c5n-m3.json (bounded; hashes, no game files)."""
import datetime
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5g_check import STORAGE, usage
from c5h_evidence import gates, read
from c5i_evidence import refuse_prefix
from c5j_evidence import RUNS
from c5k_evidence import c5k_stage, compare


def c5n_stage(run, out):
    """C5k stage plus the C5n resume rows, idle dry runs and per-action checkpoints."""
    row = c5k_stage(run, out)
    row['resume_rows'] = resume_rows(out)
    row['dry_runs'] = {k: dry(v) for k, v in run.items() if k == 't129_idle_dry_run' or k.startswith('after_fortify_')}
    row['native_census'] = run.get('native_census')
    row['commands'] = [c.get('request') + ' -> ' + str(c.get('outcome')) for c in run.get('commands', [])]
    row['helpers'] = run.get('helpers')
    return row


def later(a, b):
    """Equality at the checkpoints between R129 and H130 (Library, T129 idle, each fortify/cycle, End Turn)."""
    names = [k for k in a.get('checkpoints', {}) if k not in ('R129', 'H130') and not k.startswith('T128')]
    result = {}
    for name in names:
        x, y = a['checkpoints'][name], b.get('checkpoints', {}).get(name)
        result[name] = 'NOT RUN' if not y else {k: x.get(k) == y.get(k) for k in ('observation_sha256', 'legal', 'ui', 'hud')}
    return result


def dry(v):
    query = lambda q: dict(matches=q.get('rendered_enabled_unoccluded_matches'), rejected=q.get('rejected')) if isinstance(q, dict) else q
    return dict(head_unit=v.get('head_unit'), selection=v.get('ui_state_selection'), unit_panel=v.get('unit_panel'),
        top_panel_turn=v.get('top_panel_turn'), top_panel_date=v.get('top_panel_date'), end_turn_text=v.get('end_turn_text'),
        unit_cycle=query(v.get('unit_cycle')), fortify=query(v.get('fortify')), end_turn=query(v.get('end_turn')))


def resume_rows(out):
    """Every engine callback row from the T129 activation on, in stream order, with its client disposition."""
    path = out / 'm2-bridges.json'
    if not path.exists():
        return None
    rows = read(path).get('cl4_callbacks') or []
    start = next((i for i, r in enumerate(rows) if r['name'] == 'ui.doTurn'), None)
    if start is None:
        return None
    result, counted = [], {}
    for r in rows[start:]:
        if r['name'].startswith('engine.Gameplay') and r['name'] != 'engine.GameplayUnitShouldDimFlag':
            continue  # world presentation rows (FX, minimap, embark) are outside the resume contract
        payload = {p['name']: p['value'] for p in r.get('payload') or []}
        callbacks = sorted({(c.get('context', '')[-40:], c.get('handler_line'), c.get('completed')) for c in r.get('callbacks', [])})
        if r['name'] in ('engine.GameplayUnitShouldDimFlag', 'ui.setDirty'):  # bounded: counted per outcome, first/last seq
            key = (r['name'], payload.get('e'), r.get('disposition'), str(callbacks))
            row = counted.setdefault(key, dict(name=r['name'], bit=payload.get('e'), disposition=r.get('disposition'),
                                               lua_event=r.get('lua_event'), callbacks=callbacks, count=0, first_seq=r.get('seq')))
            row['count'] += 1
            row['last_seq'] = r.get('seq')
            continue
        result.append(dict(seq=r.get('seq'), name=r['name'], payload=payload if len(str(payload)) < 200 else 'bounded',
            disposition=r.get('disposition'), lua_event=r.get('lua_event'), callbacks=callbacks))
    return dict(rows=result[:400], rows_total=len(result), counted=list(counted.values())[:200])


def main():
    target = REPO / 'stand/evidence/c5n-m3.json'
    old = read(target) if target.exists() else {}
    evidence = dict(task='C5n', role='IMPLEMENTER 14a', branch='codex/C5n',
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), bundles={}, builds={}, dev={}, c7d={}, frames={}, repeat={})
    for path in sorted(OUT.glob('c5h-preparation-cl1[7-9].json')):
        prep = read(path)
        evidence['bundles'][path.stem[-4:]] = dict(preparation=identity(path), sums=prep['sums'],
            files={Path(r['copy']['path']).name: r['copy']['sha256'] for r in prep['copies']
                   if '\\core\\' in r['copy']['path'] and r['copy']['path'].endswith(('.dll', '.exe'))})
    for receipt_path in sorted(OUT.glob('c5n-build-[0-9][0-9].json')):
        step = receipt_path.stem[4:]
        receipt = read(receipt_path)
        for kind in ('accept', 'fresh'):
            path = OUT / ('c5n-m4-run-' + step + '-' + kind + '.json')
            if path.exists():
                r = read(path)
                evidence['c7d'].setdefault(step, {})[kind] = dict(exit=r['exit'], seconds=round(r['seconds']),
                    ui_result=r['ui_result'], owner_listing_equal=r['owner_listing']['equal'], receipt=identity(path))
        for path in sorted(OUT.glob('c5n-m4-' + step + '-*-equality.json')):
            evidence['c7d'].setdefault(step, {})[path.stem.split(step + '-')[1]] = dict(equal=read(path)['equal'], receipt=identity(path))
        frames = OUT / ('c5n-frames-m2-' + step + '-m3.json')
        if frames.exists():
            evidence['frames'][step] = [dict(phase=r['phase'], source_sha256=r['source']['sha256'],
                preview=Path(r['preview']['path']).name, preview_sha256=r['preview']['sha256'])
                for r in read(frames) if not r['phase'].startswith('progress')]
        checks = RUNS / ('checks-' + step) / 'client/out'
        if not checks.exists() or 'm3' not in receipt:
            evidence['builds'][step] = dict(old.get('builds', {}).get(step, {}), status=receipt['status'], error=receipt.get('error'),
                                            receipt=identity(receipt_path), run_storage='pruned after recording' if not checks.exists() else None)
            continue
        run = read(checks / ('m2-' + step + '-m3') / 'm3-ui-run.json')
        evidence['builds'][step] = dict(executable=receipt['executable'], status=receipt['status'], m1=receipt['m1'], sv=receipt['sv'],
            m2={k: receipt['m2'][k] for k in ('count', 'gained', 'lost', 'addins_executed', 'addins_completed')},
            schema={c['name']: c['exit'] for c in receipt['commands'] if c['name'].startswith('schema')},
            receipt=identity(receipt_path), stage=c5n_stage(run, checks / ('m2-' + step + '-m3')))
    for path in sorted(OUT.glob('c5j-dev-dev*.json')):
        r = read(path)
        report = Path(r['report']['path']) if r.get('report') else None
        if report and report.exists():
            evidence['dev'][r['name']] = dict(executable=r['executable']['sha256'], exit=r['exit'], seconds=round(r['seconds']),
                receipt=identity(path), stage=c5n_stage(read(report), report.parent))
        else:
            evidence['dev'][r['name']] = dict(old.get('dev', {}).get(r['name'], {}), receipt=identity(path),
                status=r.get('status'), reason=r.get('reason'), run_storage='pruned after recording')
    for path in sorted(OUT.glob('c5n-repeat-*.json')):
        r = read(path)
        step = read(Path(r['parent_gates']['path']))['step']
        left = RUNS / ('checks-' + step) / 'client/out' / ('m2-' + step + '-m3') / 'm3-ui-run.json'
        right = Path(r['m3']['report']['path']) if 'm3' in r else None
        if not left.exists() or not right or not right.exists():
            evidence['repeat'][path.stem] = dict(old.get('repeat', {}).get(path.stem, {}), receipt=identity(path), run_storage='pruned after recording')
            continue
        row = dict(receipt=identity(path), checked=step, refuse_prefix=refuse_prefix(left, right), boundaries=compare(read(left), read(right)), later=later(read(left), read(right)))
        evidence['repeat'][path.stem] = row
    evidence['traces'] = read(OUT / 'c5n-traces.json')
    # Decision 130 ledger class: per build the M2 UNRESOLVED-Z manifests/rows, per dev run the M3 rows.
    evidence['unresolved_z'] = dict(old.get('unresolved_z', {}))  # rows of pruned runs are kept as recorded
    for step, row in evidence['builds'].items():
        ledger = Path(read(OUT / ('c5n-' + step + '.json'))['m2']['ledger']['path'])
        if ledger.exists():
            evidence['unresolved_z']['m2-' + step] = read(ledger)['contexts']['unresolved_z']
    for name, row in evidence['dev'].items():
        effects = Path(row.get('receipt', {}).get('path', '')).parent / 'core/runs' / name / 'client/out/m2-effects.json'
        if 'stage' in row and effects.exists():
            evidence['unresolved_z']['m3-' + name] = sorted(read(effects).get('unresolved_z', {}).values(), key=lambda r: r['first_sequence'])
    evidence['gates'] = dict(memory=gates('memory-gates.jsonl'), disk=gates('disk-gates.jsonl'))
    waits = OUT / 'native-process-waits.jsonl'
    evidence['gates']['native_process_waits'] = len(waits.read_text().splitlines()) if waits.exists() else 0
    evidence['storage_bytes'] = usage()
    evidence['storage_root'] = str(STORAGE)
    data = json.dumps(evidence, indent=1) + '\n'
    assert len(data.encode()) < 1 << 20, 'evidence must stay below 1 MiB'
    target.write_text(data, encoding='utf-8')
    print('wrote', target, len(data))


if __name__ == '__main__':
    main()
