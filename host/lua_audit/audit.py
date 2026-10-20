"""CL28 static audit: every engine-API call of the original Lua UI the client loads, against the providers.

Read only: the client's context table (client/spec/m2-contexts.json, the m2Ownership inputs), the installed game/VP
mods, VP's open Lua registrations, host/core and client/src. Nothing is run or built. Method follows CL10
(host/cl10_probe/audit.py): the client's Lua lexer, include closure, cached aliases, receiver hints.

Status of a name is for the window the engine delivers popups in (the returned mandatory choice outside an answer,
`cl15ChoiceIdle`); `idle` says whether the name works with no pending decision (VP natives are then unwrapped).
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'client/tools'))
from ui_catalog import lex, pairs_for, chains  # noqa: E402

GAME = Path("Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V")
MODS = Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS"
VP = ROOT.with_name('civ5')/'vp-src/CvGameCoreDLL_Expansion2'
SPEC = ROOT/'client/spec'
OUT = ROOT/'stand/evidence/cl28-lua-api-audit.json'
NATIVE = ('Game', 'Player', 'Team', 'City', 'Unit', 'Plot', 'Map', 'League', 'Deal', 'TeamTech', 'Area')
GLOBAL = ('Game', 'Map', 'UI', 'UIManager', 'Network', 'Locale', 'PreGame', 'Events', 'LuaEvents', 'GameEvents',
          'GameInfo', 'GameInfoTypes', 'GameDefines', 'Modding')
STATUSES = ['есть', 'частично (аргументы)', 'частично (окно)', 'нет']
HINTS = [('teamtech', 'TeamTech'), ('techs', 'TeamTech'), ('city', 'City'), ('cities', 'City'), ('team', 'Team'),
         ('deal', 'Deal'), ('league', 'League'), ('unit', 'Unit'), ('plot', 'Plot'), ('area', 'Area'),
         ('player', 'Player'), ('owner', 'Player')]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def physical(name):
    prefix, rest = name.split('/', 1)
    return (GAME if prefix == 'game' else MODS)/rest


# ---------------------------------------------------------------- providers
def vp_registry():
    """VP's Lua registrations: Method(Name) per CvLua<Kind>.cpp."""
    reg = defaultdict(set)
    for kind in NATIVE:
        text = (VP/'Lua'/f'CvLua{kind}.cpp').read_text(encoding='utf-8', errors='replace')
        for name in re.findall(r'\bMethod\((\w+)\)', text):
            reg[name].add(kind)
    return reg


