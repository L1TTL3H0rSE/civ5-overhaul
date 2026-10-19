"""Collect C5o receipts into stand/evidence/c5o-m3.json (bounded; hashes and summaries, no game files)."""
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity

LIMIT = 1024 * 1024


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def optional(path):
    return read(path) if Path(path).exists() else None


def m4_summary(m4):
    if not m4:
        return None
    turns = []
    for t in m4.get('turns', []):
        steps = [{k: s.get(k) for k in ('step', 'kind', 'blocking', 'end_turn_text', 'head', 'head_type', 'notification', 'chosen', 'diplomacy',
                                   'dispatch', 'answer', 'offered')}
                 for s in t.get('steps', [])]
        turns.append(dict(turn=t.get('turn'), end_turn=t.get('end_turn'), steps=steps, failed_callbacks=t.get('failed_callbacks')))
    return dict(status=m4.get('status'), stop=m4.get('stop'), turns_completed=m4.get('turns_completed'), policy=m4.get('policy'), turns=turns)


def main():
    evidence = dict(task='C5o', role='IMPLEMENTER 14a (Claude Code, Opus 5.5)', branch='codex/C5o', bundles={}, dev={}, audits={},
                    gates={}, repeat={}, c7d={}, frames={}, h08=None, m4={})
    for tag in ('cl18', 'cl19'):
        sums = Path('E:/civ5-bundles') / tag / 'SHA256SUMS'
        prep = OUT / ('c5h-preparation-' + tag + '.json')
        if sums.exists():
            evidence['bundles'][tag] = dict(sums=identity(sums), preparation=identity(prep) if prep.exists() else 'NOT RUN')
    for path in sorted(OUT.glob('c5j-dev-*.json')):
        r = read(path)
        evidence['dev'][r['name']] = {k: r.get(k) for k in ('executable', 'exit', 'status', 'reason', 'decisions', 'actions', 'report')}
    for path in sorted(OUT.glob('*-audit.json')):
        a = read(path)
        evidence['audits'][path.stem] = {k: a.get(k) for k in ('status', 'reason', 'actions', 'path_failures', 'by_site',
                                                                'resume_row_listener_failures', 'ai_update_failures')}
        if a.get('m4'):
            evidence['m4'][path.stem] = m4_summary(a['m4'])
    trace = OUT / 'c5o-dev02-exit-trace.json'
    if trace.exists():
        evidence['exit_in_response_trace'] = dict(receipt=identity(trace), rows=read(trace))
    for path in sorted(OUT.glob('c5o-build-*.json')):
        if path.stem.endswith('before-resume'):
            continue
        g = read(path)
        evidence['gates'][path.stem] = {k: g.get(k) for k in ('status', 'executable', 'm1', 'sv', 'm2', 'm3', 'error')}
        evidence['gates'][path.stem]['m2'] = {k: (g.get('m2') or {}).get(k) for k in ('count', 'gained', 'lost', 'addins_executed', 'addins_completed')}
    for path in sorted(OUT.glob('c5o-repeat-*.json')):
        evidence['repeat'][path.stem] = read(path)
    for path in sorted(OUT.glob('c5o-repeat-*-equality.json')):
        evidence['repeat'][path.stem] = read(path)
    for path in sorted(OUT.glob('c5o-m4-run-*.json')):
        r = read(path)
        evidence['c7d'][path.stem] = dict(exit=r.get('exit'), executable=r.get('executable'), ui_result=r.get('ui_result'),
                                          owner_listing_equal=(r.get('owner_listing') or {}).get('equal'), receipt=identity(path))
    for path in sorted(OUT.glob('c5o-m4-build-*-equality.json')):
        r = read(path)
        evidence['c7d'][path.stem] = dict(equal=r.get('equal'), different_keys={n: v.get('different_keys') for n, v in r.get('fields', {}).items()})
    for path in sorted(OUT.glob('c5o-frames-*.json')):
        evidence['frames'][path.stem] = [dict(phase=r['phase'], source=r['source']['sha256'], preview=r['preview']['sha256'])
                                         for r in read(path) if not r['phase'].startswith('progress')]
    versus = OUT / 'c5o-vs-c5n-frames.txt'  # preview diff bboxes vs C5n build-02, without/with the clock area
    if versus.exists():
        evidence['frames_vs_c5n'] = dict(receipt=identity(versus), rows=versus.read_text().splitlines(),
                                         rule='every difference lies in the top-right cluster band (clock and its C4-TEXT-12 width shift)')
    # Run 2: build-06 ran on cl18 (core 005f3b0d), build-07..13 on cl19 (core 802c7421); the client switches tables on the export.
    evidence['gate_bundles'] = {'c5o-build-06': 'cl18', 'c5o-build-13': 'cl19'}
    for path in sorted(OUT.glob('c5o-m2-build-*-vs-*.txt')):
        evidence['frames_' + path.stem] = dict(receipt=identity(path), rows=path.read_text().splitlines(),
            rule='cl19 vs cl18 previews: the CL19 deliveries refresh the city list (Library), unit badges and the civ ribbon')
    suites = OUT / 'c5o-suites.json'
    if suites.exists():
        rows = read(suites)
        evidence['suites'] = dict(receipt=identity(suites), passed=sum(r['exit'] == 0 for r in rows), total=len(rows),
                                  failed=[r for r in rows if r['exit']])
    h08 = OUT / 'c5o-h08-s1-01.json'
    if h08.exists():
        evidence['h08'] = dict(result=read(h08), receipt=identity(h08), profile=optional(OUT / 'c5o-scale1-profile.json'))
    target = REPO / 'stand/evidence/c5o-m3.json'
    text = json.dumps(evidence, indent=1) + '\n'
    assert len(text.encode()) <= LIMIT, len(text.encode())
    target.write_text(text, encoding='utf-8')
    print('wrote', target, len(text.encode()), 'bytes')


if __name__ == '__main__':
    main()
