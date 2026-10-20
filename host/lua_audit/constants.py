"""LA1 static audit: the constant and enumeration tables the original Lua reads, against who defines them.

Same input and lexer as CL28 (`audit.load_sources`: the 259 Lua files of the m2Ownership contexts plus the leader-screen
roots, include-closed). A read is `T.K` / `T[*]` on a global `T` (not a local, parameter or loop variable of that file).
Providers, read from source only: VP `CvLuaEnums.cpp` / `CvLuaGameInfo.cpp` (registered on the root by
`civ5core_lua_attach` -> RegisterScriptLibraries, copied to every context as core globals: present in the native session),
the client's constant tables (client/src `constants()`, `menuConstants()`, the `LuaHost::environment` additions), the
original Lua itself (a global assigned in the corpus) and, for `PopupPriority`, the full key/value set the client
contract publishes (client/spec/c7c-popup-data.json). Nothing is run or built.

Part 2 annotates CL28's 65 client-side gaps (stand/evidence/cl28-lua-api-audit.json) and its 3 ambiguous receivers.
"""
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.lua_audit import audit  # noqa: E402
from host.lua_audit.la1_gaps import GAPS, AMBIGUOUS  # noqa: E402

CL28 = ROOT/'stand/evidence/cl28-lua-api-audit.json'
OUT = ROOT/'stand/evidence/la1-constants-audit.json'
CLIENT_FILES = ('client/src/ui.cpp', 'client/src/environment.cpp', 'client/src/lua_host.cpp')
DB_TABLES = {'GameInfoTypes': 'DLL CvLuaGameInfo::pRegisterTypesInfo (GC.GetInfoTypes(): every Type of the loaded DB)',
             'GameInfoActions': 'DLL CvLuaGameInfo::pRegisterActions (GC.getActionInfo(), integer-indexed)',
             'GameDefines': 'DB Defines table (client lua_database GameDefines.lookup; engine GameDefines)'}
KEYWORDS = {'and', 'break', 'do', 'else', 'elseif', 'end', 'false', 'for', 'function', 'if', 'in', 'local', 'nil', 'not',
            'or', 'repeat', 'return', 'then', 'true', 'until', 'while'}
# Exe tables the client must define itself: the public values they mirror (Win32 headers), for the handoff.
PUBLIC_SOURCES = {'Keys': 'WinUser.h VK_* virtual-key codes', 'MouseEvents': 'WinUser.h WM_* mouse messages',
                  'KeyEvents': 'WinUser.h WM_KEYDOWN/WM_KEYUP/WM_SYSKEYDOWN…'}


# ---------------------------------------------------------------- providers
def dll_enums():
    """{table: {key: value-or-symbol}} from CvLuaEnums.cpp EnumStart/RegisterEnum blocks."""
    text = (audit.VP/'Lua/CvLuaEnums.cpp').read_text(encoding='utf-8', errors='replace')
    tables, current = {}, None
    for line in text.splitlines():
        m = re.search(r'EnumStart\(L,\s*"(\w+)"\)', line)
        if m:
            current = tables.setdefault(m[1], {})
            continue
        if 'EnumEnd(L)' in line:
            current = None
            continue
        if current is None:
            continue
        m = re.search(r'RegisterEnum(?:UInt)?\((\w+)\)', line)
        if m:
            current[m[1]] = m[1]
            continue
        m = re.search(r'pRegisterEnum(?:UInt)?\(L,\s*"(\w+)",\s*([^)]+)\)', line)
        if m:
            value = m[2].strip()
            current[m[1]] = int(value) if re.fullmatch(r'-?\d+', value) else value
    return tables


def _condition(lines, at):
    """The enclosing `if (...)` of a line (first line with less indentation that opens an if), else None."""
    indent = len(lines[at]) - len(lines[at].lstrip())
    for i in range(at-1, max(-1, at-40), -1):
        s = lines[i]
        if s.strip() and len(s) - len(s.lstrip()) < indent:
            m = re.match(r'\s*if \((.*)\)\s*\{', s)
            return m[1] if m else None
    return None


