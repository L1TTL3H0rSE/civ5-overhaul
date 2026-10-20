"""Collect C5t receipts into stand/evidence/c5t-m4.json (bounded; hashes and summaries, no game files)."""
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5o_evidence import m4_summary, read

LIMIT = 1024 * 1024


def main():
    evidence = dict(task='C5t', role='IMPLEMENTER 14a (Claude Code, Opus 5.5)', branch='codex/C5t', bundles={}, dev={}, audits={},
                    m4={}, save={}, reload={}, equality={}, gates={}, repeat={}, c7d={}, frames={})
    for tag in ('cl23', 'cl24'):
        sums = Path('E:/civ5-bundles') / tag / 'SHA256SUMS'
        prep = OUT / ('c5h-preparation-' + tag + '.json')
        evidence['bundles'][tag] = dict(sums=identity(sums), preparation=identity(prep) if prep.exists() else 'NOT RUN') if sums.exists() else 'NOT LANDED'
    for path in sorted(OUT.glob('c5j-dev-*.json')):
        r = read(path)
        evidence['dev'][r['name']] = {k: r.get(k) for k in ('executable', 'exit', 'status', 'reason', 'decisions', 'actions', 'report')}
        report = Path(r['root']) / 'client/out/m3-ui-run.json'
        if report.exists():
            run = read(report)
            evidence['m4'][r['name']] = m4_summary(run.get('m4'))
            evidence['m4'][r['name']]['replies'] = [{k: v.get(k) for k in ('opened', 'dispatch', 'dialog', 'closed', 'leaving')} | dict(phase=(v.get('legal') or {}).get('phase'), commands=len((v.get('legal') or {}).get('commands') or []))
                for v in [s.get('reply') for t in (run.get('m4') or {}).get('turns', []) for s in t.get('steps', []) if s.get('reply')] + run.get('cl22_replies', [])]
        ui = Path(r['root']) / 'client/out/m4-ui.json'
        if ui.exists():
            u = read(ui)
            evidence['save'][r['name']] = dict(status=u.get('status'), error=u.get('error'), save=u.get('save'), receipt=identity(ui),
                                               checkpoints=u.get('checkpoints'), frames={k: v['sha256'] for k, v in (u.get('frames') or {}).items()})
    for path in sorted(OUT.glob('c5t-dev*-m4-ui.json')):  # copies kept after a run dir was pruned
        u = read(path)
        evidence['save'].setdefault(path.stem[4:9], dict(status=u.get('status'), error=u.get('error'), save=u.get('save'), receipt=identity(path),
                                                         checkpoints=u.get('checkpoints'), frames={k: v['sha256'] for k, v in (u.get('frames') or {}).items()}))
    for path in sorted(OUT.glob('c5t-*-audit.json')):
        a = read(path)
        evidence['audits'][path.stem] = {k: a.get(k) for k in ('status', 'reason', 'actions', 'path_failures', 'by_site')}
    for path in sorted(OUT.glob('c5t-m4-run-*.json')):
        r = read(path)
        evidence['reload'][path.stem] = dict(scenario=r.get('scenario'), exit=r.get('exit'), executable=r.get('executable'), ui_result=r.get('ui_result'),
                                             owner_listing_equal=(r.get('owner_listing') or {}).get('equal'), receipt=identity(path))
    for path in sorted(OUT.glob('c5t-*-vs-*-equality.json')):
        r = read(path)
        evidence['equality'][path.stem] = dict(equal=r.get('equal'), receipt=identity(path),
                                               fields={n: dict(equal=v['equal'], different_keys=v.get('different_keys')) for n, v in r['fields'].items()},
                                               journals_unequal=[n for n, v in r['hash_bound_present_journals'].items() if not v['equal']])
    for path in sorted(OUT.glob('c5t-build-*.json')):
        if path.stem.endswith(('before-resume', '-audit')):
            continue
        g = read(path)
        evidence['gates'][path.stem] = {k: g.get(k) for k in ('status', 'executable', 'm1', 'sv', 'm3', 'error', 'frames')}
        evidence['gates'][path.stem]['m2'] = {k: (g.get('m2') or {}).get(k) for k in ('count', 'gained', 'lost', 'addins_executed', 'addins_completed')}
    for path in sorted(OUT.glob('c5t-repeat-*-equality.json')):
        evidence['repeat'][path.stem] = read(path)
    for path in sorted(OUT.glob('c5t-c7d-*.json')):
        r = read(path)
        evidence['c7d'][path.stem] = dict(scenario=r.get('scenario'), exit=r.get('exit'), ui_result=r.get('ui_result'),
                                          owner_listing_equal=(r.get('owner_listing') or {}).get('equal'), receipt=identity(path))
    for path in sorted(OUT.glob('c5t-frames-*.json')):
        evidence['frames'][path.stem] = [dict(phase=r['phase'], source=r['source']['sha256'], preview=r['preview']['sha256'],
                                              preview_path=Path(r['preview']['path']).name) for r in read(path)]
    suites = OUT / 'c5t-suites.json'
    if suites.exists():
        rows = read(suites)
        evidence['suites'] = dict(receipt=identity(suites), passed=sum(r['exit'] == 0 for r in rows), total=len(rows),
                                  failed=[r for r in rows if r['exit']])
    evidence['run_bundles'] = {p.stem[8:]: read(p).get('bundle', 'cl23') for p in OUT.glob('c5j-dev-*.json')}
    for path in sorted(OUT.glob('c5t-banners-*.json')):
        b = read(path)
        evidence.setdefault('banners', {})[path.stem[12:]] = {k: b.get(k) for k in (
            'banners', 'team_or_other_created', 'anchors', 'diagnostics', 'line_1597', 'line_1833', 'after_1597_update_range_icons',
            'heights', 'height_binding', 'camera', 'camera_failure')} | dict(drawn_rows=sum(r['count'] for r in b.get('drawn', [])), receipt=identity(path))
    for path in sorted(OUT.glob('c5t-world-*.json')):
        evidence.setdefault('world', {})[path.stem[10:]] = dict(read(path), receipt=identity(path))
    target = REPO / 'stand/evidence/c5t-m4.json'
    if target.exists():  # keep summaries of runs whose directories were pruned after hashing
        previous = read(target)
        for key in ('m4', 'save', 'world'):
            for name, value in previous.get(key, {}).items():
                evidence[key].setdefault(name, value)
    text = json.dumps(evidence, indent=1) + '\n'
    assert len(text.encode()) <= LIMIT, len(text.encode())
    target.write_text(text, encoding='utf-8')
    print('wrote', target, len(text.encode()), 'bytes')


if __name__ == '__main__':
    main()
