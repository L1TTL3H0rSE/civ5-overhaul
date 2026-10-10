"""Writes stubs.h: one class per engine interface the DLL expects. Every method the host does not override is a
stub that counts the call; engine_policy.txt says which stubs are justified no-ops for the headless scenarios,
every other stub is unsupported and fails the run when the DLL reaches it (see CONTRACT.md).

    python gen_stubs.py [--report]      --report: per interface, how many methods are implemented / noop / unsupported"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VP = os.path.join(os.environ.get('CIV5_VP_SRC') or os.path.join(os.path.dirname(HERE), 'vp-src'), 'CvGameCoreDLLUtil', 'include')
STUBS = (('EngineStubs', 'engine', 'ICvDLLUtility.h', ['ICvEngineUtility1', 'ICvEngineUtility2', 'ICvEngineUtility3', 'ICvEngineUtility4']),
         ('UserInterfaceStubs', 'ui', 'ICvDLLUserInterface.h', ['ICvUserInterface1', 'ICvUserInterface2']),
         ('ScriptSystemStubs', 'script', 'ICvDLLScriptSystem.h', ['ICvEngineScriptSystem1']))


def policy():
    """noop <prefix.Method> <reason> / assert-allow <substring> <reason>; '#' starts a comment."""
    noops, allows = {}, []
    for line in open(os.path.join(HERE, 'engine_policy.txt'), encoding='utf-8'):
        parts = line.split('#')[0].split(None, 2)
        if not parts:
            continue
        if parts[0] == 'noop':
            noops[parts[1]] = parts[2].strip() if len(parts) > 2 else ''
        elif parts[0] == 'assert-allow':
            allows.append(parts[1])
        else:
            raise SystemExit(f'engine_policy.txt: unknown directive {parts[0]!r}')
    return noops, allows


def event_method(prefix, name, result):
    if prefix == 'engine':
        return name.startswith(('Gameplay', 'Publish', 'TradeVisuals_'))
    return prefix == 'ui' and (result == 'void' or name in ('AddMessage', 'AddUnitMessage', 'AddPlotMessage',
        'AddCityMessage', 'RemoveFromSelectionList', 'DoAutoUnitCycle', 'updateCursorType')) and name != 'Destroy'


def event_parameters(params):
    """Name the one unnamed callback argument, keeping the native declarations intact."""
    result = []
    for index, param in enumerate(params.split(',') if params.strip() not in ('', 'void') else []):
        param = re.sub(r'\b_\w+_\b\s*', '', param.strip())
        match = re.match(r'^(.*?)\b(\w+)(\s*\[[^]]*\])?$', param)
        if not match or not match[1].strip():
            param += f' cl3_arg{index}'
            match = re.match(r'^(.*?)\b(\w+)(\s*\[[^]]*\])?$', param)
        result.append((param, match[1].strip() + (match[3] or ''), match[2]))
    return result


def event_value(typ, name, method):
    simple = re.sub(r'\bconst\b|\s+', '', typ)
    if simple == 'bool':
        return f'boolean({name})'
    if simple in ('char*', 'LPCTSTR', 'LPCSTR'):
        return f'string({name})'
    if simple in ('CvString', 'CvString&', 'std::string', 'std::string&'):
        return f'string({name}.c_str())'
    if simple in ('double', 'float'):
        return f'number({name})'
    helper = {'ICvUnit1*': 'unit', 'ICvCity1*': 'city', 'ICvPlot1*': 'plot', 'IDInfo&': 'id',
              'CvPopupInfo&': 'popup', 'CvPlotIndexVector&': 'plots', 'ICvCombatInfo1*': 'combat'}.get(simple)
    if helper:
        return f'{helper}({name})'
    if method == 'TradeVisuals_NewRoute' and simple == 'int[]':
        return f'integers({name}, nPlots)'
    if method == 'AddPopup' and name == 'pIntArray':
        return 'integers(pIntArray, iIntArraySize)'
    if method == 'AddPopup' and name == 'pBoolArray':
        return 'booleans(pBoolArray, iBoolArraySize)'
    if '*' in simple or '[]' in simple:
        return f'opaque({name} != NULL)'
    if '&' in simple:
        return 'opaque(true)'
    return f'integer({name})'


def event_capture(prefix, name, params):
    expressions = [f'cl3events::Event cl3_event("{prefix}", "{prefix}.{name}");']
    for _, typ, arg in event_parameters(params):
        expressions.append(f'cl3_event.arg("{arg}", "{typ}", cl3events::{event_value(typ, arg, name)});')
    expressions.append('cl3_event.emit();')
    return 'if (cl3events::active()) { ' + ' '.join(expressions) + ' } '


def methods(text, cls, prefix, noops):
    body = re.search(rf'^class {cls}\b.*?^}};', text, re.S | re.M).group(0)
    for m in re.finditer(r'virtual\s+(.*?)\s*=\s*0\s*;', body, re.S):
        decl = ' '.join(m.group(1).split())
        decl = re.sub(r'\b(DECLSPEC_DEPRECATED|__checkReturn)\b\s*', '', decl)
        head, name, params, const = re.match(r'^(.*?)\b(\w+)\s*\((.*)\)\s*(const)?$', decl, re.S).groups()
        params = re.sub(r'\s*=\s*[^,)]+', '', params)           # no default arguments in a definition
        ret = head.replace('DLLCALL', '').strip()
        if ret == 'void':
            value = ''
        elif ret == 'bool':
            value = ' return false;'
        elif '*' in ret:
            value = ' return NULL;'
        elif re.fullmatch(r'(const )?(unsigned )?(int|uint|float|double|long|short|size_t|DWORD)', ret):
            value = ' return 0;'
        else:
            value = f' return {ret}();'
        full = f'{prefix}.{name}'
        call = f'engineNoop("{full}")' if full in noops else f'engineUnsupported("{full}")'
        capture = ''
        if event_method(prefix, name, ret):
            params = ', '.join(p[0] for p in event_parameters(params))
            capture = event_capture(prefix, name, params)
        yield f'    {head}{name}({params}){" " + const if const else ""} {{ {capture}{call};{value} }}'


def overrides():
    """prefix.Method of every stub host.cpp overrides (= implemented)."""
    prefixes = {stub: prefix for stub, prefix, _, _ in STUBS}
    found = set()
    for m in re.finditer(r'^struct \w+ : (\w+) \{(.*?)^\};', open(os.path.join(HERE, 'host.cpp'), encoding='latin-1').read(), re.S | re.M):
        if m.group(1) in prefixes:
            found |= {f'{prefixes[m.group(1)]}.{n}' for n in re.findall(r'(\w+)\s*\([^()]*\)\s*(?:const\s*)?override\b', m.group(2))}
    return found


def report(seen, noops):
    done = overrides()
    for _, prefix, _, _ in STUBS:
        names = [n for n in seen if n.startswith(prefix + '.')]
        impl, noop = sum(n in done for n in names), sum(n in noops and n not in done for n in names)
        print(f'{prefix:7} {len(names):4} methods: {impl:3} implemented, {noop:3} noop, {len(names) - impl - noop:4} unsupported')
    print('unsupported (reaching one fails the run):')
    for n in sorted(n for n in seen if n not in done and n not in noops):
        print('  ' + n)


def main(show_report=False):
    noops, allows = policy()
    out = ['// generated by gen_stubs.py from the Vox Populi interface headers and engine_policy.txt - do not edit', '#pragma once',
           'void engineNoop(const char* name);           // counted; justified in engine_policy.txt',
           'void engineUnsupported(const char* name);    // counted and fails the run',
           'static const char* const kAssertAllow[] = { ' + ''.join(f'"{a}", ' for a in allows) + '0 };', '']
    seen = set()
    for stub, prefix, header, classes in STUBS:
        text = open(os.path.join(VP, header), encoding='latin-1').read()
        out.append(f'struct {stub} : public {classes[-1]} {{')
        for cls in classes:
            out.append(f'    // {cls}')
            for line in methods(text, cls, prefix, noops):
                seen.add(re.search(r'engine(?:Noop|Unsupported)\("([^"]+)"', line).group(1))
                out.append(line)
        out += ['};', '']
    unknown = set(noops) - seen
    if unknown:
        raise SystemExit(f'engine_policy.txt names methods that do not exist: {sorted(unknown)}')
    open(os.path.join(HERE, 'stubs.h'), 'w').write('\n'.join(out))
    if show_report:
        report(seen, noops)


if __name__ == '__main__':
    main('--report' in sys.argv[1:])