def client_constants(files=CLIENT_FILES, root=ROOT):
    """{table: {key: {value, site, condition}}} from the client's constant builders: `x["T"]["K"] = v`,
    `x["T"] = parseJson("{...}")` and `x["T"][P + names[i]] = vals[i] | N + i | i` loops."""
    found = defaultdict(dict)
    for rel in files:
        text = (root/rel).read_text(encoding='utf-8', errors='replace')
        lines = text.splitlines()
        arrays, defs = {}, defaultdict(list)  # name arrays are reused per function: the last one above the loop wins
        for m in re.finditer(r'(?:const char \*|int )(\w+)\[\]\s*=\s*\{([^}]*)\}', text):
            body = m[2]
            defs[text.count('\n', 0, m.start())].append(
                (m[1], re.findall(r'"(\w*)"', body) or [int(x) for x in re.findall(r'-?\d+', body)]))
        for no, line in enumerate(lines):
            for name, values in defs.get(no, ()):
                arrays[name] = values
            site = f'{rel}:{no+1}'
            cond = _condition(lines, no)
            m = re.search(r'\w+\["(\w+)"\]\s*=\s*parseJson\("(.*)"\);', line)
            if m:
                for k, v in json.loads(m[2].replace('\\"', '"')).items():
                    found[m[1]][k] = dict(value=v, site=site, condition=cond)
                continue
            m = re.search(r'\w+\["(\w+)"\]\["(\w+)"\]\s*=\s*(.+?);', line)
            if m:
                v = m[3].strip()
                alias = re.fullmatch(r'\w+\["(\w+)"\]\["(\w+)"\]', v)
                value = int(v) if re.fullmatch(r'-?\d+', v) else found[alias[1]].get(alias[2], {}).get('value') if alias else v
                found[m[1]][m[2]] = dict(value=value, site=site, condition=cond)
                continue
            m = re.search(r'\w+\["(\w+)"\]\[(?:std::string\("(\w*)"\)\s*\+\s*)?(\w+)\[i\]\]\s*=\s*(.+?);', line)
            if m:
                names, v = arrays.get(m[3], []), m[4].strip()
                for i, key in enumerate(names):
                    off = re.fullmatch(r'(\d+)\s*\+\s*i', v)
                    vals = re.fullmatch(r'(\w+)\[i\]', v)
                    value = i if v == 'i' else int(off[1])+i if off else arrays.get(vals[1], [None]*len(names))[i] if vals else v
                    found[m[1]][(m[2] or '')+key] = dict(value=value, site=site, condition=cond)
    return dict(found)


def popup_priority_contract():
    rows = json.loads((audit.SPEC/'c7c-popup-data.json').read_text(encoding='utf-8'))['priorities']
    return {r['name']: r['value'] for r in rows}


# ---------------------------------------------------------------- Lua side
def file_locals(tokens):
    """(names, aliases): names a file declares itself (`local a, b`, `local function f`, parameters, `for` variables),
    and the locals bound to a bare global (`local PopupPriority = PopupPriority`, `local P = PopupPriority`)."""
    names, aliases = set(), {}
    for i, t in enumerate(tokens):
        v = t.value
        if v == 'local' or v == 'for':
            j, declared = i+1, []
            if j < len(tokens) and tokens[j].value == 'function':
                j += 1
            while j < len(tokens) and tokens[j].kind == 'id' and tokens[j].value not in KEYWORDS:
                declared.append(tokens[j].value)
                if j+1 < len(tokens) and tokens[j+1].value == ',':
                    j += 2
                else:
                    break
            names.update(declared)
            if v == 'local' and j+2 < len(tokens) and tokens[j+1].value == '=':
                k, n = j+2, 0
                while k < len(tokens) and n < len(declared):
                    nxt = tokens[k+1].value if k+1 < len(tokens) else ''
                    if tokens[k].kind == 'id' and tokens[k].value not in KEYWORDS and nxt not in ('.', ':', '[', '(', '{'):
                        aliases[declared[n]] = tokens[k].value
                    if nxt != ',':
                        break
                    k, n = k+2, n+1
        elif v == 'function':
            j = i+1
            while j < len(tokens) and tokens[j].value != '(':
                j += 1
            k = j+1
            while k < len(tokens) and tokens[k].value != ')':
                if tokens[k].kind == 'id':
                    names.add(tokens[k].value)
                k += 1
    return names, aliases


def lua_globals(sources):
    """{name: [file:line]} for globals the corpus assigns (`X = ...` with X not a local of that file)."""
    found = defaultdict(list)
    for path, src in sources.items():
        ts = src.get('tokens', [])
        loc = src['locals']
        for i, t in enumerate(ts[:-1]):
            if t.kind != 'id' or ts[i+1].value != '=' or t.value in loc:
                continue
            if i and ts[i-1].value in ('.', ':', 'local', ','):
                continue
            found[t.value].append(f'{path}:{t.line}')
    return found


