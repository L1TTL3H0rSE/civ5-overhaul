"""C5s save point vs fresh-process load vs same-process reload (C5q/C5r recipe, c7d_compare rules).

python client/tools/c5s_reload_compare.py SAVE_RUN_OUT RELOAD_RUN_OUT NAME
The M3 checkpoint has no journal inventory, so the save point's journals are SAVE_RUN_OUT/run/*.jsonl after close.
The saved metadata is the .client.json of the checkpoint SAVE_RUN_OUT/m4-ui.json published.
"""
import hashlib
import json
from pathlib import Path
import sys

from c4b_profile import OUT
from c7d_compare import compare
from sv_storage import write


def ident(path):
    data = path.read_bytes()
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    save, reload, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    point = json.loads((save / 'm4-checkpoint-before-save.json').read_text(encoding='utf-8'))
    point['journals'] = {p.name: ident(p) for p in sorted((save / 'run').glob('*.jsonl'))}
    point['journals_basis'] = 'save run/*.jsonl after close (the M3 checkpoint has no journal inventory; as C5q/C5r)'
    savepoint = OUT / ('c5s-' + name + '-savepoint.json')
    savepoint.write_text(json.dumps(point), encoding='utf-8')
    published = json.loads((save / 'm4-ui.json').read_text(encoding='utf-8'))['save']
    metadata = Path(published['path'] + '.client.json') if 'path' in published else None
    assert metadata and metadata.exists(), 'saved checkpoint metadata: ' + json.dumps(published)[:400]
    pairs = {'save-vs-fresh': (savepoint, reload / 'generation-0/m4-checkpoint-before.json'),
             'save-vs-reload': (savepoint, reload / 'm4-checkpoint-before.json'),
             'fresh-vs-reload': (reload / 'generation-0/m4-checkpoint-before.json', reload / 'm4-checkpoint-before.json')}
    for pair, (a, b) in pairs.items():
        result = compare(a, b, metadata)
        write(OUT / ('c5s-' + name + '-' + pair + '-equality.json'), result)
        print(pair, result['equal'], {k: (v['equal'], v.get('different_keys')) for k, v in result['fields'].items()},
              [n for n, v in result['hash_bound_present_journals'].items() if not v['equal']])


if __name__ == '__main__':
    main()
