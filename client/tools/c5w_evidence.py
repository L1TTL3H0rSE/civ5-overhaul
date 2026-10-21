"""C5w: memory evidence (stand/evidence/c5w-memory.json, <= 1 MiB) from the kept c5w-memory.jsonl journals and receipts on E:.

python client/tools/c5w_evidence.py RUN [RUN ...]   (runs kept under E:/civ5-c5w-20261020/kept/RUN)
"""
import hashlib
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
C5X = REPO.name == 'civ5-c5x'  # C5x reuses the tool: its storage and evidence file
STORAGE = Path('E:/civ5-c5x-20261021' if C5X else 'E:/civ5-c5w-20261020')
TAG = 'c5x' if C5X else 'c5w'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mark(r):
    heap = max(r.get('memory_map', {}).get('heaps', [{}]), key=lambda h: h.get('committed_mb', 0))
    led = r.get('ledgers_mb', {})
    return dict(stage=r['stage'], t=round(r['t']), private_mb=r['private_mb'], ws_mb=r['ws_mb'], heap_allocated_mb=heap.get('allocated_mb'),
                heap_committed_mb=heap.get('committed_mb'), gpu_local_mb=r.get('gpu_local_mb'), gpu_shared_mb=r.get('gpu_shared_mb'),
                lua_mb=round(r.get('lua_kb', 0) / 1024, 1), calls_mb=led.get('calls'), effects_mb=led.get('effects'), effects_top=led.get('effects_top'),
                report_mb=r.get('report_mb'), report_top=r.get('report_top'), ui_tree_mb=r.get('nodes', {}).get('tree_mb'),
                ui_retired_mb=r.get('nodes', {}).get('retired_mb'), gpu_texture_cache_mb=r.get('texture_mb_est'), texture_views=r.get('texture_views'),
                frames_written=r.get('frames_written'), frame_png_mb=r.get('frame_png_mb'), world_mb=r.get('world_mb'),
                alloc_by_module_mb=r.get('alloc_by_module_mb') or None)


def run(name):
    folder = STORAGE / 'kept' / name
    journal = folder / 'c5w-memory.jsonl'
    rows = [json.loads(line) for line in journal.read_text(encoding='utf-8').splitlines()]
    samples = [r for r in rows if r['kind'] == 'sample']
    receipt = STORAGE / 'out' / ('c5j-dev-' + name + '.json')
    out = dict(journal=dict(bytes=journal.stat().st_size, sha256=sha(journal)), peak_private_mb=max(r['private_mb'] for r in rows),
               gate=next((r['gate'] for r in rows if 'gate' in r), None), seconds=round(rows[-1]['t']),
               samples_10s=[[round(r['t']), r['private_mb'], r.get('gpu_local_mb'), r.get('gpu_shared_mb')] for r in samples],
               marks=[mark(r) for r in rows if r['kind'] == 'mark'])
    if receipt.exists():
        d = json.loads(receipt.read_text(encoding='utf-8'))
        out['receipt'] = {k: d.get(k) for k in ('exit', 'status', 'reason', 'decisions', 'actions', 'seconds', 'memory', 'executable')}
    turns = [m for m in out['marks'] if m['stage'].startswith('turn ')]
    out['per_turn'] = [dict(turn=m['stage'][5:], private_mb=m['private_mb'], heap_allocated_mb=m['heap_allocated_mb'], gpu_local_mb=m['gpu_local_mb'],
                            lua_mb=m['lua_mb']) for m in turns]
    return out


def main():
    evidence = dict(schema=TAG.upper() + '-memory-1', storage=str(STORAGE), runs={n: run(n) for n in sys.argv[1:]})
    extra = STORAGE / (TAG + '-extra.json')  # repeat comparison and notes written by the session
    if extra.exists():
        evidence.update(json.loads(extra.read_text(encoding='utf-8')))
    target = REPO / 'stand/evidence' / (TAG + '-memory.json')
    text = json.dumps(evidence, indent=1, sort_keys=True) + '\n'
    assert len(text.encode()) <= 1 << 20, len(text)
    target.write_text(text, encoding='utf-8')
    print(target, len(text))


if __name__ == '__main__':
    main()