def core_lists():
    """host/core: the window allow-lists (Cl8ReadList rows), argument-checked/answer/cache names, installed UI etc."""
    lists, checked, installed = defaultdict(set), defaultdict(set), defaultdict(set)
    literals = []
    for path in sorted((ROOT/'host/core').glob('*.cpp')):
        text = path.read_text(encoding='utf-8')
        # Cl8ReadList arrays: {"Type"," names "} rows, names may be split over literals and comments.
        for array in re.finditer(r'(?:Cl8ReadList\s+(\w+)\[\]\s*=|Cl8ReadList\s+(extra)\[\]\s*=)\s*\{(.*?)\n\s*\};', text, re.S):
            label = array[1] or 'cl8HookRead.extra'
            body = re.sub(r'//[^\n]*', '', array[3])
            for row in re.finditer(r'\{"(\w+)"\s*,((?:\s*"[^"]*")+)\s*\}', body):
                for name in ''.join(re.findall(r'"([^"]*)"', row[2])).split():
                    lists[row[1]+'.'+name].add(label)
        # strcmp-checked names, labelled by the enclosing function; a name belongs to the last type test before it
        # (multi-line `type=="Player" && (!strcmp(name,"A") || ...` expressions included).
        for body in re.split(r'\n(?=(?:bool|int|void|static bool)\s+\w+\()', text):
            head = re.match(r'(?:bool|int|void|static bool)\s+(\w+)\(', body)
            func, kinds, named = head[1] if head else None, [], False
            for m in re.finditer(r'strcmp\(type,"(\w+)"\)|type=="(\w+)"|strcmp\(name,"(\w+)"\)', body):
                if m[3]:
                    for kind in kinds:
                        checked[kind+'.'+m[3]].add(func)
                    named = True
                else:  # `(type A || type B) && name` tests both types
                    kinds = ([] if named else kinds) + [m[1] or m[2]]
                    named = False
            if func == 'cl9UiCall':  # names the window wrapper passes by its own rule (stage, leave, reply window)
                for n in re.findall(r'strcmp\(name,"(\w+)"\)', body):
                    lists['UI.'+n].add('cl9UiCall rule')
            if func == 'cl9InstallChoices':  # installed after the cl9UiCall wrap loop: not wrapped in the window
                for n in re.findall(r'uiMethod\(L,"(\w+)"', body):
                    lists['UI.'+n].add('cl9InstallChoices (installed after the wrap)')
        # Installed functions: uiMethod(L,"X") on UI (Modding for the mod query); other literals (name arrays,
        # setfield keys) are attributed to the table whose exe entry has that name.
        for m in re.finditer(r'pregameMethod\(L,\s*"(\w+)"', text):
            installed['PreGame.'+m[1]].add(path.name)
        for m in re.finditer(r'uiMethod\(L,\s*"(\w+)"', text):
            installed[('Modding.' if m[1] == 'AnyActivatedModsContainPropertyValue' else 'UI.')+m[1]].add(path.name)
        for arr in re.findall(r'(?:const char\*|static const char\* const)\s+\w+\[\]\s*=\s*\{([^}]*)\}', text):
            literals.append((path.name, re.findall(r'"(\w+)"', arr)))
        literals.append((path.name, re.findall(r'lua_setfield\(L,\s*-2,\s*"(\w+)"\)', text)))
        literals.append((path.name, [x for pair in re.findall(r'\?"(\w+)":"(\w+)"', text) for x in pair]))
        m = re.search(r'cl9UiNames="([^"]*)"', text)
        if m:
            for n in m[1].split():
                lists['UI.'+n].add('cl9UiNames')
    surface = exe_surface()
    for file, names in literals:
        for n in names:
            for table in ('UI', 'Locale', 'Network', 'PreGame', 'Modding'):
                if table+'.'+n in surface:
                    installed[table+'.'+n].add(file)
    return lists, checked, installed


def client_names():
    """Names the client implements: "NS.Name" literals in client/src and its command maps, plus the bare method names
    of its PreGame (pregame.cpp) and Locale (locale*/unicode*.cpp) dispatchers. A literal is evidence of a handler,
    not of its argument coverage."""
    found = defaultdict(set)
    files = list((ROOT/'client/src').glob('*.cpp')) + list((ROOT/'client/src').glob('*.h')) + \
        list(SPEC.glob('*command-map.json'))
    for path in files:
        text = path.read_text(encoding='utf-8', errors='replace')
        for ns, n in re.findall(r'"(UI|UIManager|Network|Locale|PreGame|Events|LuaEvents|GameEvents|Modding)\.(\w+)', text):
            found[ns+'.'+n].add(path.name)
        table = 'PreGame' if 'pregame' in path.name else 'Locale' if re.search('locale|unicode', path.name) else None
        if table:
            for n in re.findall(r'[|"](\w+)(?=[|"])', text):
                found[table+'.'+n].add(path.name)
    return found


def exe_surface():
    surf = json.loads((SPEC/'m2-ui-surface.json').read_text(encoding='utf-8'))
    names = set()
    for part in surf['parts']['native_entries']:
        for row in json.loads((SPEC/part['path']).read_text(encoding='utf-8'))['rows']:
            names.add(row['id'].replace('Globals.', ''))
    return names


