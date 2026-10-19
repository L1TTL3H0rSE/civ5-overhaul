"""C5o repeat equality: two M3 reports of the same executable, every checkpoint incl. R129/H130 (state hash).

python client/tools/c5o_repeat_compare.py LEFT/m3-ui-run.json RIGHT/m3-ui-run.json NAME -> client/out/c5o-NAME-equality.json
Reuses C5k compare (R129/H130 observation, journals, legal, state hash) and C5n later (every intermediate checkpoint).
"""
import json
from pathlib import Path
import sys

from c4b_profile import OUT, identity
from c5k_evidence import compare
from c5n_evidence import later
from c5g_check import TASK


def main():
    left, right, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    a, b = (json.loads(p.read_text()) for p in (left, right))
    requests = lambda r: [c.get('request') or (c.get('reply') or {}).get('request') for c in r.get('commands', [])]
    result = dict(left=identity(left), right=identity(right), status=(a['status'], b['status']),
                  actions=(a.get('actions_completed'), b.get('actions_completed')),
                  boundaries=compare(a, b), later=later(a, b),
                  state_hashes={k: (a['checkpoints'][k].get('state_sha256'), b['checkpoints'].get(k, {}).get('state_sha256'))
                                for k in a.get('checkpoints', {}) if a['checkpoints'][k].get('state_sha256')},
                  commands_equal=requests(a) == requests(b),
                  refusals=[(x.get('kind'), x.get('status'), y.get('status')) for x, y in zip(a.get('live_refusals', []), b.get('live_refusals', []))],
                  path_failures=(len(a.get('path_failures', [])), len(b.get('path_failures', []))),
                  frames_equal={k: a['frames'][k]['sha256'] == b['frames'].get(k, {}).get('sha256') for k in a.get('frames', {})})
    flat = [v for c in result['boundaries'].values() if isinstance(c, dict) for k, v in c.items() if k in ('observation', 'legal', 'state')]
    flat += [v for c in result['later'].values() if isinstance(c, dict) for v in c.values()]
    result['equal'] = bool(flat) and all(flat) and result['commands_equal'] and all(x == y == 'PASS' for _, x, y in result['refusals'])
    target = OUT / (TASK + '-' + name + '-equality.json')
    target.write_text(json.dumps(result, indent=1) + '\n')
    print('equal', result['equal'], 'checkpoints', len(result['later']) + 2, target)


if __name__ == '__main__':
    main()
