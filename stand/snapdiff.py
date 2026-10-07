"""Compares snapshot JSON files structurally and prints the first differing path with both values.

    python stand/snapdiff.py A.json B.json [C.json ...]     -> exit 0 when all equal A, else 1

Dict keys are walked in sorted order, lists by index, so the first difference is stable. Only the three
documented raw serialized block hashes are excluded; new fields under volatile remain compared.
Equality means equality of the observed projection, never full gameplay conformance."""
import json
import re
import sys

MISSING = '<missing>'
# These aggregate hashes contain source-confirmed pointer/uninitialized bytes (host/diagnostics.md).
# They do not make game/teams/players semantic fields optional. In particular, map remains compared.
NOISE_PATHS = frozenset({
    'volatile.state_hash_game', 'volatile.state_hash_teams', 'volatile.state_hash_players',
})


def first_diff(a, b, path=''):
    """(path, a_value, b_value) of the first difference, or None."""
    if type(a) is not type(b):                          # 1 vs 1.0 vs true are different snapshots
        return path, a, b
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            p = f'{path}.{k}' if path else k
            if p in NOISE_PATHS:
                continue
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


def _resolve_path(value, path):
    """Return value and structural path; ID selectors resolve to indices in this snapshot."""
    if not isinstance(path, str):
        raise ValueError(f'invalid field path: {path!r}')
    tokens = re.findall(r'(?:^|\.)([^.\[\]]+)|\[(\d+|id=-?\d+)\]', path)
    rebuilt = ''
    for key, selector in tokens:
        rebuilt += ('.' if rebuilt else '') + key if key else f'[{selector}]'
    if not tokens or rebuilt != path:
        raise ValueError(f'invalid field path: {path!r}')
    normalized = ''
    for key, selector in tokens:
        if key:
            normalized += ('.' if normalized else '') + key
            value = value.get(key, MISSING) if isinstance(value, dict) else MISSING
        else:
            if selector.startswith('id='):
                matches = [i for i, item in enumerate(value)
                           if isinstance(item, dict) and type(item.get('id')) is int and item['id'] == int(selector[3:])
                           ] if isinstance(value, list) else []
                if len(matches) > 1:
                    raise ValueError(f'ambiguous ID selector in field path: {path!r}')
                if matches:
                    selector = str(matches[0])
            else:
                selector = str(int(selector))
            normalized += f'[{selector}]'
            value = value[int(selector)] if isinstance(value, list) and selector.isdigit() and int(selector) < len(value) else MISSING
    return value, normalized


def get_path(value, path):
    """Exact dotted path with [index] or [id=integer] selectors; never evaluate input."""
    return _resolve_path(value, path)[0]


def _overlap(a, b):
    return a == b or a.startswith(b + '.') or b.startswith(a + '.') or a.startswith(b + '[') or b.startswith(a + '[')


def _null_paths(value, path):
    if value is None:
        yield path
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _null_paths(item, f'{path}.{key}')
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from _null_paths(item, f'{path}[{i}]')


def compare_required(actual, reference, required_fields):
    """List conformance problems, including unavailable required values on either side.

    Required objects compare recursively. Coverage.missing also invalidates their descendants.
    Equal nulls cannot prove conformance. Known empty collections and false/zero remain valid values.
    """
    problems = []
    if not required_fields:
        return ['required_fields is empty; no conformance claim can be made']
    for path in required_fields:
        if any(_overlap(path, noise) for noise in NOISE_PATHS):
            problems.append(f'{path}: raw noisy evidence cannot be a required semantic field')
            continue
        unavailable = False
        values = []
        for label, snapshot in (('actual', actual), ('reference', reference)):
            value, normalized_path = _resolve_path(snapshot, path)
            values.append(value)
            if value is MISSING or value is None:
                problems.append(f'{path}: {label} required field is missing or null')
                unavailable = True
            elif list(_null_paths(value, path)):
                problems.append(f'{path}: {label} required field contains null at {next(_null_paths(value, path))}')
                unavailable = True
            missing = get_path(snapshot, 'diagnostics.coverage.missing')
            if isinstance(missing, dict):
                for gap in sorted(missing, key=str):
                    try:
                        _, normalized_gap = _resolve_path(snapshot, gap)
                    except ValueError as error:
                        problems.append(f'{path}: {label} invalid coverage path {gap!r}: {error}')
                        unavailable = True
                        continue
                    if _overlap(normalized_path, normalized_gap):
                        problems.append(f'{path}: {label} coverage missing {gap}: {missing[gap]}')
                        unavailable = True
        if not unavailable:
            difference = first_diff(values[0], values[1], path)
            if difference:
                problems.append(describe(difference))
    return problems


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