def _use(ts, ref):
    """How a site uses the value: compare (a nil compares false silently), argument (passed on: a nil reaches the
    callee), index (`t[K]`), other (assignment, arithmetic, concatenation)."""
    before = ts[ref['start']-1].value if ref['start'] else ''
    after = ts[ref['end']].value if ref['end'] < len(ts) else ''
    if before in ('==', '~=') or after in ('==', '~='):
        return 'compare'
    if before == '[' and after == ']':
        return 'index'
    if before in ('(', ',') and after in (')', ','):
        return 'argument'
    return 'other'


def reads(sources, tables):
    """{(table, key | '[*]' | '(iterated)'): {(file, line, use)}} for global constant-table references; use is
    compare | argument | index | other | write."""
    sites = defaultdict(set)
    for path, src in sources.items():
        ts = src.get('tokens', [])
        for ref in src.get('refs', []):
            m = re.match(r'^(\w+)(?:\.(\w+)|(\[\*\]))', ref['name'])
            table = m and src['aliases'].get(m[1], None if m[1] in src['locals'] else m[1])
            if not table or table not in tables:
                continue
            key = m[2] or '[*]'
            end = ref['end']
            write = ref['name'] == m[0] and not ref['call'] and end < len(ts) and ts[end].value == '='
            sites[(table, key)].add((path, ref['line'], 'write' if write else _use(ts, ref)))
        for i, t in enumerate(ts[:-3]):  # pairs(T) / ipairs(T): the whole table is iterated
            name = ts[i+2].value
            table = src['aliases'].get(name, None if name in src['locals'] else name)
            if t.value in ('pairs', 'ipairs') and ts[i+1].value == '(' and table in tables and ts[i+3].value == ')':
                sites[(table, '(iterated)')].add((path, t.line, 'iterate'))
    return sites


def context_methods(sources):
    """ContextPtr methods the corpus calls, against the exe surface (LuaContext/ControlBase rows) and client literals."""
    calls = defaultdict(set)
    for path, src in sources.items():
        for ref in src.get('refs', []):
            m = re.match(r'^ContextPtr[:.](\w+)$', ref['name'])
            if m and ref['call']:
                calls[m[1]].add(f'{path}:{ref["line"]}')
    literals = set()
    for path in (ROOT/'client/src').glob('*.cpp'):
        literals |= set(re.findall(r'"(\w+)"', path.read_text(encoding='utf-8', errors='replace')))
    surface = defaultdict(set)
    s = json.loads((audit.SPEC/'m2-ui-surface.json').read_text(encoding='utf-8'))
    for part in s['parts']['native_entries']:
        for row in json.loads((audit.SPEC/part['path']).read_text(encoding='utf-8'))['rows']:
            surface[row['name']].add(row['receiver_or_namespace'])
    return [dict(method=m, sites=len(v), exe=sorted(surface.get(m, ())), status='есть' if m in literals else 'нет',
                 example=sorted(v)[0]) for m, v in sorted(calls.items(), key=lambda kv: -len(kv[1]))]


# ---------------------------------------------------------------- windows (CL28 map, same closure rule)
def closures(windows, sources):
    """{context: (own files, closure files)} by CL28's rule (GenericPopup's own Popup.lua includes are separate windows)."""
    out = {}
    for w in windows:
        own, closure, todo = w['lua'], [], list(w['lua'])
        while todo:
            s = todo.pop()
            if s in closure or s not in sources:
                continue
            closure.append(s)
            inc = sources[s].get('includes', [])
            todo += inc if s in own and not w['context'].endswith('/GenericPopup') else [i for i in inc if not i.endswith('Popup.lua')]
        out[w['context']] = (set(own), set(closure))
    return out


# ---------------------------------------------------------------- classification
DB = Path.home()/"Documents/My Games/Sid Meier's Civilization 5/cache/Civ5DebugDatabase.db"
# DLL tables CvLuaEnums fills from the database (RegisterDynamicEnums / the Notifications loop): (DB table, name column).
DYNAMIC = {'NotificationTypes': ('Notifications', 'NotificationType'), 'MissionTypes': ('Missions', 'Type')}
# Keys the original Lua reads that its own exe table most likely lacks too (spelling differs from a sibling key).
SUSPECT = {('Keys', 'VS_OEM_MINUS'): 'typo of VK_OEM_MINUS (DebugMenu, debug build only)',
           ('Mouse', 'eLclick'): 'case typo of Mouse.eLClick (CommonBehaviors include); nil in the original too unless the exe has it'}


