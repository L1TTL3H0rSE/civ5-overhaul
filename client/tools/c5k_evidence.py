"""Collect C5k receipts into stand/evidence/c5k-m3.json (bounded; hashes, no game files)."""
import datetime
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5g_check import STORAGE, usage
from c5h_evidence import gates, read
from c5i_evidence import refuse_prefix
from c5j_evidence import RUNS, stage


def c5k_stage(run, out):
    row = stage(run, out)
    dry = run.get('r129_control_dry_run') or {}
    row['dry_run'] = {k: (dict(matches=v.get('rendered_enabled_unoccluded_matches'), void1=v.get('void1'), void2=v.get('void2'),
                               rejected=[r for r in v.get('rejected', []) if not r['why'].startswith('void')])
                          if isinstance(v, dict) and 'rendered_enabled_unoccluded_matches' in v else v)
                      for k, v in dry.items() if k != 'gameplay_set_active_player_listeners'}
    row['gameplay_set_active_player_listeners'] = [dict(context=l['context'][-60:], source=l.get('source'), line=l.get('line'))
                                                   for l in dry.get('gameplay_set_active_player_listeners', [])]
    row['production_answer'] = run.get('production_answer')
    row['r129_continuation'] = run.get('r129_continuation')
    return row


def compare(a, b):
    """Observation/journal equality at R129 and H130 (state hashes reported, not normalized)."""
    result = {}
    for name in ('R129', 'H130'):
        x, y = a.get('checkpoints', {}).get(name), b.get('checkpoints', {}).get(name)
        if not x or not y:
            result[name] = 'NOT RUN'
            continue
        result[name] = dict(observation=x['observation_sha256'] == y['observation_sha256'], journals=x.get('journals') == y.get('journals'),
            legal=x['legal'] == y['legal'], state=x.get('state_sha256') == y.get('state_sha256'),
            frame=a['frames'].get(name, {}).get('sha256') == b['frames'].get(name, {}).get('sha256'),
            journal_differences=sorted(k for k in set(x.get('journals', {})) | set(y.get('journals', {}))
                                       if x.get('journals', {}).get(k) != y.get('journals', {}).get(k)))
    for name in ('R129', 'H130'):
        x, y = a.get('checkpoints', {}).get(name), b.get('checkpoints', {}).get(name)
        if isinstance(result[name], dict) and 'core_requests.jsonl' in result[name]['journal_differences']:
            rows = [[json.loads(line) for line in Path(c['state_path']).with_name('core_requests.jsonl').read_text().splitlines()] for c in (x, y)]
            for side in rows:
                for row in side:
                    row.get('reply', {}).pop('pid', None)
            result[name]['core_requests_equal_without_pid'] = rows[0] == rows[1]
        if isinstance(result[name], dict) and 'calls.jsonl' in result[name]['journal_differences']:
            rows = [Path(c['state_path']).with_name('calls.jsonl').read_text(encoding='utf-8').splitlines() for c in (x, y)]
            diff = [i for i, (p, q) in enumerate(zip(rows[0], rows[1])) if p != q]
            result[name]['calls'] = dict(lines=[len(r) for r in rows], differing_lines=len(diff),
                differing_keys=sorted({k for i in diff for k in json.loads(rows[0][i]) if json.loads(rows[0][i]).get(k) != json.loads(rows[1][i]).get(k)}),
                symbols=sorted({json.loads(rows[0][i]).get('symbol', '?') for i in diff}))
    result['commands'] = [c.get('request') for c in a.get('commands', [])] == [c.get('request') for c in b.get('commands', [])]
    result['refusals'] = [(r['kind'], r['status']) for r in a.get('live_refusals', [])] == [(r['kind'], r['status']) for r in b.get('live_refusals', [])]
    result['final'] = (a['status'], a.get('reason'), a['decisions_completed'], a['actions_completed']) == \
                      (b['status'], b.get('reason'), b['decisions_completed'], b['actions_completed'])
    return result


def main():
    target = REPO / 'stand/evidence/c5k-m3.json'
    old = read(target) if target.exists() else {}
    evidence = dict(task='C5k', role='IMPLEMENTER 14a', branch='codex/C5k',
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), bundles={}, builds={}, dev={}, c7d={}, frames={}, repeat={})
    for path in sorted(OUT.glob('c5h-preparation-cl1[5-9].json')):
        prep = read(path)
        evidence['bundles'][path.stem[-4:]] = dict(preparation=identity(path), sums=prep['sums'],
            files={Path(r['copy']['path']).name: r['copy']['sha256'] for r in prep['copies']
                   if '\\core\\' in r['copy']['path'] and r['copy']['path'].endswith(('.dll', '.exe'))})
    for receipt_path in sorted(OUT.glob('c5k-build-[0-9][0-9].json')):
        step = receipt_path.stem[4:]
        receipt = read(receipt_path)
        for kind in ('accept', 'fresh'):
            path = OUT / ('c5k-m4-run-' + step + '-' + kind + '.json')
            if path.exists():
                r = read(path)
                evidence['c7d'].setdefault(step, {})[kind] = dict(exit=r['exit'], seconds=round(r['seconds']),
                    ui_result=r['ui_result'], owner_listing_equal=r['owner_listing']['equal'], receipt=identity(path))
        for path in sorted(OUT.glob('c5k-m4-' + step + '-*-equality.json')):
            evidence['c7d'].setdefault(step, {})[path.stem.split(step + '-')[1]] = dict(equal=read(path)['equal'], receipt=identity(path))
        frames = OUT / ('c5k-frames-m2-' + step + '-m3.json')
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
    for path in sorted(OUT.glob('c5k-dev-*.json')) + sorted(OUT.glob('c5j-dev-dev*.json')):
        r = read(path)
        report = Path(r['report']['path']) if r.get('report') else None
        if report and report.exists():
            evidence['dev'][r['name']] = dict(executable=r['executable']['sha256'], exit=r['exit'], seconds=round(r['seconds']),
                receipt=identity(path), stage=c5k_stage(read(report), report.parent))
        else:
            evidence['dev'][r['name']] = dict(old.get('dev', {}).get(r['name'], {}), receipt=identity(path),
                status=r.get('status'), reason=r.get('reason'), run_storage='pruned after recording')
    for path in sorted(OUT.glob('c5k-repeat-*.json')):
        r = read(path)
        step = read(Path(r['parent_gates']['path']))['step']
        left = RUNS / ('checks-' + step) / 'client/out' / ('m2-' + step + '-m3') / 'm3-ui-run.json'
        right = Path(r['m3']['report']['path']) if 'm3' in r else None
        if not left.exists() or not right or not right.exists():
            evidence['repeat'][path.stem] = dict(old.get('repeat', {}).get(path.stem, {}), receipt=identity(path), run_storage='pruned after recording')
            continue
        row = dict(receipt=identity(path), checked=step, refuse_prefix=refuse_prefix(left, right), boundaries=compare(read(left), read(right)))
        evidence['repeat'][path.stem] = row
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