# ---------------------------------------------------------------- sources
def includes_map():
    """request -> list of opened sources (C4j winners, C7c selections, C4l all-match patterns such as PopupsGeneric)."""
    vfs = json.loads((SPEC/'vfs-winners.json').read_text(encoding='utf-8'))
    found = {r['request']: [r['winner'].get('opened_source', r['winner'])['path']]
             for r in vfs['include_requests'] if r.get('winner')}
    for window in json.loads((SPEC/'c7c-windows.json').read_text(encoding='utf-8'))['windows']:
        for entry in window['source']['includes']:
            if len(entry['selected']) == 1:
                found.setdefault(entry['request'], [entry['selected'][0]['opened_source']['path']])
    for r in json.loads((SPEC/'c4l-include-index.json').read_text(encoding='utf-8'))['requests']:
        if r['all'] and r.get('ordinary'):
            found[r['pattern']] = list(dict.fromkeys(x['opened_source']['path'] for x in r['ordinary']))
    return found


def lua_index():
    """Fallback for includes the specs do not resolve: basename, mods before DLC before base Assets."""
    index = {}
    roots = [('mods', MODS, p) for p in ('(3a) VP - EUI Compatibility Files', '(2) Vox Populi', '(1) Community Patch',
                                         '(4a) Squads for VP', 'InfoAddict (v 22)', 'Ingame Editor (v 39)')]
    roots += [('game', GAME, p) for p in ('Assets/DLC/Expansion2', 'Assets/DLC/UI_bc1', 'Assets/DLC/Expansion', 'Assets')]
    for prefix, base, sub in roots:
        for path in sorted((base/sub).rglob('*.lua')):
            index.setdefault(path.stem.lower(), prefix+'/'+path.relative_to(base).as_posix())
    return index


def load_sources(contexts):
    inc, fallback = includes_map(), lua_index()
    sources, edges, pending = {}, [], []
    for c in contexts:
        pending += [(p, c['route']) for p in c['lua']]
    while pending:
        name, ctx = pending.pop(0)
        if name in sources:
            sources[name]['contexts'].add(ctx)
            continue
        path = physical(name)
        if not path.exists():
            sources[name] = dict(path=name, missing=True, contexts={ctx}, refs=[], tokens=[])
            continue
        data = path.read_bytes()
        tokens = lex(data.decode('utf-8-sig', errors='replace').replace('\r\n', '\n'))
        refs = chains(tokens, pairs_for(tokens))
        src = sources[name] = dict(path=name, sha256=sha(data), bytes=len(data), contexts={ctx}, refs=refs,
                                   tokens=tokens, includes=[])
        for ref in refs:
            if not (ref['call'] and ref['name'] == 'include' and ref['args']):
                continue
            a, b = ref['args'][0]
            if b != a+1 or tokens[a].kind != 'string':
                edges.append(dict(source=name, line=ref['line'], request=None, target=None, how='dynamic'))
                continue
            req = tokens[a].value
            stem = re.sub(r'\.lua$', '', req.replace('\\', '/').split('/')[-1], flags=re.I)
            targets, how = (inc[req], 'spec') if req in inc else ([fallback[stem.lower()]] if stem.lower() in fallback else [], 'basename')
            edges.append(dict(source=name, line=ref['line'], request=req, target=targets or None,
                              how=how if targets else 'unresolved'))
            for target in targets:
                src['includes'].append(target)
                pending.append((target, ctx))
    return sources, edges


# ---------------------------------------------------------------- calls
def resolve(ref_name, registry):
    """(kind, method, resolution) for an engine-API reference, else None."""
    name = re.sub(r'\(\)', '', ref_name)
    m = re.match(r'^(Players|Teams)\[\*\]:(\w+)$', name)
    if m:
        return ('Player' if m[1] == 'Players' else 'Team'), m[2], 'direct'
    m = re.match(r'^(Events|LuaEvents|GameEvents)\.(\w+)(?:\.(\w+))?$', name)
    if m:
        return m[1], m[2], 'event'+('.'+m[3] if m[3] else '')
    m = re.match(r'^(GameInfo|GameInfoTypes|GameDefines)\.(\w+)', name)
    if m:
        return m[1], m[2], 'data'
    m = re.match(r'^(%s)\.(\w+)$' % '|'.join(GLOBAL), name)
    if m:
        return m[1], m[2], 'direct'
    if ':' not in name:
        return None
    receiver, method = name.rsplit(':', 1)
    candidates = registry.get(method)
    if not candidates:
        return None
    low = receiver.lower()
    hinted = next((k for token, k in HINTS if token in low and k in candidates), None)
    if hinted:
        return hinted, method, 'receiver hint'
    if len(candidates) == 1:
        return next(iter(candidates)), method, 'single registration'
    return '|'.join(sorted(candidates)), method, 'ambiguous'


