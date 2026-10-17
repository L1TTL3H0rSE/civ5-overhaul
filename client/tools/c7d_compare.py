"""Compare C7d captured state exactly; never call a native core or normalize state."""
import argparse
import hashlib
import json
from pathlib import Path

from c4b_profile import identity
from sv_gate import C5G, C5H
if C5G or C5H:
    from c5g_check import STORAGE
else:
    from c7d_check import STORAGE
from sv_storage import write


def read(path):
    assert path.resolve(strict=True).is_relative_to(STORAGE)
    return json.loads(path.read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def compare(reference, target, saved):
    before, after, client = read(reference), read(target), read(saved)
    result = dict(reference=identity(reference), target=identity(target), checkpoint_metadata=identity(saved), fields={})
    for name in ('observation', 'ui', 'hud', 'hud_controls'):
        a, b = before[name], after[name]
        assert isinstance(a, dict) and a and isinstance(b, dict) and b, 'missing exposed state: ' + name
        row = dict(equal=a == b, before_sha256=digest(a), after_sha256=digest(b))
        if isinstance(a, dict) and isinstance(b, dict):
            row['different_keys'] = [k for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)]
        result['fields'][name] = row
    metadata = client['native_header']['metadata']
    assert client['native_header']['format'] == 'c5rt' and client['native_header']['layout'] == 2
    bound = {k.removeprefix('journal.'): v for k, v in metadata.items() if k.startswith('journal.')}
    assert bound, 'no hash-bound journal inventory exposed; equality is unqualified'
    result['hash_bound_present_journals'] = {}
    for name, expected in bound.items():
        a, b = before['journals'].get(name), after['journals'].get(name)
        result['hash_bound_present_journals'][name] = dict(before=a, after=b, saved_sha256=expected,
            equal=a == b and a is not None and a['sha256'] == expected)
    result['all_journal_inventory_differences'] = {name: dict(before=before['journals'].get(name), after=after['journals'].get(name))
        for name in sorted(before['journals'].keys() | after['journals'].keys())
        if before['journals'].get(name) != after['journals'].get(name)}
    result['scope'] = 'Exact exposed state and every hash-bound present journal. The public header does not enumerate absent journal names; no independent 25-name coverage claim.'
    result['equal'] = all(result['fields'][name]['equal'] for name in ('observation', 'ui', 'hud')) and all(
        row['equal'] for row in result['hash_bound_present_journals'].values())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('saved_metadata', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    assert args.output.resolve().is_relative_to(STORAGE)
    result = compare(args.reference, args.target, args.saved_metadata)
    write(args.output, result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
