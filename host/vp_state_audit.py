"""Reproducible, conservative VP serialization/startup cross-reference (not C++ dataflow).

python host/vp_state_audit.py --source ../civ5/vp-src --out host/work/v1/audit-before.json
Records every discovered Serialize/Read/Write member, startup writes and all usage sites.
Missing lexical writes are candidates, never automatically confirmed defects. Review
constructors of aggregate members, setters, conditional paths and clang-tidy separately.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import posixpath
import re

STARTUP = {'init', 'reset', 'uninit', 'clear', 'ai_reset', 'mapinit', 'initwithnameoffset', 'resetvariables', 'resetai'}

def scrub(text):
    return re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
                  lambda m: re.sub(r'[^\n]', ' ', m[0]), text)


def closing(text, start, left, right):
    level = 0
    for i in range(start, len(text)):
        if text[i] == left:
            level += 1
        elif text[i] == right:
            level -= 1
            if level == 0:
                return i
    raise ValueError(f'unbalanced {left} at {start}')


def functions(text):
    """Out-of-line definitions plus inline methods in named classes/structs."""
    scopes = []
    for match in re.finditer(r'\b(?:class|struct)\s+(\w+)(?:\s*:[^{;]+)?\s*\{', text):
        start = text.index('{', match.start())
        scopes.append((start, closing(text, start, '{', '}'), match[1]))
    pattern = r'\b(?:(\w+)::)?(~?\w+)\s*\('
    emitted = set()
    for match in re.finditer(pattern, text):
        cls, name = match.groups()
        if not cls:
            containing = [s for s in scopes if s[0] < match.start() < s[1]]
            if not containing:
                continue
            cls = max(containing)[2]
        if name in ('if', 'for', 'while', 'switch', 'catch', 'sizeof'):
            continue
        endargs = closing(text, text.index('(', match.start()), '(', ')')
        tail = text[endargs + 1:]
        opening = re.match(r'\s*(?:const\s*)?(?:override\s*)?(?::[^;{}]*)?\{', tail)
        if not opening:
            continue
        start = endargs + 1 + opening.end() - 1
        if start in emitted:
            continue
        emitted.add(start)
        end = closing(text, start, '{', '}')
        yield cls, name, match.start(), text[match.start():end + 1]


def writes(body, member, constructor=False):
    name = re.escape(member)
    return bool(re.search(r'\b' + name + r'\b(?:\s*\[[^\]]*\]|\s*\.\s*\w+)*\s*=(?!=)', body)
                or re.search(r'\b' + name + r'\s*\.\s*(?:clear|reset|Reset|init|Init|assign|resize|set|Set)\s*\(', body)
                or constructor and re.search(r'\b' + name + r'\s*\(', body))


def array_tail_sites(header, methods):
    """Flag reserved Firaxis array capacity initialized only up to the active ID bound."""
    found = []
    for match in re.finditer(r'Firaxis::Array\s*<[^,;]+,\s*(REALLY_MAX_(?:TEAMS|PLAYERS))\s*>\s*(m_\w+)', header):
        capacity, member = match.groups()
        for method in methods:
            body = method['body']
            for loop in re.finditer(r'for\s*\([^;]+;\s*\w+\s*<\s*(MAX_TEAMS|MAX_PLAYERS)\s*;[^)]+\)\s*\{', body):
                opening = body.index('{', loop.start())
                end = closing(body, opening, '{', '}')
                if writes(body[opening:end], member):
                    found.append(dict(member=member, capacity=capacity, initialized_bound=loop[1],
                                      method=method['name'], file=method['file'],
                                      line=method['line'] + body.count('\n', 0, loop.start())))
    return found


def audit(source, tidy_dir=None):
    core = source / 'CvGameCoreDLL_Expansion2'
    methods, source_hashes = defaultdict(list), {}
    for path in sorted(core.rglob('*')):
        if path.suffix not in ('.cpp', '.h'):
            continue
        rel = path.relative_to(source).as_posix()
        raw = path.read_bytes()
        text = scrub(raw.decode('utf-8-sig', errors='replace'))
        source_hashes[rel] = hashlib.sha256(raw).hexdigest()
        for cls, name, start, body in functions(text):
            methods[cls].append(dict(name=name, file=rel, line=text.count('\n', 0, start) + 1, body=body))
    inventory, classes = [], {}
    for cls, defs in sorted(methods.items()):
        serial = [f for f in defs if f['name'].lower() in ('serialize', 'read', 'write', 'readfrom', 'writeto')]
        if not serial:
            continue
        members = defaultdict(list)
        for func in serial:
            body = func['body']
            # m_ fields in Read/Write are conservative (some may be post-load repair).
            names = set(re.findall(r'\bm_\w+', body))
            names.update(re.findall(r'\bvisitor\s*(?:\.\s*(?:template\s+)?as\s*<[^>]+>)?\s*\(\s*\w+\.(\w+)', body))
            for member in sorted(names):
                members[member].append({k: func[k] for k in ('name', 'file', 'line')})
        startup = [f for f in defs if f['name'] == cls or f['name'].lower() in STARTUP]
        classes[cls] = dict(serialized_members=len(members), startup_methods=[{k: f[k] for k in ('name', 'file', 'line')} for f in startup])
        usages = defaultdict(list)
        for f in defs:
            for n, line in enumerate(f['body'].splitlines()):
                for member in set(re.findall(r'\b\w+\b', line)) & members.keys():
                    usages[member].append(dict(file=f['file'], line=f['line'] + n, method=f['name'], text=line.strip()))
        for member, refs in sorted(members.items()):
            initializers = [{k: f[k] for k in ('name', 'file', 'line')} for f in startup if writes(f['body'], member, f['name'] == cls)]
            inventory.append(dict(owner=cls, member=member, serialization=refs, startup_writes=initializers,
                                  candidate=not bool(initializers), uses=usages[member]))
    diagnostics = {}
    if tidy_dir:
        for log in sorted(tidy_dir.glob('tidy-*.log')):
            for match in re.finditer(r'^(.+?):(\d+):\d+: warning: constructor does not initialize these fields: (.+?) \[cppcoreguidelines-pro-type-member-init\]', log.read_text(errors='replace'), re.M):
                file, line, fields = match.groups()
                rel = posixpath.normpath('CvGameCoreDLL_Expansion2/' + file.replace('\\', '/').split('/CvGameCoreDLL_Expansion2/')[-1])
                owners = [cls for cls, defs in methods.items() if any(f['file'] == rel and f['line'] == int(line) and f['name'] == cls for f in defs)]
                key = (rel, int(line))
                diagnostics[key] = dict(file=rel, line=int(line), owners=owners, fields=fields.split(', '))
    serialized = {(r['owner'], r['member']) for r in inventory}
    tails = []
    for owner in classes:
        header = core / (owner + '.h')
        if header.exists():
            startup = [f for f in methods[owner] if f['name'] == owner or f['name'].lower() in STARTUP]
            tails.extend(dict(site, owner=owner) for site in array_tail_sites(scrub(header.read_text(encoding='utf-8-sig', errors='replace')), startup)
                         if (owner, site['member']) in serialized)
    extra = {}
    for diagnostic in diagnostics.values():
        for owner in diagnostic['owners']:
            if owner not in classes:
                continue
            startup = [f for f in methods[owner] if f['name'] == owner or f['name'].lower() in STARTUP]
            for member in diagnostic['fields']:
                if (owner, member) not in serialized and not any(writes(f['body'], member, f['name'] == owner) for f in startup):
                    extra[owner, member] = dict(owner=owner, member=member, file=diagnostic['file'], line=diagnostic['line'])
    return dict(version=1, source=str(source.resolve()), method='lexical cross-reference; no control-flow or preprocessor proof',
                limits=['Inline functions in anonymous structs and macro-generated code need manual/tidy review.',
                        'A startup write is evidence of a site, not proof it runs before every read.',
                        'Partial-array detection covers Firaxis REALLY_MAX_TEAMS/PLAYERS loops; other bounds require review.',
                        'Default-constructed containers, indirect setters, inherited members and non-m_ stream fields need review.'],
                source_sha256=source_hashes, classes=classes, inventory=inventory,
                member_init_diagnostics=list(diagnostics.values()),
                nonserialized_candidates=list(extra.values()),
                partial_array_candidates=tails,
                candidates=[dict(owner=r['owner'], member=r['member']) for r in inventory if r['candidate']])


def self_check():
    text = scrub('''class Sample { public: Sample(): m_ok(0) {} void reset() { m_reset = 0; }
    template<class V> void Serialize(V& visitor) { visitor(x.m_ok); visitor(x.m_bad); }
    }; // m_bad = 0;
    void Sample::init() { if (true) { m_value = 1; } }
    ''')
    found = list(functions(text))
    assert {f[1] for f in found} == {'Sample', 'reset', 'Serialize', 'init'}, found
    assert writes(found[0][3], 'm_ok', True)
    assert not writes(text, 'm_bad')
    assert writes('m_values[i] = 0;', 'm_values')
    assert not writes('if (m_value == 0) {}', 'm_value')
    assert writes('m_values.clear();', 'm_values')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path)
    p.add_argument('--out', type=Path)
    p.add_argument('--self-check', action='store_true')
    p.add_argument('--tidy-dir', type=Path, help='deduplicate compiler constructor warnings, including nonserialized fields')
    a = p.parse_args()
    self_check()
    if a.self_check:
        print('self-check PASS')
        return
    if not a.source or not a.out:
        p.error('--source and --out are required')
    report = audit(a.source, a.tidy_dir)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(report["classes"])} classes, {len(report["inventory"])} serialized member references, '
          f'{len(report["candidates"])} missing-initializer candidates, '
          f'{len(report["partial_array_candidates"])} reserved-array tails')
    for candidate in report['candidates']:
        print(candidate['owner'] + '::' + candidate['member'])
    for candidate in report['partial_array_candidates']:
        print(candidate['owner'] + '::' + candidate['member'] + ' [partial: ' +
              candidate['initialized_bound'] + ' < ' + candidate['capacity'] + ']')


if __name__ == '__main__':
    main()