def collect(sources, registry):
    sites = defaultdict(set)
    for src in sources.values():
        ts, alias = src['tokens'], defaultdict(set)
        for ref in src['refs']:  # local x = Game.Foo / Players[i] cached references (CL10 rule)
            i = ref['start']
            if not ref['call'] and i >= 2 and ts[i-1].value == '=' and ts[i-2].kind == 'id':
                r = resolve(ref['name'], registry)
                if r and r[2] in ('direct',):
                    alias[ts[i-2].value].add(r[0]+'.'+r[1])
        for ref in src['refs']:
            names = alias.get(ref['name'])
            if names and ref['call']:
                for n in names:
                    sites[n].add((src['path'], ref['line'], 'alias'))
                continue
            r = resolve(ref['name'], registry)
            # a bare function reference (presence check, alias source) is not a call site; data/event refs are
            if not r or (not ref['call'] and r[2] not in ('data',) and not r[2].startswith('event')):
                continue
            kind, method, how = r
            if how.startswith('event'):
                op = how.split('.', 1)[1] if '.' in how else ('call' if ref['call'] else 'ref')
                sites[kind+'.'+method].add((src['path'], ref['line'], 'event '+op))
                continue
            sites[kind+'.'+method].add((src['path'], ref['line'], how))
    return sites


def classify(name, registry, lists, checked, installed, client, surface):
    kind, method = name.split('.', 1)
    if kind in ('GameInfo', 'GameInfoTypes', 'GameDefines'):
        return dict(status='есть', provider='client database (lua_database/m2_bridge)', idle=True)
    if kind in ('Events', 'LuaEvents', 'GameEvents'):
        if kind == 'LuaEvents':
            return dict(status='есть', provider='client LuaEvents (any name)', idle=True)
        if kind == 'GameEvents':
            return dict(status='есть', provider='engine GameEvents (lua_bridge_gameevents.cpp, native hooks)', idle=True)
        ok = name in surface
        return dict(status='есть' if ok else 'нет', provider='exe event surface (client signal)' if ok else
                    'not in the exe Events surface: eventIndex returns nil', idle=ok)
    kinds = kind.split('|')
    if all(k in NATIVE for k in kinds):
        rows = [_native(k+'.'+method, registry, lists, checked) for k in kinds]
        best = min(rows, key=lambda r: STATUSES.index(r['status']))
        if len(kinds) > 1:
            best = dict(best, provider='ambiguous receiver: '+'; '.join(k+': '+r['status'] for k, r in zip(kinds, rows)))
        return best
    # UI / UIManager / Network / Locale / PreGame / Modding
    core = sorted(installed.get(name, ()))
    cli = sorted(client.get(name, ()))
    in_exe = name in surface
    if kind == 'UI':
        window = name in lists
        if core or cli:
            return dict(status='есть' if window or kind != 'UI' else 'частично (окно)',
                        provider=('core '+','.join(core) if core else 'client '+','.join(cli[:3])) +
                        ('' if window else '; outside cl9UiNames: refused in the returned choice (cl9UiCall)'), idle=True)
        return dict(status='нет', provider='exe entry without a client/core provider' if in_exe else 'not an exe UI entry', idle=False)
    if kind == 'Network':
        if core:
            return dict(status='есть', provider='core choice answer route '+','.join(core), idle=True)
        if cli:
            return dict(status='частично (окно)', provider='client '+','.join(cli[:3])+'; cl9OtherNetwork refuses it in the returned choice', idle=True)
        return dict(status='нет', provider='exe entry without a provider' if in_exe else 'not an exe Network entry', idle=False)
    if core or cli:
        return dict(status='есть', provider=('core '+','.join(core)+'; ' if core else '')+('client '+','.join(cli[:3]) if cli else ''), idle=True)
    return dict(status='нет', provider='exe entry without a client/core provider' if in_exe else 'not an exe entry', idle=False)


