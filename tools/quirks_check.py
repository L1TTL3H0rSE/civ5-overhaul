"""Format check of QUIRKS.md (decision 168): columns, unique sequential IDs, allowed layer/gameplay/status values.

python tools/quirks_check.py [path]   (exit 0 = OK and prints counts; exit 1 = errors listed)
"""
import re
import sys
from collections import Counter
from pathlib import Path

HEADER = ['ID', 'Слой', 'Где', 'Что делает оригинал', 'Что делаем мы', 'Трогает геймплей/сейвы', 'Исправление', 'Статус']
LAYERS = {'DLL', 'exe', 'Lua-UI', 'данные'}
GAMEPLAY = ('да', 'нет', 'неизвестно')
# a status may carry a parenthesised note: "отклонились (объявлено)", "исправляется (C5w)"
STATUSES = ('повторяем', 'отклонились', 'исправляется', 'исправлено', 'решение владельца: оставить')
SIZES = ('мал', 'средн', 'велик')


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def first_word(value, allowed):
    return next((a for a in allowed if value == a or value.startswith(a + ' ') or value.startswith(a + ',')
                 or value.startswith(a + ' —')), None)


def check(text):
    """Return (errors, rows); rows are dicts keyed by HEADER."""
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith('|') and cells(l) == HEADER), None)
    if start is None:
        return ['table header not found (expected columns: %s)' % ' | '.join(HEADER)], []
    if not re.fullmatch(r'\|(\s*-+\s*\|){%d}' % len(HEADER), lines[start + 1].strip()):
        return ['line %d: separator row malformed' % (start + 2)], []
    errors, rows, seen = [], [], set()
    for n, line in enumerate(lines[start + 2:], start + 3):
        if not line.startswith('|'):
            break
        row = cells(line)
        if len(row) != len(HEADER):
            errors.append('line %d: %d columns, expected %d (a "|" inside a cell?)' % (n, len(row), len(HEADER)))
            continue
        r = dict(zip(HEADER, row))
        where = 'line %d (%s)' % (n, r['ID'])
        if not re.fullmatch(r'Q-\d{3}', r['ID']):
            errors.append('%s: ID must be Q-nnn' % where)
        elif r['ID'] in seen:
            errors.append('%s: duplicate ID' % where)
        elif int(r['ID'][2:]) != len(rows) + 1:
            errors.append('%s: ID out of sequence, expected Q-%03d' % (where, len(rows) + 1))
        seen.add(r['ID'])
        for col in HEADER:
            if not r[col]:
                errors.append('%s: empty column %r' % (where, col))
        if r['Слой'] not in LAYERS:
            errors.append('%s: layer %r not in %s' % (where, r['Слой'], sorted(LAYERS)))
        if not first_word(r['Трогает геймплей/сейвы'], GAMEPLAY):
            errors.append('%s: gameplay must start with да / нет / неизвестно' % where)
        if not first_word(r['Статус'], STATUSES):
            errors.append('%s: status %r must start with one of %s' % (where, r['Статус'], STATUSES))
        rows.append(r)
    if not rows:
        errors.append('table has no rows')
    return errors, rows


def summary(rows):
    count = lambda key, allowed: Counter(first_word(r[key], allowed) for r in rows)
    size = Counter(next((s for s in SIZES if re.search(r'\b%s\b' % s, r['Исправление'])), '—') for r in rows)
    return dict(rows=len(rows), layer=dict(count('Слой', LAYERS)), gameplay=dict(count('Трогает геймплей/сейвы', GAMEPLAY)),
                status=dict(count('Статус', STATUSES)), size=dict(size))


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8')
    path = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1] / 'QUIRKS.md'
    errors, rows = check(path.read_text(encoding='utf-8'))
    for e in errors:
        print('ERROR', e)
    if errors:
        return 1
    print('OK', path, summary(rows))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
