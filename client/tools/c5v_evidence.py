"""C5v: compact evidence (stand/evidence/c5v-m4.json, <= 1 MiB) from the kept run reports and receipts on E:."""
import hashlib
import json
from pathlib import Path

STORAGE = Path('E:/civ5-c5v-20261020')
REPO = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def step(s):
    keep = ('step', 'kind', 'blocking', 'head', 'head_type', 'notification', 'end_turn_text', 'chosen', 'answer', 'dispatch', 'popups')
    row = {k: s[k] for k in keep if k in s}
    if isinstance(s.get('candidates'), list):
        row['candidates'] = len(s['candidates'])
    return row


def run(name):
    folder = STORAGE / 'kept' / name
    report = folder / 'm3-ui-run.json'
    if not report.exists():
        return None
    d = json.loads(report.read_text(encoding='utf-8'))
    m4 = d.get('m4') or {}
    out = dict(report=dict(bytes=report.stat().st_size, sha256=sha(report)), status=d.get('status'), reason=d.get('reason'),
               m4={k: v for k, v in m4.items() if k != 'turns'},
               turns=[dict(turn=t['turn'], steps=[step(s) for s in t['steps']]) for t in m4.get('turns', [])])
    census = d.get('c5u_tech_census') or {}
    for stage, c in census.items():
        s = c.get('census') or {}
        techs = s.get('techs') or []
        out.setdefault('tech_census', {})[stage] = dict(
            buttons=c.get('buttons'), clickable=len(c.get('clickable', [])), error=c.get('error'),
            tree={k: v for k, v in s.items() if k not in ('techs', 'locals')},
            has=sum(1 for t in techs if t.get('has') is True), can=sum(1 for t in techs if t.get('can') is True),
            ever_only=sum(1 for t in techs if t.get('ever') is True and not t.get('has') and not t.get('can')),
            tree_equals_active=all(t.get('has') == t.get('has_active') and t.get('can') == t.get('can_active')
                                   and t.get('ever') == t.get('ever_active') for t in techs),
            clickable_draw_sample=dict(list((c.get('clickable_draw') or {}).items())[:3]))
    research = [a for a in d.get('attempts', []) if str(a.get('step', '')).endswith('-research')]
    out['research_clicks'] = [dict(step=a['step'], voids=a.get('voids'), commands=[c.get('request') or c.get('input', {}).get('expected_command')
                              for c in a.get('commands', [])], outcomes=[c.get('outcome') for c in a.get('commands', [])]) for a in research]
    last = (d.get('attempts') or [{}])[-1]
    out['last_attempt'] = dict(step=last.get('step'), control=last.get('control'), context=last.get('context'),
                               failed=[dict(context=c.get('context'), source=c.get('handler_source'), line=c.get('handler_line'),
                                            diagnostic=str(c.get('diagnostic'))[:300])
                                       for c in last.get('callbacks', []) if not c.get('completed')][:4])
    click = folder / 'c5t-map-click.json'
    if click.exists():
        c = json.loads(click.read_text(encoding='utf-8'))
        out['map_click'] = {k: c.get(k) for k in ('status', 'reason', 'turn', 'unit', 'from', 'to', 'after', 'considered')}
        out['map_click']['frames'] = {k: v.get('sha256') for k, v in (c.get('frames') or {}).items()}
    stage3 = folder / 'c5v-stage3.json'
    if stage3.exists():
        s = json.loads(stage3.read_text(encoding='utf-8'))
        cam = s.get('camera') or {}
        out['stage3'] = dict(status=s.get('status'), reason=s.get('reason'), turn=s.get('turn'),
                             camera=dict({k: v for k, v in cam.items() if k != 'steps'}, steps=[
                                 {k: st.get(k) for k in ('step', 'camera_events', 'pan_before', 'pan_after', 'pan_delta', 'moved_after_stop', 'motion_after_stop')}
                                 | dict(banner_shifts=st.get('banner_shift', [])[:8]) for st in cam.get('steps', [])]),
                             hotkeys={k: v for k, v in (s.get('hotkeys') or {}).items()},
                             frames={k: v.get('sha256') for k, v in (s.get('frames') or {}).items()})
    save = folder / 'm4-ui.json'
    if save.exists():
        s = json.loads(save.read_text(encoding='utf-8'))
        out['save'] = {k: s.get(k) for k in ('status', 'error', 'save')}
    worlds = [f.get('world') for f in (d.get('frames') or {}).values() if isinstance(f, dict) and f.get('world')]
    out['world'] = dict(frames=len(worlds), stale_in_decision=sum(1 for w in worlds if w.get('stale_in_decision')),
                        decision_reads=sum(1 for w in worlds if w.get('decision_reads')),
                        snapshot_errors=sorted({w['snapshot_error'][:200] for w in worlds if w.get('snapshot_error')}))
    previews = STORAGE / 'astra'
    out['previews'] = {p.name: sha(p) for p in sorted(previews.rglob('*.png')) if p.name.startswith(name + '-')}
    return out


def main():
    receipts = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted((STORAGE / 'out').glob('c5j-dev-*.json'))}
    gates = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted((STORAGE / 'out').glob("c5v-*.json"))
             if not p.stem.startswith('c5v-m4-run') and p.stat().st_size < 400_000}
    evidence = dict(task="C5v", role='IMPLEMENTER 14a (Claude Code, Opus 5.5)', branch="codex/C5v",
                    receipts=receipts, gates=gates,
                    reloads={p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted((STORAGE / 'out').glob('c5v-m4-run-*.json'))},
                    runs={n.name: run(n.name) for n in sorted((STORAGE / 'kept').iterdir()) if n.is_dir()},
                    run_hashes=dict(path=str(STORAGE / 'run-hashes.txt'), sha256=sha(STORAGE / 'run-hashes.txt')))
    target = REPO / 'stand/evidence/c5v-m4.json'
    text = json.dumps(evidence, indent=1, ensure_ascii=False)
    assert len(text.encode('utf-8')) <= 1 << 20, len(text)
    target.write_text(text, encoding='utf-8')
    print(target, len(text))


if __name__ == '__main__':
    main()