DIPLOMACY_LISTS = {'cl8Reads', 'cl12CallbackReads', 'cl25SnapshotReads'}
DIPLOMACY_FUNCS = {'cl10CacheRead', 'cl8AnswerName', 'cl11OpinionRead', 'cl8StageClear', 'cl8NativeCall', 'cl25SnapshotRead'}


def diplomacy_status(name, registry, lists, checked):
    """The leader/reply window (cl8Suspended, diplomacyFrom >= 0): cl8Reads, cache reads, answers, opinion. The UI
    table is not cl9-wrapped there (cl9UiCall applies only with diplomacyFrom < 0)."""
    kinds, method = name.split('.', 1)
    kinds = kinds.split('|')
    if not all(k in NATIVE for k in kinds):
        return None
    best = 'нет'
    for k in kinds:
        n = k+'.'+method
        if k not in registry.get(method, ()):
            continue
        if lists.get(n, set()) & DIPLOMACY_LISTS or checked.get(n, set()) & DIPLOMACY_FUNCS:
            return 'есть'
        if lists.get(n) or checked.get(n):
            best = 'частично (окно)'
    return best


def _native(name, registry, lists, checked):
    kind, method = name.split('.', 1)
    if kind not in registry.get(method, ()):
        return dict(status='нет', provider='no VP Lua registration (CvLua%s.cpp)' % kind, idle=False)
    if name in lists:
        return dict(status='есть', provider='window list '+','.join(sorted(lists[name])), idle=True)
    funcs = checked.get(name, set())
    answer = funcs & {'cl8AnswerName', 'cl9NativeAnswerName', 'cl10CacheRead', 'cl11OpinionRead'}
    if answer:
        return dict(status='есть', provider='core '+','.join(sorted(answer)), idle=True)
    if funcs & {'cl16WindowRead', 'cl25SnapshotRead', 'cl22ReplayWrite'}:
        return dict(status='частично (аргументы)', provider='argument-checked '+','.join(sorted(funcs)), idle=True)
    if funcs:
        return dict(status='частично (окно)', provider='only in '+','.join(sorted(funcs)), idle=True)
    return dict(status='нет', provider='VP native; not admitted in the returned-choice window (cl8WrapTypes refuses)', idle=True)


# ---------------------------------------------------------------- windows
CASE = re.compile(r'case (NOTIFICATION_\w+|-?\d+)\s*:')


