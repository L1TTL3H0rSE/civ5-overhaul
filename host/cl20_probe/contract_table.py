"""CL19: the dirty-bit table of the resume contract (markdown), C5p's dirty_table against CL18's transports (resume19 DIRTY)."""
import json
from pathlib import Path
from resume20 import BITS, DIRTY

C5P = Path(__file__).resolve().parents[2]/'client/spec/c5p-event-producers.json'
FLUSH = [31, 18, 21, 22, 19, 8, 11, 13, 24, 32, 33, 34, 35, 36]


def rows():
    out = []
    for row in json.loads(C5P.read_text(encoding='utf-8'))['dirty_table']:
        bit, event = row['bit'], row['lua_event']
        cl18 = DIRTY.get(bit)
        corrected = event != cl18 or bit in (12, 18, 21) or bit in (0, 31, 33)
        how = ('posted inside setDirty (true and false), never flushed' if bit == 12 else
               'flush: `look_at_selection_plot` (camera request) on the active turn, then cleared' if bit == 0 else
               f'flush position {FLUSH.index(bit) + 1}' + (' (in `native`)' if bit in (31, 33) else '') if bit in FLUSH else 'not flushed; dropped at a turn change')
        out.append(dict(bit=bit, name=BITS[bit] + '_DIRTY_BIT', cl18=cl18, c5p=event, delivery=how, note=row.get('note') or '',
                        cl19='CORRECTED' if corrected else 'BINARY'))
    return out


def table():
    lines = ['| Bit | `InterfaceDirtyBits` | CL18 transport | CL19 Lua event (C5p) | Delivery | Class |', '|---|---|---|---|---|---|']
    for r in rows():
        event = f"`Events.{r['c5p']}()`" if r['c5p'] else 'none' + (f" ({r['note']})" if r['note'] else '')
        lines.append(f"| {r['bit']} | `{r['name']}` | {('`' + r['cl18'] + '`') if r['cl18'] else 'none'} | {event} | {r['delivery']} | {r['cl19']} |")
    return '\n'.join(lines)


if __name__ == '__main__':
    print(table())
