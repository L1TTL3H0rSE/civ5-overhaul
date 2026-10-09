"""Compare the actual full DLL byte streams at all six reload checkpoints."""
import hashlib
import json
import sys
from pathlib import Path


def first_difference(left, right):
    for start in range(0, min(len(left), len(right)), 65536):
        a, b = left[start:start + 65536], right[start:start + 65536]
        if a != b:
            for offset, (x, y) in enumerate(zip(a, b)):
                if x != y:
                    return start + offset
    return None if len(left) == len(right) else min(len(left), len(right))


assert first_difference(b'abc', b'abc') is None
assert first_difference(b'abc', b'abd') == 2
assert first_difference(b'ab', b'abc') == 2
assert first_difference(b'a' * 65536 + b'b', b'a' * 65536 + b'c') == 65536


if __name__ == '__main__':
    source, reload1, reload2, output = map(Path, sys.argv[1:])
    rows = []
    for number, reload in enumerate((reload1, reload2), 1):
        for turn in range(100, 106):
            paths = [directory / ('state_turn_%d.bin' % turn) for directory in (source, reload)]
            left, right = [path.read_bytes() for path in paths]
            rows.append(dict(reload='reload%d' % number, turn=turn,
                             left=str(paths[0]), right=str(paths[1]),
                             left_bytes=len(left), right_bytes=len(right),
                             left_sha256=hashlib.sha256(left).hexdigest(),
                             right_sha256=hashlib.sha256(right).hexdigest(),
                             byte_equal=left == right, first_byte=first_difference(left, right)))
    result = dict(status='PASS' if all(row['byte_equal'] for row in rows) else 'FAIL', checkpoints=rows)
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(result['status'], output)