def db_keys(path=DB):
    """{table: set(keys)} for the DB-built tables from the owner's last VP database (read-only, immutable), else None."""
    import sqlite3
    if not path.exists():
        return None
    con = sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True)
    try:
        keys = {t: {r[0] for r in con.execute(f'SELECT {col} FROM {tbl}')} for t, (tbl, col) in DYNAMIC.items()}
        types = set()
        for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            if any(c[1] == 'Type' for c in con.execute(f'PRAGMA table_info("{name}")')):
                types |= {r[0] for r in con.execute(f'SELECT Type FROM "{name}"') if isinstance(r[0], str)}
        keys['GameInfoTypes'] = types
        keys['GameDefines'] = {r[0] for r in con.execute('SELECT Name FROM Defines')}
        for extra in ('PostDefines',):
            if con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (extra,)).fetchone():
                keys['GameDefines'] |= {r[0] for r in con.execute(f'SELECT Name FROM {extra}')}
        return keys
    finally:
        con.close()


def key_status(table, key, dll, client, lua_defined, contract, db):
    """(status, provider, owner). Statuses: есть | строится из БД | Lua | нет (ключ) | нет (таблица).
    owner of a nil: client (the exe table the client stands in for lacks it) or original (the same DLL/DB/exe leaves it
    nil in the original game too)."""
    whole = key in ('[*]', '(iterated)')
    if table in DB_TABLES or table in DYNAMIC:
        provider = DB_TABLES.get(table) or 'DLL CvLuaEnums.cpp from DB %s.%s' % DYNAMIC[table]
        if whole or db is None or table not in db:
            return 'строится из БД', provider + ('' if whole else '; key vs DB NOT_CHECKED'), None
        if key in db[table] or (table == 'MissionTypes' and key in dll.get(table, {})):
            return 'строится из БД', provider, None
        return 'нет (ключ)', provider+': not in the DB', 'original'
    if table in dll:  # core globals are copied after the client's constants: the DLL table wins
        if whole or key in dll[table]:
            return 'есть', 'DLL CvLuaEnums.cpp', None
        return 'нет (ключ)', 'DLL table without this key', 'original'
    if table in client:
        if whole:
            return 'есть', 'client '+next(iter(client[table].values()))['site'], None
        row = client[table].get(key)
        if row:
            return 'есть', 'client '+row['site']+(' if ('+row['condition']+')' if row['condition'] else ''), None
        if (table, key) in SUSPECT:
            return 'нет (ключ)', SUSPECT[(table, key)], 'original'
        if table == 'PopupPriority':
            if key in contract:
                return 'нет (ключ)', 'client lacks it; c7c-popup-data.json value %d' % contract[key], 'client'
            return 'нет (ключ)', 'not in the c7c-popup-data.json enumeration: nil in the original too', 'original'
        return 'нет (ключ)', 'client table without this key (exe table: '+PUBLIC_SOURCES.get(table, 'value from the exe contract')+')', 'client'
    if table in lua_defined:
        return 'Lua', 'original Lua global: '+lua_defined[table][0], None
    return 'нет (таблица)', 'exe table no provider defines: indexing nil raises at the site', 'client'


def candidate_tables(sources, dll, client, lua_defined):
    """Constant tables: DLL enums, client tables, DB tables, PopupPriority, and every other global the corpus only
    indexes with keys (never calls), is not an API namespace, and does not define itself."""
    surface = set()
    s = json.loads((audit.SPEC/'m2-ui-surface.json').read_text(encoding='utf-8'))
    for part in s['parts']['native_entries']:
        for row in json.loads((audit.SPEC/part['path']).read_text(encoding='utf-8'))['rows']:
            surface.add(row['receiver_or_namespace'])
            if row['receiver_or_namespace'] == 'Globals':
                surface.add(row['name'])
    namespaces = surface | set(audit.GLOBAL) | {'Controls', 'ContextPtr', 'Players', 'Teams', 'MapModData', 'Path',
                                                'TTManager', 'LuaTypes', 'Player', 'Team', 'IncludeFileList', 'Threads',
                                                'StateName', 'GameCore', 'ArtInfo', 'Matchmaking', 'Steam'}
    called, indexed = set(), defaultdict(int)
    for src in sources.values():
        for ref in src.get('refs', []):
            m = re.match(r'^(\w+)[.:\[]', ref['name'])
            if not m or m[1] in src['locals']:
                continue
            if ref['call'] and ref['name'].count('.') + ref['name'].count(':') == 1 and '[' not in ref['name']:
                called.add(m[1])
            indexed[m[1]] += 1
    known = set(dll) | set(client) | set(DB_TABLES) | {'PopupPriority'}
    other = {t for t in indexed if t not in namespaces and t not in called and t not in KEYWORDS and t not in lua_defined
             and t[0].isupper()}
    known -= {'GameInfo'}  # GameInfo is a DB accessor namespace (CL28 rows), not a constant table
    return known | other


