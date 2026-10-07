"""Read exact ordered P15 settler decisions; only log prefixes are discarded.

    python stand/decision_trace.py LOG                 # compact JSON
    python stand/decision_trace.py LOG OTHER [OTHER...] # first difference, exit 1

Missing or invalid traces exit 2. No engine, score normalization, or candidate sorting.
"""
import argparse
import json
import re
import sys

if __package__:
    from . import snapdiff
else:
    import snapdiff


FIELDS = {
    'start': 'turn player unit x y moves value elapsed rng calls'.split(),
    'candidate': 'player unit x y value incumbent accept'.split(),
    'choice': 'player unit x y value'.split(),
}
MARKER = re.compile(r'\bP15\s+(\S+)(.*)$')
INTEGER = re.compile(r'-?[0-9]+\Z')


class TraceError(ValueError):
    """A decision is missing, incomplete, or outside the declared trace grammar."""


def parse_trace(text, source='<text>'):
    decisions, current = [], None
    for line_number, line in enumerate(text.splitlines(), 1):
        match = MARKER.search(line)
        if not match:
            continue
        kind, payload = match.groups()
        where = f'{source}:{line_number}'
        if kind not in FIELDS:
            if current is not None:
                raise TraceError(f'{where}: unexpected P15 event {kind!r} before choice')
            continue
        values = {}
        for token in payload.split():
            key, separator, value = token.partition('=')
            if not separator or key not in FIELDS[kind] or key in values or not INTEGER.fullmatch(value):
                raise TraceError(f'{where}: invalid, unknown, or duplicate {kind} field {token!r}')
            values[key] = int(value)
        missing = set(FIELDS[kind]) - values.keys()
        if missing:
            raise TraceError(f'{where}: {kind} missing fields {", ".join(sorted(missing))}')
        if kind == 'start':
            if current is not None:
                raise TraceError(f'{where}: start before previous choice')
            current = {'start': values, 'candidates': [], 'choice': None}
        else:
            if current is None:
                raise TraceError(f'{where}: {kind} without start')
            if any(values[key] != current['start'][key] for key in ('player', 'unit')):
                raise TraceError(f'{where}: {kind} player/unit does not match start')
            if kind == 'candidate':
                current['candidates'].append(values)
            else:
                if not current['candidates']:
                    raise TraceError(f'{where}: choice without candidates')
                current['choice'] = values
                decisions.append(current)
                current = None
    if current is not None:
        raise TraceError(f'{source}: incomplete decision: missing choice')
    if not decisions:
        raise TraceError(f'{source}: no complete P15 decisions')
    return {'decisions': decisions}


def read_trace(path):
    with open(path, encoding='utf-8-sig') as stream:
        return parse_trace(stream.read(), str(path))


def first_diff(left, right):
    """First difference in decision/event order, including the original candidate order."""
    a, b = left['decisions'], right['decisions']
    for index in range(max(len(a), len(b))):
        path = f'decisions[{index}]'
        if index >= len(a) or index >= len(b):
            return path, a[index] if index < len(a) else snapdiff.MISSING, b[index] if index < len(b) else snapdiff.MISSING
        for part in ('start', 'candidates', 'choice'):
            difference = snapdiff.first_diff(a[index][part], b[index][part], f'{path}.{part}')
            if difference:
                return difference
    return None


def compare_logs(left, right):
    return first_diff(read_trace(left), read_trace(right))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('logs', nargs='+')
    args = parser.parse_args(argv)
    try:
        traces = [read_trace(path) for path in args.logs]
        if len(traces) == 1:
            print(json.dumps(traces[0], separators=(',', ':')))
            return 0
        for path, trace in zip(args.logs[1:], traces[1:]):
            difference = first_diff(traces[0], trace)
            if difference:
                print(f'{path}: {snapdiff.describe(difference)}')
                return 1
        print(f'{len(traces)} ordered decision traces equal')
        return 0
    except (OSError, UnicodeError, TraceError) as error:
        print(f'decision trace: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
