"""Collect C5q receipts into stand/evidence/c5q-m4.json (bounded; hashes and summaries, no game files)."""
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5o_evidence import m4_summary, read

LIMIT = 1024 * 1024


def main():
    evidence = dict(task='C5q', role='IMPLEMENTER 14a (Claude Code, Opus 5.5)', branch='codex/C5Q', bundles={}, dev={}, audits={},
                    m4={}, save={}, reload={}, equality={}, gates={}, repeat={}, c7d={}, frames={})
    for tag in ('cl19', 'cl20'):
        sums = Path('E:/civ5-bundles') / tag / 'SHA256SUMS'
        prep = OUT / ('c5h-preparation-' + tag + '.json')
        evidence['bundles'][tag] = dict(sums=identity(sums), preparation=identity(prep) if prep.exists() else 'NOT RUN') if sums.exists() else 'NOT LANDED'
    for path in sorted(OUT.glob('c5j-dev-*.json')):
        r = read(path)
        evidence['dev'][r['name']] = {k: r.get(k) for k in ('executable', 'exit', 'status', 'reason', 'decisions', 'actions', 'report')}
        report = Path(r['root']) / 'client/out/m3-ui-run.json'
        if report.exists():
            evidence['m4'][r['name']] = m4_summary(read(report).get('m4'))
        ui = Path(r['root']) / 'client/out/m4-ui.json'
        if ui.exists():
            u = read(ui)
            evidence['save'][r['name']] = dict(status=u.get('status'), error=u.get('error'), save=u.get('save'), receipt=identity(ui),
                                               checkpoints=u.get('checkpoints'), frames={k: v['sha256'] for k, v in (u.get('frames') or {}).items()})
    for path in sorted(OUT.glob('c5q-dev*-m4-ui.json')):  # copies kept after a run dir was pruned
        u = read(path)
        evidence['save'].setdefault(path.stem[4:9], dict(status=u.get('status'), error=u.get('error'), save=u.get('save'), receipt=identity(path),
                                                         checkpoints=u.get('checkpoints'), frames={k: v['sha256'] for k, v in (u.get('frames') or {}).items()}))
    for path in sorted(OUT.glob('c5q-*-audit.json')):
        a = read(path)
        evidence['audits'][path.stem] = {k: a.get(k) for k in ('status', 'reason', 'actions', 'path_failures', 'by_site')}
    for path in sorted(OUT.glob('c5q-m4-run-*.json')):
        r = read(path)
        evidence['reload'][path.stem] = dict(scenario=r.get('scenario'), exit=r.get('exit'), executable=r.get('executable'), ui_result=r.get('ui_result'),
                                             owner_listing_equal=(r.get('owner_listing') or {}).get('equal'), receipt=identity(path))
    for path in sorted(OUT.glob('c5q-*-vs-*-equality.json')):
        r = read(path)
        evidence['equality'][path.stem] = dict(equal=r.get('equal'), receipt=identity(path),
                                               fields={n: dict(equal=v['equal'], different_keys=v.get('different_keys')) for n, v in r['fields'].items()},
                                               journals_unequal=[n for n, v in r['hash_bound_present_journals'].items() if not v['equal']])
    for path in sorted(OUT.glob('c5q-build-*.json')):
        if path.stem.endswith(('before-resume', '-audit')):
            continue
        g = read(path)
        evidence['gates'][path.stem] = {k: g.get(k) for k in ('status', 'executable', 'm1', 'sv', 'm3', 'error', 'frames')}
        evidence['gates'][path.stem]['m2'] = {k: (g.get('m2') or {}).get(k) for k in ('count', 'gained', 'lost', 'addins_executed', 'addins_completed')}
    for path in sorted(OUT.glob('c5q-repeat-*-equality.json')):
        evidence['repeat'][path.stem] = read(path)
    for path in sorted(OUT.glob('c5q-c7d-*.json')):
        r = read(path)
        evidence['c7d'][path.stem] = dict(scenario=r.get('scenario'), exit=r.get('exit'), ui_result=r.get('ui_result'),
                                          owner_listing_equal=(r.get('owner_listing') or {}).get('equal'), receipt=identity(path))
    for path in sorted(OUT.glob('c5q-frames-*.json')):
        evidence['frames'][path.stem] = [dict(phase=r['phase'], source=r['source']['sha256'], preview=r['preview']['sha256'],
                                              preview_path=Path(r['preview']['path']).name) for r in read(path)]
    suites = OUT / 'c5q-suites.json'
    if suites.exists():
        rows = read(suites)
        evidence['suites'] = dict(receipt=identity(suites), passed=sum(r['exit'] == 0 for r in rows), total=len(rows),
                                  failed=[r for r in rows if r['exit']])
    evidence['run_bundles'] = {'dev01': 'cl19', 'dev02': 'cl19', 'dev03': 'cl19', 'dev04': 'cl19', 'dev05': 'cl19', 'c5q-build-01': 'cl19',
                               'reload01': 'cl19', 'accept01': 'cl19', 'fresh01': 'cl19',
                               'c5q-build-02': 'cl20 (unchanged client, exe a4622e08)', 'dev06': 'cl20 (CL20 row 29 busy install, exe 15899689)'}
    target = REPO / 'stand/evidence/c5q-m4.json'
    if target.exists():  # keep summaries of runs whose directories were pruned after hashing
        previous = read(target)
        for key in ('m4', 'save'):
            for name, value in previous.get(key, {}).items():
                evidence[key].setdefault(name, value)
    text = json.dumps(evidence, indent=1) + '\n'
    assert len(text.encode()) <= LIMIT, len(text.encode())
    target.write_text(text, encoding='utf-8')
    print('wrote', target, len(text.encode()), 'bytes')


if __name__ == '__main__':
    main()