def native_popups():
    """BUTTONPOPUP raise sites in VP (file:line, function, the notification case(s) above it) and the end-turn-blocking
    notification cases (CvNotifications::GetEndTurnBlockingType switch). Consecutive case labels fall through."""
    raises = defaultdict(list)
    for path in sorted(VP.glob('*.cpp')):
        func, cases, last_case = None, [], False
        for no, line in enumerate(path.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            m = re.match(r'^[\w:<>\*&\s]+?\b(\w+::\w+)\s*\(', line)
            if m and not line.startswith((' ', '	')):
                func, cases = m[1], []
            c = CASE.findall(line)
            if c:
                cases = (cases if last_case else []) + c
            last_case = bool(c) or (last_case and not line.strip())
            if 'BUTTONPOPUP_' in line and ('CvPopupInfo' in line or 'AddPopup' in line):
                for pop in re.findall(r'\bBUTTONPOPUP_\w+', line):
                    raises[pop].append(dict(site=f'{path.name}:{no}', function=func, notifications=list(cases)))
    text = (VP/'CvNotifications.cpp').read_text(encoding='utf-8', errors='replace')
    start = text.index('eBlockingType = NO_ENDTURN_BLOCKING_TYPE')
    blocking, cases, last_case = {}, [], False
    for line in text[start:start+20000].splitlines():
        c = CASE.findall(line)
        if c:
            cases = (cases if last_case else []) + c
        last_case = bool(c)
        b = re.search(r'eBlockingType = (ENDTURN_BLOCKING_\w+)', line)
        if b:
            for n in cases:
                blocking.setdefault(n, b[1])
        if 'default:' in line:
            break
    return raises, blocking


def primary_popups(tokens):
    """The popup types a file handles: compared with a `*type*` value (popupInfo.Type, popupType), or table keys
    (PopupLayouts[ButtonPopupTypes.X]). `Type = ButtonPopupTypes.X` inside UI.AddPopup{...} opens another window: skipped."""
    found = set()
    for i, t in enumerate(tokens):
        if not (t.value.startswith('BUTTONPOPUP_') and i >= 2 and tokens[i-2].value == 'ButtonPopupTypes'):
            continue
        before = [x.value for x in tokens[max(0, i-6):i-2]]
        after = [x.value for x in tokens[i+1:i+5]]
        typed = lambda xs: any('type' in x.lower() for x in xs)
        if (before[-1:] and before[-1] in ('==', '~=') and typed(before[:-1])) or                 (after[:1] and after[0] in ('==', '~=') and typed(after[1:])) or before[-1:] == ['[']:
            found.add(t.value)
    return found


DIPLOMACY = ('EUI.Root', 'VP.Discussion', 'EUI.DiploTrade')


def window_contexts(contexts, sources):
    """InGame popup contexts, the leader-screen roots (outside the InGame tree, C5e) and GenericPopup's layouts."""
    rows = [dict(route=c['route'], lua=c['lua']) for c in contexts]
    aliases = json.loads((SPEC/'c5e-diplo.json').read_text(encoding='utf-8'))['aliases']
    rows += [dict(route='LeaderHeadRoot/'+a, lua=[aliases[a]], diplomacy=True) for a in DIPLOMACY]
    generic = [s for s in sources.get('game/Assets/UI/InGame/Popups/GenericPopup.lua', {}).get('includes', [])
               if s.rsplit('/', 1)[1].endswith('Popup.lua')]
    rows += [dict(route='InGame/BulkUI/GenericPopup/'+s.rsplit('/', 1)[1], lua=[s], generic=True) for s in sorted(generic)]
    return rows


def owner(name, status):
    """Who closes the gap: the engine (VP natives, Network answers, UI admission in the choice window) or the client."""
    kind = name.split('.')[0]
    if all(k in NATIVE for k in kind.split('|')) or kind in ('Network', 'GameEvents') or (kind == 'UI' and status == 'частично (окно)'):
        return 'engine'
    return 'client'


def windows(contexts, sources, rows_by_site):
    raises, blocking = native_popups()
    by_source = defaultdict(set)
    for name, row in rows_by_site.items():
        for s in row['sites']:
            by_source[s[0]].add(name)
    result = []
    for c in window_contexts(contexts, sources):
        own = [s for s in c['lua'] if s in sources and not sources[s].get('missing')]
        if not own:
            continue
        popups, triggers = set(), set()
        for s in own:
            popups |= primary_popups(sources[s]['tokens'])
            for ref in sources[s]['refs']:
                m = re.match(r'^(Events|LuaEvents|GameEvents)\.(\w+)\.Add$', ref['name'])
                if m and ref['call']:
                    triggers.add(m[1]+'.'+m[2])
        if c.get('generic'):
            triggers.add('Events.SerialEventGameMessagePopup (GenericPopup.lua: PopupLayouts[type])')
        is_popup = popups or c.get('diplomacy') or 'Events.AILeaderMessage' in triggers
        if not is_popup:
            continue
        closure, todo = [], list(own)
        while todo:
            s = todo.pop()
            if s in closure or s not in sources:
                continue
            closure.append(s)
            todo += sources[s].get('includes', []) if s in own and not c['route'].endswith('/GenericPopup') else                 [i for i in sources[s].get('includes', []) if not i.endswith('Popup.lua')]
        natives = {p: raises.get(p, []) for p in sorted(popups)}
        blocking_types = sorted({blocking[n] for rs in natives.values() for r in rs for n in r['notifications'] if n in blocking})
        if c.get('diplomacy'):
            blocking_types = ['ENDTURN_BLOCKING_PENDING_DEAL / R6 mandatory diplomacy (AILeaderMessage)']
        editor = 'Ingame Editor' in ' '.join(own)
        gaps, included = defaultdict(set), defaultdict(set)
        for s in closure:
            for name in by_source[s]:
                st = rows_by_site[name]['diplomacy' if c.get('diplomacy') else 'status']
                if st != 'есть':
                    (gaps if s in own else included)[owner(name, st)+': '+st].add(name)
        for k in gaps:
            included[k] -= gaps[k]
        result.append(dict(
            context=c['route'], lua=own, closure_files=len(closure), popup_types=sorted(popups),
            triggers=sorted(triggers), blocking=blocking_types,
            priority='editor (IGE add-in, conditional)' if editor else 'blocking' if blocking_types else 'informational',
            native_raise={p: [dict(r, notifications=r['notifications'][:4]) for r in rs[:5]] for p, rs in natives.items()},
            gaps={k: sorted(v) for k, v in sorted(gaps.items())},
            gaps_in_includes={k: sorted(v) for k, v in sorted(included.items()) if v}))
    order = {'blocking': 0, 'informational': 1}
    result.sort(key=lambda w: (order.get(w['priority'], 2), w['context']))
    return result


# ---------------------------------------------------------------- reconciliation
CL10_NOT_ADMITTED = ('REFUSED', 'outside native pending lists', 'UNAVAILABLE')
TABLES = NATIVE + ('UI', 'Network', 'Locale', 'PreGame')


def admitted_names(registry, installed):
    """Names CL10 admitted (host/cl10_probe/audit.json verdicts) and names named in CONTRACT.md rows 48-60
    (backticked `Type.Name Name2 ...` spans; a bare continuation name counts only if it is a real registration)."""
    cl10 = {r['call'] for r in json.loads((ROOT/'host/cl10_probe/audit.json').read_text(encoding='utf-8'))['rows']
            if not r['new'].startswith(CL10_NOT_ADMITTED)}
    rows, refused = {}, set()
    for line in (ROOT/'host/CONTRACT.md').read_text(encoding='utf-8').splitlines():
        m = re.match(r'^\| (4[89]|5\d|60) \|', line)
        if not m:
            continue
        found = set()
        for span_match in re.finditer(r'`([^`]+)`', line):
            span, tail = span_match[1], line[span_match.end():span_match.end()+120]
            head = re.match(r'^(%s)\.(\w+)((?:[ ,]+\w+)*)' % '|'.join(TABLES), span)
            if not head:
                continue
            kind = head[1]
            for n in [head[2]] + re.findall(r'\w+', head[3]):
                name = kind+'.'+n
                if kind in NATIVE and kind in registry.get(n, ()) or name in installed or n == head[2]:
                    found.add(name)
                    if re.search(r'not admitted|NOT admitted|not 0 refusals', tail):
                        refused.add((m[1], name))
        rows[m[1]] = found
    return cl10, rows, refused


def reconcile(rows, registry, installed):
    """Every name CL10 or rows 48-60 admitted must be a provider in the audit. `частично (аргументы)` is the admitted
    argument-checked form (consistent); the leader-window names are compared with the diplomacy status."""
    cl10, contract, refused = admitted_names(registry, installed)
    by = {r['name']: r for r in rows}
    out = dict(cl10_admitted=len(cl10), contract_rows={k: len(v) for k, v in contract.items()},
               consistent=0, argument_checked=[], named_not_admitted=[], mismatches=[], absent=[])
    expected = [(n, 'CL10') for n in sorted(cl10)] + [(n, 'row '+k) for k, v in sorted(contract.items()) for n in sorted(v)]
    for name, src in expected:
        r = by.get(name)
        if not r:
            out['absent'].append(dict(name=name, by=src))
        elif r['status'] == 'есть' or r['diplomacy'] == 'есть':
            out['consistent'] += 1
        elif r['status'] == 'частично (аргументы)':
            out['argument_checked'].append(dict(name=name, by=src))
        elif (src[4:], name) in refused:
            out['named_not_admitted'].append(dict(name=name, by=src))
        else:
            out['mismatches'].append(dict(name=name, by=src, audit=r['status'], diplomacy=r['diplomacy'],
                                          provider=r['provider']))
    return out


# ---------------------------------------------------------------- main
def main(write=True):
    contexts = json.loads((SPEC/'m2-contexts.json').read_text(encoding='utf-8'))['contexts']
    registry = vp_registry()
    lists, checked, installed = core_lists()
    client, surface = client_names(), exe_surface()
    aliases = json.loads((SPEC/'c5e-diplo.json').read_text(encoding='utf-8'))['aliases']
    sources, edges = load_sources(contexts + [dict(route='LeaderHeadRoot/'+a, lua=[aliases[a]]) for a in DIPLOMACY])
    drift = []
    for c in contexts:
        for p, h in c['source_hashes'].items():
            if p.endswith('.lua') and p in sources and sources[p].get('sha256') not in (None, h):
                drift.append(p)
    sites = collect(sources, registry)
    rows = {}
    for name in sorted(sites):
        row = classify(name, registry, lists, checked, installed, client, surface)
        dip = diplomacy_status(name, registry, lists, checked)
        row['diplomacy'] = dip or ('есть' if row['status'] == 'частично (окно)' and name.startswith('UI.') else row['status'])
        rows[name] = dict(row, sites=sorted(sites[name]))
    wins = windows(contexts, sources, rows)
    files = sorted(sources)
    fid = {p: i for i, p in enumerate(files)}
    out_rows = []
    for name, r in rows.items():
        per = defaultdict(list)
        for s, line, how in r['sites']:
            per[fid[s]].append(line)
        out_rows.append(dict(name=name, status=r['status'], diplomacy=r['diplomacy'], provider=r['provider'], idle=r['idle'],
                             resolution=sorted({h for _, _, h in r['sites']}),
                             sites={str(k): sorted(set(v)) for k, v in sorted(per.items())}))
    blocking_gap = {n for w in wins if w['priority'] == 'blocking' for v in w['gaps'].values() for n in v}
    blocking_gap_inc = {n for w in wins if w['priority'] == 'blocking' for v in w['gaps_in_includes'].values() for n in v}
    summary = dict(
        lua_files=sum(1 for s in sources.values() if not s.get('missing')),
        missing_files=sorted(p for p, s in sources.items() if s.get('missing')),
        names=len(rows), sites=sum(len(r['sites']) for r in rows.values()),
        by_status={st: sum(1 for r in rows.values() if r['status'] == st) for st in sorted({r['status'] for r in rows.values()})},
        without_provider=sum(1 for r in rows.values() if r['status'] != 'есть'),
        without_provider_in_blocking=len(blocking_gap),
        without_provider_in_blocking_includes_only=len(blocking_gap_inc - blocking_gap),
        windows=len(wins), blocking_windows=sum(1 for w in wins if w['priority'] == 'blocking'),
        unresolved_includes=sorted({(e['source'], e['request']) for e in edges if not e['target']}),
        hash_drift=sorted(set(drift)))
    rec = reconcile(out_rows, registry, installed)
    summary['reconciliation'] = dict(cl10_admitted=rec['cl10_admitted'], contract_rows=rec['contract_rows'],
                                     consistent=rec['consistent'], argument_checked=len(rec['argument_checked']),
                                     named_not_admitted=len(rec['named_not_admitted']),
                                     mismatches=len(rec['mismatches']), absent_from_loaded_ui=len(rec['absent']))
    result = dict(schema='CL28-lua-api-audit-1',
                  scope=__doc__.strip().split('\n\n')[0], window_rule=__doc__.strip().split('\n\n')[1],
                  inputs=dict(contexts='client/spec/m2-contexts.json', vp=str(VP), game=str(GAME), mods=str(MODS)),
                  summary=summary, files=[dict(path=p, sha256=sources[p].get('sha256'), contexts=len(sources[p]['contexts']))
                                          for p in files],
                  rows=out_rows, windows=wins, reconciliation=rec,
                  includes=[e for e in edges if e['how'] != 'spec'])
    if write:
        OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    return result


if __name__ == '__main__':
    r = main()
    print(json.dumps(r['summary'], ensure_ascii=False, indent=1)[:3000])
    print('bytes', OUT.stat().st_size)