def main(write=True):
    contexts = json.loads((audit.SPEC/'m2-contexts.json').read_text(encoding='utf-8'))['contexts']
    aliases = json.loads((audit.SPEC/'c5e-diplo.json').read_text(encoding='utf-8'))['aliases']
    sources, _ = audit.load_sources(contexts + [dict(route='LeaderHeadRoot/'+a, lua=[aliases[a]]) for a in audit.DIPLOMACY])
    for src in sources.values():
        src['locals'], src['aliases'] = file_locals(src.get('tokens', []))
    dll, client, contract, db = dll_enums(), client_constants(), popup_priority_contract(), db_keys()
    lua_defined = lua_globals(sources)
    tables = candidate_tables(sources, dll, client, lua_defined)
    sites = reads(sources, tables)
    cl28 = json.loads(CL28.read_text(encoding='utf-8'))
    wins = cl28['windows']
    clos = closures(wins, sources)
    files = sorted(sources)
    fid = {p: i for i, p in enumerate(files)}

    rows, by_table = [], defaultdict(list)
    for (table, key), s in sorted(sites.items()):
        status, provider, owner = key_status(table, key, dll, client, lua_defined, contract, db)
        writes = sorted({f'{p}:{l}' for p, l, use in s if use == 'write'})
        if writes and status.startswith('нет'):  # the original Lua stores the key itself (InfoCornerID.GP, ...)
            status, provider, owner = 'Lua', 'original Lua writes it: '+writes[0], None
        per = defaultdict(set)
        for path, line, use in s:
            per[fid[path]].add(line)
        row = dict(table=table, key=key, status=status, provider=provider, nil_owner=owner,
                   uses=sorted({use for _, _, use in s}), writes=writes,
                   sites={str(k): sorted(v) for k, v in sorted(per.items())},
                   windows=sorted({w['context'] for w in wins for path, _, _ in s if path in clos[w['context']][1]}))
        rows.append(row)
        by_table[table].append(row)

    table_rows = []
    for table, rs in sorted(by_table.items()):
        prov = 'DB' if table in DB_TABLES else 'DLL (from DB)' if table in DYNAMIC else 'DLL' if table in dll else \
            'client' if table in client else 'Lua' if table in lua_defined else 'none (exe table)'
        counts = defaultdict(int)
        for r in rs:
            counts[r['status']] += 1
        table_rows.append(dict(table=table, provider=prov, keys_read=len(rs), by_status=dict(counts),
                               nil_client=[r['key'] for r in rs if r['nil_owner'] == 'client'],
                               nil_original=[r['key'] for r in rs if r['nil_owner'] == 'original'],
                               client_keys=len(client.get(table, {})), dll_keys=len(dll.get(table, {})),
                               contract_keys=len(contract) if table == 'PopupPriority' else None))

    window_nil = []
    for w in wins:
        own, closure = clos[w['context']]
        hits = {'own': defaultdict(set), 'includes': defaultdict(set), 'original': defaultdict(set)}
        for r in rows:
            if not r['nil_owner']:
                continue
            for path, line, use in sites[(r['table'], r['key'])]:
                if path in closure:
                    part = 'original' if r['nil_owner'] == 'original' else 'own' if path in own else 'includes'
                    hits[part][r['table']+'.'+r['key']].add(f'{path.rsplit("/", 1)[1]}:{line} {use}')
        if any(hits.values()):
            window_nil.append(dict(context=w['context'], priority=w['priority'], blocking=w['blocking'],
                                   own={k: sorted(v) for k, v in sorted(hits['own'].items())},
                                   includes={k: sorted(v)[:4] for k, v in sorted(hits['includes'].items()) if k not in hits['own']},
                                   original_nil=sorted(hits['original'])))
    order = {'blocking': 0, 'informational': 1}
    window_nil.sort(key=lambda w: (order.get(w['priority'], 2), not w['own'], -len(w['own']), w['context']))

    nil_rows = [r for r in rows if r['nil_owner'] == 'client']
    blocking = [w for w in window_nil if w['priority'] == 'blocking' and (w['own'] or w['includes'])]
    blocking_nil = {k for w in blocking for k in list(w['own']) + list(w['includes'])}
    holes, ambiguous = gaps_part(cl28, sources, clos, wins)
    summary = dict(lua_files=sum(1 for s in sources.values() if not s.get('missing')), tables=len(table_rows),
                   keys_read=len(rows), sites=sum(len(v) for v in sites.values()),
                   by_status={st: sum(1 for r in rows if r['status'] == st) for st in sorted({r['status'] for r in rows})},
                   nil=len(nil_rows), nil_in_blocking=len(blocking_nil), nil_in_blocking_names=sorted(blocking_nil),
                   nil_as_original=sum(1 for r in rows if r['nil_owner'] == 'original'),
                   nil_tables=sorted({r['table'] for r in nil_rows if r['status'] == 'нет (таблица)'}),
                   windows_with_nil=sum(1 for w in window_nil if w['own'] or w['includes']),
                   blocking_windows_with_nil=len(blocking),
                   db=dict(path=str(DB), checked=db is not None, sha256=audit.sha(DB.read_bytes()) if db is not None else None),
                   client_gaps=len(holes), client_gaps_annotated=sum(1 for h in holes if h['action'] != 'NOT ANNOTATED'),
                   ambiguous=len(ambiguous), ambiguous_resolved=sum(1 for a in ambiguous if a['resolved']))
    result = dict(schema='LA1-constants-audit-1', scope=__doc__.strip().split('\n\n')[0],
                  inputs=dict(cl28=str(CL28.relative_to(ROOT)), vp_enums='vp-src/CvGameCoreDLL_Expansion2/Lua/CvLuaEnums.cpp',
                              client=list(CLIENT_FILES), popup_contract='client/spec/c7c-popup-data.json'),
                  summary=summary, tables=table_rows, windows=window_nil,
                  popup_priority=dict(contract=contract, client={k: v['value'] for k, v in client.get('PopupPriority', {}).items()},
                                      value_mismatches={k: [v['value'], contract[k]] for k, v in client.get('PopupPriority', {}).items()
                                                        if k in contract and v['value'] != contract[k]}),
                  context_methods=context_methods(sources), rows=rows, client_gaps=holes, ambiguous=ambiguous,
                  files=[dict(path=p, sha256=sources[p].get('sha256')) for p in files])
    if write:
        OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    return result


