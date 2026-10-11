"""Exercise CL3 mapper refusals; no core load, send sink, or game mutation."""
import copy
import json
import subprocess

from asset_inventory import GAME, MODS
from c4b_profile import OUT, REPO, identity, write


def main():
    base = dict(tuple=dict(tech_symbol='TECH_POTTERY', discover=0, stealFrom=-1, shift=False),
                legal=dict(next_sequence=7, turn=129, phase='human_active', player=0))
    changes = [('free', 'tuple', 'discover', 1, 'R12-RESEARCH-TUPLE'),
               ('theft', 'tuple', 'stealFrom', 3, 'R12-RESEARCH-TUPLE'),
               ('queued', 'tuple', 'shift', True, 'R12-RESEARCH-TUPLE'),
               ('wrong-phase', 'legal', 'phase', 'initial', 'human-active'),
               ('bad-sequence', 'legal', 'next_sequence', 0, 'integer required'),
               ('invalid-symbol', 'tuple', 'tech_symbol', 'TECH_POTTERY injected', 'technology symbol')]
    vectors = []
    for name, group, field, value, _ in changes:
        data = copy.deepcopy(base)
        data[group][field] = value
        vectors.append(dict(id=name, input=data))
    path = OUT / 'c4f-research-refusals-input.json'
    write(path, dict(family='C4-SESSION', vectors=vectors))
    before = identity(OUT / 'client.exe')
    result = subprocess.run([str(OUT / 'client.exe'), '--c4-vectors', str(path), '--install', str(GAME),
                             '--mods', str(MODS), '--profile', str(OUT / 'c3c-profile.json')],
                            cwd=REPO, capture_output=True, text=True, encoding='utf-8')
    assert result.returncode == 0, result.stderr
    rows = json.loads(result.stdout)['results']
    assert len(rows) == len(changes)
    for row, (name, _, _, _, reason) in zip(rows, changes):
        assert row['id'] == name and reason in row.get('error', '') and 'actual' not in row, row
    assert before == identity(OUT / 'client.exe')
    write(OUT / 'c4f-research-refusals.json', dict(executable=before, input=identity(path),
                                               results=rows, PASS=len(rows), sent_commands=0))
    print('PASS: six unsupported/malformed research envelopes refused without a core or command sink')


if __name__ == '__main__':
    main()
