"""Symbolizes the read trace of a load run: python save_trace.py <run dir> [--dll <dll with its pdb>]

The run must have been made with CIV5_SAVE_TRACE=<from>-<to> (positions in the inflated game stream); save.cpp then
writes <run>/save_trace.txt, one line per read: position, size, return addresses into the DLL (rva), first bytes.
This writes <run>/save_trace_sym.txt: consecutive reads from the same source line collapsed into one row
(position, count, first bytes, innermost VP source frames). Needs the DLL's PDB next to it (toolchain/out).
"""
import json
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TC = os.environ.get('CIV5_TOOLCHAIN') or os.path.join(os.path.dirname(HERE), 'toolchain')
SYM = os.path.join(TC, 'llvm19', 'bin', 'llvm-symbolizer.exe')
PLUMBING = ('FDataStream.h', 'CvSerialize.h', 'CvStreamLoadVisitor', 'CvEnumMap', 'xutility', 'vector', 'CvWeightedVector.h',
            'CvBitfield.h', 'FStlContainerSerialization.h', 'CvSpanSerialization.h', 'CvGameCoreEnumSerialization.h')


def main(run, dll):
    pe = open(dll, 'rb').read(4096)
    header = struct.unpack_from('<I', pe, 0x3c)[0]
    magic = struct.unpack_from('<H', pe, header + 0x18)[0]
    if magic not in (0x10b, 0x20b):
        raise ValueError('unsupported PE optional header')
    base = struct.unpack_from('<Q' if magic == 0x20b else '<I', pe, header + (0x30 if magic == 0x20b else 0x34))[0]
    rows = [l.split() for l in open(os.path.join(run, 'save_trace.txt'))]
    rvas = sorted({int(a, 16) for r in rows if len(r) > 2 for a in r[2].split(',') if a})
    out = subprocess.run([SYM, '--obj=' + dll, '--functions=short', '--inlining', '--output-style=JSON'],
                         input=''.join(f'{base + a - 1:#x}\n' for a in rvas), capture_output=True, text=True, check=True).stdout
    frames = {a: [(s['FunctionName'], f"{os.path.basename(s['FileName'])}:{s['Line']}") for s in json.loads(l)['Symbol'] if s['FunctionName']]
              for a, l in zip(rvas, out.strip().split('\n'))}

    def where(col):                 # the first frames that are VP code, not stream plumbing
        chain = [f for a in col.split(',') if a for f in frames.get(int(a, 16), [])]
        keep = [f for f in chain if not any(p in f[1] for p in PLUMBING)] or chain
        return ' <- '.join(f'{fn}@{fl}' for fn, fl in keep[:3]) or '?'

    with open(os.path.join(run, 'save_trace_sym.txt'), 'w') as f:
        prev, start, n, first = None, 0, 0, ''
        for r in rows + [None]:
            w = where(r[2]) if r and len(r) > 2 else None
            if w != prev or r is None:
                if prev is not None:
                    f.write(f'{start:>10} x{n:<6} {first:16} {prev}\n')
                if r is None:
                    break
                prev, start, n, first = w, int(r[0]), 0, r[3] if len(r) > 3 else ''
            n += 1
    print('wrote', os.path.join(run, 'save_trace_sym.txt'))


if __name__ == '__main__':
    a = sys.argv[1:]
    dll = a[a.index('--dll') + 1] if '--dll' in a else os.path.join(TC, 'out', 'CvGameCore_Expansion2.dll')
    main(a[0], dll)