# ---------------------------------------------------------------- part 2: CL28 client gaps and ambiguous receivers


def gaps_part(cl28, sources, clos, wins):
    files = cl28['files']
    holes = []
    for r in cl28['rows']:
        if r['status'] == 'есть' or audit.owner(r['name'], r['status']) != 'client':
            continue
        paths = [files[int(k)]['path'] for k in r['sites']]
        contexts = sorted({c for p in paths for c in sources.get(p, {}).get('contexts', ())})
        own = sorted({w['context'] for w in wins for p in paths if p in clos[w['context']][0]})
        inc = sorted({w['context'] for w in wins for p in paths if p in clos[w['context']][1]} - set(own))
        blocking = {w['context'] for w in wins if w['priority'] == 'blocking'}
        note = GAPS.get(r['name'])
        holes.append(dict(name=r['name'],
                          sites=[f'{files[int(k)]["path"]}:{",".join(map(str, v))}' for k, v in r['sites'].items()],
                          contexts=contexts, windows_own=own, windows_via_includes=inc,
                          blocking='own' if blocking & set(own) else 'include' if blocking & set(inc) else None,
                          **(note or dict(where='', effect='', action='NOT ANNOTATED', kind=''))))
    rank = {'own': 0, 'include': 1, None: 2}
    scope = {'партия': 0, 'вне партии': 1, 'отладка': 2}
    holes.sort(key=lambda h: (rank[h['blocking']], scope.get(h['scope'], 3), h['kind'], h['name']))
    ambiguous = []
    for r in cl28['rows']:
        if 'ambiguous' in r['resolution'] and r['status'] == 'нет':
            ambiguous.append(dict(name=r['name'], **AMBIGUOUS.get(r['name'], dict(resolved=False, receiver=None, reason='NOT ANNOTATED'))))
    return holes, ambiguous


if __name__ == '__main__':
    r = main()
    print(json.dumps(r['summary'], ensure_ascii=False, indent=1))
    print('bytes', OUT.stat().st_size)
