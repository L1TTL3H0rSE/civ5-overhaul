"""Compares snapshot JSON files structurally and prints the first differing path with both values.

    python stand/snapdiff.py A.json B.json [C.json ...]     -> exit 0 when all equal A, else 1

Dict keys are walked in sorted order, lists by index, so the first difference is stable. The top-level key
"volatile" is not compared: the host puts there what it knows cannot be equal across processes (CONTRACT.md)."""
import json
import sys

MISSING = '<missing>'
VOLATILE = 'volatile'


def first_diff(a, b, path=''):
    """(path, a_value, b_value) of the first difference, or None."""
    if type(a) is not type(b):                          # 1 vs 1.0 vs true are different snapshots
        return path, a, b
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if not path and k == VOLATILE:
                continue
            p = f'{path}.{k}' if path else k
            if k not in a or k not in b:
                return p, a.get(k, MISSING), b.get(k, MISSING)
            d = first_diff(a[k], b[k], p)
            if d:
                return d
        return None
    if isinstance(a, list):
        for i in range(max(len(a), len(b))):
            if i >= len(a) or i >= len(b):
                return f'{path}[{i}]', a[i] if i < len(a) else MISSING, b[i] if i < len(b) else MISSING
            d = first_diff(a[i], b[i], f'{path}[{i}]')
            if d:
                return d
        return None
    return None if a == b else (path, a, b)


def show(v):
    s = v if v is MISSING else json.dumps(v, sort_keys=True)
    return s if len(s) <= 80 else s[:77] + '...'


def describe(d):
    path, a, b = d
    return f'{path or "<root>"}: {show(a)} != {show(b)}'


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    base = load(argv[0])
    differ = False
    for other in argv[1:]:
        d = first_diff(base, load(other))
        if d:
            differ = True
            print(f'{other}: {describe(d)}')
    if not differ:
        print(f'{len(argv)} snapshots equal')
    return 1 if differ else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
