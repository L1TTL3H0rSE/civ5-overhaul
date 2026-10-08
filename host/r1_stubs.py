"""Emit AMD64 abort-only function thunks, never data/vtables or successful returns.

The thunk captures the Windows x64 argument locations before using any registers.
Pointer arguments are presence-only in the repeatable journal; raw bits are separate.
"""
import ctypes
import json
import re


def demangle(symbol):
    api = ctypes.WinDLL('dbghelp').UnDecorateSymbolName
    api.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint, ctypes.c_uint]
    buffer = ctypes.create_string_buffer(32768)
    if not api(symbol.encode(), buffer, len(buffer), 0):
        raise ValueError('cannot demangle ' + symbol)
    return re.sub(r'\s*__ptr64', '', buffer.value.decode())


def argument_kinds(signature):
    # Reject anything outside ordinary functions instead of inventing a layout.
    if '`' in signature or '...' in signature:
        raise ValueError('non-function or variadic symbol: ' + signature)
    start = signature.find('(')
    end = signature.rfind(')')
    if start < 0 or end < start:
        raise ValueError('not a function: ' + signature)
    head, body = signature[:start], signature[start + 1:end]
    member = head.startswith(('public: ', 'protected: ', 'private: ')) and ' static ' not in head
    kinds = 'p' if member else ''
    # Nontrivial class values return through a caller-owned buffer (after this for members).
    result = re.sub(r'^(public|private|protected):\s*(static |virtual )?', '', head).split('__cdecl')[0].strip()
    if result.startswith(('class ', 'struct ')) and not result.endswith(('*', '&')):
        kinds += 'p'
    if body == 'void' or not body:
        return kinds
    depth, args, at = 0, [], 0
    for i, c in enumerate(body):
        if c in '<(':
            depth += 1
        elif c in '>)':
            depth -= 1
        elif c == ',' and depth == 0:
            args.append(body[at:i].strip())
            at = i + 1
    args.append(body[at:].strip())
    for arg in args:
        if '*' in arg or '&' in arg or arg.startswith(('class ', 'struct ')):
            kinds += 'p'
        elif arg == 'float':
            kinds += 'f'
        elif arg == 'double':
            kinds += 'd'
        elif arg == 'bool':
            kinds += 'b'
        elif '__int64' in arg:
            kinds += 'q' if 'unsigned' in arg else 's'
        elif arg in ('char', 'signed char', 'short'):
            kinds += 'h' if arg == 'short' else 'c'
        elif arg in ('unsigned char', 'unsigned short', 'wchar_t'):
            kinds += 'B' if arg == 'unsigned char' else 'H'
        elif arg.startswith('enum ') or arg in ('int', 'long'):
            kinds += 'i'
        elif arg in ('unsigned int', 'unsigned long'):
            kinds += 'u'
        else:
            raise ValueError('unsupported argument type ' + arg + ' in ' + signature)
    if len(kinds) > 32:
        raise ValueError('argument capture exceeds bounded journal')
    return kinds


def unresolved(log):
    errors = [line for line in log.splitlines() if 'lld-link: error:' in line]
    pattern = r'lld-link: error: (?:<root>: )?undefined symbol: (\S+)'
    if any(not re.fullmatch(pattern, line) for line in errors):
        raise ValueError('non-symbol linker failure')
    return sorted(set(re.fullmatch(pattern, line)[1] for line in errors))


def generate(symbols, path):
    rows, asm = [], ['.text']
    for i, symbol in enumerate(symbols):
        raw = symbol.removeprefix('__imp_')
        if not raw.startswith('?'):
            raise ValueError('unclassified non-C++ dependency: ' + raw)
        signature = demangle(raw)
        if not any(token in signature for token in ('Database::', 'Localization::', 'FDataStream',
                'FMemoryStream', 'FAuto', 'FString', 'FTimer', 'FCRC', 'FIFileSystem', 'FILogFileMgr', 'FDebugHelper',
                'FCallStack', 'FLua', 'CvWorldBuilder', 'ModData', 'ModType', 'ModEnum', 'FireMalloc', 'FireFree',
                'FSerialization::', 'CvStringUtils::')):
            raise ValueError('not a closed library dependency: ' + signature)
        kinds = argument_kinds(signature)
        rows.append(dict(symbol=symbol, signature=signature, argument_kinds=kinds, disposition='abort: exit 78'))
        label = 'r1_stub_' + str(i)
        if symbol.startswith('__imp_'):
            asm += ['.data', '.p2align 3', '.globl "' + symbol + '"', '"' + symbol + '":', '.quad ' + label, '.text']
        else:
            asm += ['.globl "' + symbol + '"', '"' + symbol + '":']
        asm += [label + ':', 'subq $104, %rsp',
                'movq %rcx, 32(%rsp)', 'movq %rdx, 40(%rsp)', 'movq %r8, 48(%rsp)', 'movq %r9, 56(%rsp)',
                'movq %xmm0, 64(%rsp)', 'movq %xmm1, 72(%rsp)', 'movq %xmm2, 80(%rsp)', 'movq %xmm3, 88(%rsp)',
                'leaq 144(%rsp), %rax', 'movq %rax, 96(%rsp)',
                'leaq ' + label + '_name(%rip), %rcx', 'leaq ' + label + '_kinds(%rip), %rdx',
                'leaq 32(%rsp), %r8', 'callq r1_abort_abi', 'ud2',
                '.section .rdata,"dr"', label + '_name:', '.asciz ' + json.dumps(raw),
                label + '_kinds:', '.asciz ' + json.dumps(kinds), '.text']
    path.write_text('\n'.join(asm) + '\n')
    return rows
