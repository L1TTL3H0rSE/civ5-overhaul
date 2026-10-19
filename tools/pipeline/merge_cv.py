"""merge_cv.py <file> -> resolve conflict hunks: 'choices=(' lines are merged as an ordered union of both tuples; other hunks keep ours then theirs."""
import re, sys
from pathlib import Path
p = Path(sys.argv[1]); s = p.read_text(encoding='utf-8')
hunk = re.compile(r'^<<<<<<< [^\n]*\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]*\n', re.S | re.M)
def fix(m):
    ours, theirs = m.group(1), m.group(2)
    if 'choices=(' in ours and 'choices=(' in theirs:
        a = re.search(r'choices=\(([^)]*)\)', ours).group(1); b = re.search(r'choices=\(([^)]*)\)', theirs).group(1)
        items = [x.strip() for x in a.split(',') if x.strip()]
        for x in [x.strip() for x in b.split(',') if x.strip()]:
            if x not in items: items.append(x)
        return re.sub(r'choices=\([^)]*\)', 'choices=(' + ', '.join(items) + ')', ours, count=1)
    return ours + theirs
out, n = hunk.subn(fix, s)
p.write_text(out, encoding='utf-8'); print(p.name, n, 'hunks resolved')
