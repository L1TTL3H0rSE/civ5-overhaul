"""Collect C5m receipts into stand/evidence/c5m-m3.json (bounded; hashes, no game files)."""
import datetime
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5g_check import STORAGE, usage
from c5h_evidence import gates, read
from c5i_evidence import refuse_prefix
from c5j_evidence import RUNS
from c5k_evidence import c5k_stage, compare


def main():
    target = REPO / 'stand/evidence/c5m-m3.json'
    old = read(target) if target.exists() else {}
    evidence = dict(task='C5m', role='IMPLEMENTER 14a', branch='codex/C5m',
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), bundles={}, builds={}, dev={}, c7d={}, frames={}, repeat={})
    for path in sorted(OUT.glob('c5h-preparation-cl1[5-9].json')):
        prep = read(path)
        evidence['bundles'][path.stem[-4:]] = dict(preparation=identity(path), sums=prep['sums'],
            files={Path(r['copy']['path']).name: r['copy']['sha256'] for r in prep['copies']
                   if '\\core\\' in r['copy']['path'] and r['copy']['path'].endswith(('.dll', '.exe'))})
    for receipt_path in sorted(OUT.glob('c5m-build-[0-9][0-9].json')):
        step = receipt_path.stem[4:]
        receipt = read(receipt_path)
        for kind in ('accept', 'fresh'):
            path = OUT / ('c5m-m4-run-' + step + '-' + kind + '.json')
            if path.exists():
                r = read(path)
                evidence['c7d'].setdefault(step, {})[kind] = dict(exit=r['exit'], seconds=round(r['seconds']),
                    ui_result=r['ui_result'], owner_listing_equal=r['owner_listing']['equal'], receipt=identity(path))
        for path in sorted(OUT.glob('c5m-m4-' + step + '-*-equality.json')):
            evidence['c7d'].setdefault(step, {})[path.stem.split(step + '-')[1]] = dict(equal=read(path)['equal'], receipt=identity(path))
        frames = OUT / ('c5m-frames-m2-' + step + '-m3.json')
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
            receipt=identity(receipt_path), stage=c5k_stage(run, checks / ('m2-' + step + '-m3')))
    for path in sorted(OUT.glob('c5m-dev-*.json')) + sorted(OUT.glob('c5j-dev-dev*.json')):
        r = read(path)
        report = Path(r['report']['path']) if r.get('report') else None
        if report and report.exists():
            evidence['dev'][r['name']] = dict(executable=r['executable']['sha256'], exit=r['exit'], seconds=round(r['seconds']),
                receipt=identity(path), stage=c5k_stage(read(report), report.parent))
        else:
            evidence['dev'][r['name']] = dict(old.get('dev', {}).get(r['name'], {}), receipt=identity(path),
                status=r.get('status'), reason=r.get('reason'), run_storage='pruned after recording')
    for path in sorted(OUT.glob('c5m-repeat-*.json')):
        r = read(path)
        step = read(Path(r['parent_gates']['path']))['step']
        left = RUNS / ('checks-' + step) / 'client/out' / ('m2-' + step + '-m3') / 'm3-ui-run.json'
        right = Path(r['m3']['report']['path']) if 'm3' in r else None
        if not left.exists() or not right or not right.exists():
            evidence['repeat'][path.stem] = dict(old.get('repeat', {}).get(path.stem, {}), receipt=identity(path), run_storage='pruned after recording')
            continue
        row = dict(receipt=identity(path), checked=step, refuse_prefix=refuse_prefix(left, right), boundaries=compare(read(left), read(right)))
        evidence['repeat'][path.stem] = row
    evidence['traces'] = read(OUT / 'c5m-traces.json')
    # Decision 130 ledger class: per build the M2 UNRESOLVED-Z manifests/rows, per dev run the M3 rows.
    evidence['unresolved_z'] = dict(old.get('unresolved_z', {}))  # rows of pruned runs are kept as recorded
    for step, row in evidence['builds'].items():
        ledger = Path(read(OUT / ('c5m-' + step + '.json'))['m2']['ledger']['path'])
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
