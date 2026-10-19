"""union_report.py <file> -> resolve every conflict hunk by keeping ours then theirs, separated by a '---' rule."""
import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding='utf-8')
hunk = re.compile(r'^<<<<<<< [^\n]*\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]*\n', re.S | re.M)


def keep_both(m):
    ours, theirs = m.group(1).rstrip('\n'), m.group(2).rstrip('\n')
    sep = '' if ours.endswith('---') else '\n\n---'
    return f'{ours}{sep}\n\n{theirs}\n'


s, n = hunk.subn(keep_both, s)
assert n and not re.search(r'^(<<<<<<<|=======|>>>>>>>)', s, re.M), 'unresolved markers'
p.write_text(s, encoding='utf-8')
print(f'{p}: {n} hunk(s) resolved')
