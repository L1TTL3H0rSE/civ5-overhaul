"""C0: read-only, lexical Lua/XML UI inventory. No game code is executed.

Only Python's standard library is used. See ui-api-catalog.md for the deliberately
bounded static analysis and ui-unknowns.md for contracts it cannot establish.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from xml.parsers import expat


LIMIT = 900_000
TEXT_SUFFIXES = {".lua", ".xml", ".sql", ".ggxml", ".modinfo"}
DOCUMENT_ROOTS = {'mandate','handoff','host-report','baseline-mandate'}
CLIENT_ROOTS = set("UI Controls ContextPtr Events LuaEvents GameEvents Locale Modding PreGame Network Matchmaking Steam Steamworks Mouse MouseEvents Keys KeyEvents UIManager TTManager OptionsManager Game Map Players Teams GameInfo GameDefines GameOptionTypes DB ArtInfo ContentManager ContentType UserData MultiplayerLobby LobbyManager Automation Touch GameView WorldView StrategicView Input ActionInfo GameConfiguration System Debug GameCore LuaTypes PopupPriority SlotStatus SlotClaim SystemUpdateUIType MapModData Path".split())
RUNTIME_ROOTS = set("math string table os io debug coroutine package bit jit utf8".split())
RUNTIME_GLOBALS = set("assert collectgarbage dofile error getfenv getmetatable ipairs load loadfile loadstring module next pairs pcall print rawequal rawget rawset require select setfenv setmetatable tonumber tostring type unpack xpcall newproxy".split())
CLIENT_GLOBALS = set("include Include Vector2 Vector3 Vector4 Vec2 Vec3 Vec4 VecAdd VecSubtract VecMultiply VecLength VecNormalize Color ToHexFromGrid ToGridFromHex HexToWorld GridToWorld WorldToHex GetMouseDelta GetMousePos GetScreenSize GetLocale GetTickCount GetTime GetGameViewState SetGameViewState IsTouchScreen IsTouchEnabled SetGlobalAnimationTime GetGlobalAnimationTime".split())
EVENT_OPS = {"Add", "Remove", "RemoveAll", "Call", "CallImmediate", "Count", "Clear", "TestAll", "TestAny", "Accumulate"}
KEYWORDS = set("and break do else elseif end false for function if in local nil not or repeat return then true until while goto".split())


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n").encode("utf-8")


def write_json(path, value):
    data = json_bytes(value)
    if len(data) > 1_048_576:
        raise ValueError(f"output exceeds 1 MiB: {path} ({len(data)})")
    path.write_bytes(data)


def shards(out, stem, rows):
    """Split only between records; index paths and counts are deterministic."""
    batches, batch, size = [], [], 2
    for row in rows:
        length = len(json_bytes(row)) + 1
        if batch and size + length > LIMIT:
            batches.append(batch)
            batch, size = [], 2
        batch.append(row)
        size += length
    if batch:
        batches.append(batch)
    result = []
    for i, batch in enumerate(batches, 1):
        name = f"{stem}-{i:03d}.json"
        write_json(out / name, batch)
        result.append({"path": name, "records": len(batch), "bytes": (out / name).stat().st_size,
                       "sha256": hashlib.sha256((out / name).read_bytes()).hexdigest()})
    return result


def decode(data):
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        value, encoding = data.decode("utf-16"), "utf-16"
    else:
        try:
            value, encoding = data.decode("utf-8-sig"), "utf-8-sig"
        except UnicodeDecodeError:
            value, encoding = data.decode("cp1252"), "cp1252"
    # The shipped files include CRCRLF. Count each physical LF as one source line.
    return re.sub(r"\r+\n", "\n", value).replace("\r", "\n"), encoding


def selected(root_id, relative):
    if root_id == "vp-src":
        return relative.name.startswith("CvLua") and relative.suffix == ".cpp" or relative.name in {'CvLuaScopedInstance.h','CvLuaScopedIndirectInstance.h'}
    if root_id in {"launcher", "cl1", "mandate", "handoff", "host-report", "baseline-mandate"}:
        return True
    if relative.suffix.lower() not in TEXT_SUFFIXES:
        return False
    if root_id == "game-dlc":
        return any(p.lower() == "ui" or p.lower().startswith("ui_") or p.lower() == "vpui"
                   for p in relative.parts[:-1])
    return True


def discover(roots):
    records, references, inventory = [], [], {}
    for root_id, location in sorted(roots.items()):
        root = Path(location)
        if not root.exists():
            raise FileNotFoundError(f"required root missing: {root_id}: {root}")
        candidates = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
        selected_count, skipped = 0, Counter()
        for path in candidates:
            rel = Path(path.name) if root.is_file() else path.relative_to(root)
            if not selected(root_id, rel):
                skipped[path.suffix.lower()] += 1
                continue
            data = path.read_bytes()
            record={"root": root_id, "path": rel.as_posix(), "size": len(data),
                    "sha256": hashlib.sha256(data).hexdigest()}
            (references if root_id in DOCUMENT_ROOTS else records).append(record)
            selected_count += 1
        inventory[root_id] = {"selected": 0 if root_id in DOCUMENT_ROOTS else selected_count,
                              "reference_documents":selected_count if root_id in DOCUMENT_ROOTS else 0,
                              "excluded_extensions": dict(sorted(skipped.items()))}
    return {"schema": "c0-corpus-manifest-v1", "roots": dict(sorted(roots.items())),
            "selection": "Lua/XML/SQL/ggxml/modinfo; all requested mod text including non-UI data; DLC UI, UI_*, VPUI; CvLua*.cpp and the two scoped-instance template headers; CL1 and launcher. Planning documents are separate reference reads, not catalog inputs. No binary assets read.",
            "line_numbers": "CRCRLF and CRLF normalized to one LF; otherwise CR normalized to LF; one-based",
            "inventory": inventory, "files": records,"reference_reads":references,
            "reference_read_policy":"Historical read receipts; may include multiple hashes for a changing planning document. Rebuilds do not read these documents, which do not affect API/XML extraction.",
            "files_count": len(records), "bytes": sum(r["size"] for r in records)}


def load_corpus(manifest, roots):
    result = {}
    for row in manifest["files"]:
        root = Path(roots[row["root"]])
        relative = Path(row["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"unsafe manifest path: {relative}")
        path = root if root.is_file() else root / relative
        if root.is_dir() and not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"manifest path escapes root: {path}")
        data = path.read_bytes()
        if len(data) != row["size"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(f"manifest mismatch: {row['root']}:{row['path']}")
        value, encoding = decode(data)
        result[f"{row['root']}:{row['path']}"] = {"text": value, "encoding": encoding, **row}
    return result


def guard_destination(destination, roots):
    destination=destination.resolve()
    for location in roots.values():
        root=Path(location).resolve()
        if destination==root or root.is_dir() and destination.is_relative_to(root):
            raise ValueError(f'output would modify a read-only corpus root: {destination}')


@dataclass(frozen=True)
class Token:
    value: str
    kind: str
    line: int
    offset: int


def lex(source):
    """Lua strings/comments are tokens, never searched for executable calls."""
    tokens, i, line = [], 0, 1
    while i < len(source):
        start, start_line = i, line
        c = source[i]
        if c.isspace():
            line += c == "\n"
            i += 1
            continue
        comment = source.startswith("--", i)
        if comment:
            i += 2
        long = re.match(r"\[(=*)\[", source[i:]) if source[i:i+1] == "[" else None
        if long:
            close = "]" + long[1] + "]"
            end = source.find(close, i + len(long[0]))
            if end < 0:
                raise ValueError(f"unterminated long string/comment at line {line}")
            value = source[i + len(long[0]):end]
            i = end + len(close)
            line += source[start:i].count("\n")
            if not comment:
                tokens.append(Token(value, "string", start_line, start))
            continue
        if comment:
            end = source.find("\n", i)
            i = len(source) if end < 0 else end
            continue
        if c in "\"'":
            quote, i = c, i + 1
            value = []
            while i < len(source) and source[i] != quote:
                if source[i] == "\\" and i + 1 < len(source):
                    value.extend(source[i:i+2])
                    i += 2
                else:
                    value.append(source[i])
                    i += 1
            if i >= len(source):
                raise ValueError(f"unterminated string at line {line}")
            i += 1
            line += source[start:i].count("\n")
            # Only version-independent quote/backslash escapes are normalized.
            # shortcut: other escape forms keep source spelling, resolve if used as dynamic API/resource names.
            literal=re.sub(r'''\\([\\"'])''',lambda m:m[1],''.join(value))
            tokens.append(Token(literal, "string", start_line, start))
            continue
        m = re.match(r"[A-Za-z_][A-Za-z_0-9]*", source[i:])
        if m:
            value = m[0]
            kind = "keyword" if value in KEYWORDS else "id"
        else:
            m = re.match(r"(?:0[xX][0-9a-fA-F]+|(?:\d+\.?(?!\.)\d*|\d+|\.\d+)(?:[eE][+-]?\d+)?)", source[i:])
            if m:
                value, kind = m[0], "number"
            else:
                value = next((v for v in ("...", "..", "==", "~=", "<=", ">=", "::") if source.startswith(v, i)), c)
                kind = "punct"
        tokens.append(Token(value, kind, line, start))
        i += len(value)
    return tokens


def pairs_for(tokens):
    pairs, stack, blocks = {}, [], []
    for i, token in enumerate(tokens):
        v = token.value
        if token.kind == "string":
            continue
        if v in ("(", "[", "{"):
            stack.append((v, i))
        elif v in (")", "]", "}"):
            if stack and stack[-1][0] == {")": "(", "]": "[", "}": "{"}[v]:
                _, start = stack.pop()
                pairs[start] = i
        elif v in ("function", "if", "for", "while", "repeat"):
            blocks.append([v, i, False])
        elif v == "do":
            if blocks and blocks[-1][0] in {"for", "while"} and not blocks[-1][2]:
                blocks[-1][2] = True
            else:
                blocks.append([v, i, True])
        elif v in {"end", "until"} and blocks:
            kind, start, _ = blocks.pop()
            if kind == "function":
                pairs[start] = i
    return pairs


def split_args(tokens, pairs, start, end):
    if start >= end:
        return []
    result, last, i = [], start, start
    while i < end:
        if i in pairs:
            i = pairs[i] + 1
            continue
        if tokens[i].value == "," and tokens[i].kind != 'string':
            result.append((last, i))
            last = i + 1
        i += 1
    result.append((last, end))
    return result


def spelling(tokens, start, end):
    return "".join(('"' + t.value + '"') if t.kind == "string" else t.value for t in tokens[start:end])


def chains(tokens, pairs):
    """Yield postfix references/calls, including indexed and call-return receivers."""
    result = []
    for i, token in enumerate(tokens):
        if token.kind != "id" or (i and tokens[i-1].value in {".", ":"}):
            continue
        if i and tokens[i-1].value == "function":
            continue
        name, j, method = token.value, i + 1, False
        while j < len(tokens):
            v = tokens[j].value
            if v in {".", ":"} and j+1 < len(tokens) and tokens[j+1].kind == "id":
                name += v + tokens[j+1].value
                method = v == ":"
                j += 2
            elif v == "[" and j in pairs:
                end = pairs[j]
                if end == j + 2 and tokens[j+1].kind == "string" and re.fullmatch(r"\w+", tokens[j+1].value):
                    name += "." + tokens[j+1].value
                else:
                    name += "[*]"
                j = end + 1
            elif v == "(" and j in pairs:
                end = pairs[j]
                args = split_args(tokens, pairs, j+1, end)
                result.append({"name": name, "start": i, "end": end+1, "args": args,
                               "call": True, "method": method, "line": token.line})
                name += "()"
                j = end + 1
                if j >= len(tokens) or tokens[j].value not in {".", ":", "["}:
                    break
            elif tokens[j].kind == "string" or (v == "{" and j in pairs):
                end = pairs[j]+1 if v == "{" else j+1
                result.append({"name": name, "start": i, "end": end, "args": [(j, end)],
                               "call": True, "method": method, "line": token.line})
                break
            else:
                if not name.endswith("()"):
                    result.append({"name": name, "start": i, "end": j, "args": [],
                                   "call": False, "method": method, "line": token.line})
                break
        else:
            result.append({"name": name, "start": i, "end": j, "args": [],
                           "call": False, "method": method, "line": token.line})
    return result


def definitions(tokens, pairs):
    functions, variables = {}, set()
    for i, token in enumerate(tokens):
        if token.value == "function" and token.kind != "string":
            j, names = i+1, []
            while j < len(tokens) and (tokens[j].kind == "id" or tokens[j].value in {".", ":"}):
                names.append(tokens[j].value)
                j += 1
            if names:
                functions["".join(names)] = {"line": token.line, "parameters": [], "end": pairs.get(i, i)}
            elif i > 1 and tokens[i-1].value == "=" and tokens[i-2].kind == "id":
                jleft = i-2
                while jleft > 1 and tokens[jleft-1].value in {".", ":"} and tokens[jleft-2].kind == "id":
                    jleft -= 2
                names = [t.value for t in tokens[jleft:i-1]]
                functions["".join(names)] = {"line": token.line, "parameters": [], "end": pairs.get(i, i)}
            if j < len(tokens) and tokens[j].value == "(" and j in pairs:
                params = [t.value for t in tokens[j+1:pairs[j]] if t.kind == "id" or t.value == "..."]
                variables.update(params)
                if names:
                    functions["".join(names)]["parameters"] = params
                elif i > 1 and tokens[i-1].value == "=" and tokens[i-2].kind == "id":
                    functions[tokens[i-2].value]["parameters"] = params
        if token.value == "local" and token.kind != "string":
            j = i+1
            if j < len(tokens) and tokens[j].value == "function":
                j += 1
            while j < len(tokens) and tokens[j].kind == "id":
                variables.add(tokens[j].value)
                j += 1
                if j >= len(tokens) or tokens[j].value != ",":
                    break
                j += 1
    return functions, variables


def gamecore(corpus):
    registry = {}
    def add(name, file, line, kind="method", reason="source registration"):
        registry.setdefault(name, {"name": name, "kind": kind, "provider": "provided by gamecore",
                                   "confidence": "DERIVED", "evidence": []})["evidence"].append({"file": file, "line": line, "reason": reason})
    for file, row in sorted(corpus.items()):
        if row["root"] != "vp-src":
            continue
        source = re.sub(r'''/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*' ''',
                        lambda m: ''.join('\n' if c=='\n' else ' ' for c in m[0]) if m[0].startswith(('/*','//')) else m[0],
                        row['text'],flags=re.S|re.X)
        braces,stack={},[]
        for brace in re.finditer(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[{}]''',source):
            if brace[0]=='{':
                stack.append(brace.start())
            elif brace[0]=='}' and stack:
                braces[stack.pop()]=brace.start()
        cls = Path(row["path"]).stem.removeprefix("CvLua")
        for m in re.finditer(r"(?m)^[ \t]*Method\s*\(\s*(\w+)\s*\)\s*;", source):
            add(cls + ("." if cls in {"Game", "Map"} else ":") + m[1], file, source.count("\n", 0, m.start())+1)
        for m in re.finditer(r'lua_setglobal\s*\(\s*L\s*,\s*"([^"]+)"\s*\)', source):
            add(m[1], file, source.count("\n", 0, m.start())+1, "field")
        if cls == "Enums":
            enum = None
            for i, line in enumerate(source.splitlines(), 1):
                m = re.search(r'EnumStart\(L,\s*"([^"]+)"', line)
                if m:
                    enum = m[1]
                    add(enum, file, i, "field")
                m = re.search(r'RegisterEnum(?:UInt)?\(\s*(\w+)\s*\)', line)
                if m and enum:
                    add(enum + "." + m[1], file, i, "field")
                literal=re.search(r'pRegisterEnum(?:UInt)?\(\s*L\s*,\s*"(\w+)"',line)
                if literal and enum:
                    add(enum+'.'+literal[1],file,i,'field')
                if enum and ('RegisterDynamicEnums(' in line or re.search(r'pRegisterEnum(?:UInt)?\(\s*L\s*,\s*[^"\s]',line)):
                    registry[enum]['dynamic_members']=True
                    add(enum+'[*]',file,i,'field','data-backed enum registration; exact dynamic key presence UNKNOWN')
                if "EnumEnd(L)" in line:
                    enum = None
        if cls == "Fractal":
            for m in re.finditer(r'lua_setfield\(L,\s*-2,\s*"(\w+)"\)', source):
                add("Fractal" + ("." if m[1].startswith("Create") else ":") + m[1], file, source.count("\n",0,m.start())+1,
                    'field' if m[1]=='__index' else 'method')
        if cls == "GameInfo":
            for m in re.finditer(r'kEntry\["(\w+)"\]', source):
                add("GameInfoActions[*]." + m[1], file, source.count("\n",0,m.start())+1, "field")
        if cls == "Support":
            # Export keys only; never emit the embedded Lua implementation.
            extra = False
            for i, line in enumerate(row["text"].splitlines(), 1):
                if "local extraApi = {" in line:
                    extra = True
                if extra:
                    m = re.search(r'^"\s*(\w+)\s*=', line)
                    if m:
                        add(m[1], file, i, "function", "DLL extraApi export; may wrap/re-export runtime")
                    if '"};' in line:
                        extra = False
                m=re.search(r'extraApi\.(\w+)\s*=',line)
                if m:
                    add(m[1],file,i,'field','conditional DLL extraApi export/re-export')
            for m in re.finditer(r"CvLua(\w+)::PushTypeTable", source):
                add("LuaTypes."+m[1], file, source.count("\n",0,m.start())+1, "field", "type-table registration")
        functions = list(re.finditer(r"\bint\s+CvLua\w+::l(\w+)\s*\(lua_State\*\s*L\)", source))
        for i, m in enumerate(functions):
            key = cls + ("." if cls in {"Game", "Map"} else ":") + m[1]
            if key not in registry:
                continue
            opening=source.find('{',m.end())
            end=braces.get(opening,opening)
            pushes = list(re.finditer(r"CvLua(\w+)::Push\s*\(", source[m.end():end]))
            targets = sorted({p[1] for p in pushes})
            if targets:
                registry[key]["pushed_object_classes"] = targets
                registry[key]["push_evidence"] = {"file": file, "line": source.count("\n",0,m.end()+pushes[0].start())+1,
                                                   "confidence": "DERIVED", "meaning": "class pushed by binding; not a full return contract"}
    return registry


TAG_RE = re.compile(r'<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>|<![^>]*>|</?([\w:.-]+)\b((?:[^>\"\']|\"[^\"]*\"|\'[^\']*\')*)>', re.S)
ATTR_RE = re.compile(r'([\w:.-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', re.S)


def value_grammar(value):
    if value in {"true", "false", "True", "False"}:
        return "boolean-word"
    if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", value):
        return "number"
    if re.fullmatch(r"[-+]?\d+(?:\.\d+)?%", value):
        return "percentage"
    if "," in value:
        parts = [p.strip() for p in value.split(",")]
        return "tuple(" + ",".join(value_grammar(p) for p in parts) + ")"
    if value in {"Full", "full", "Auto", "auto"}:
        return "layout-keyword"
    if re.fullmatch(r"[A-Z]", value):
        return "anchor-or-enum-letter"
    if re.search(r"\.(dds|png|tga|bmp|jpg|jpeg|ttf|otf|ggxml)$", value, re.I):
        return "asset-path"
    if value.startswith("TXT_KEY_"):
        return "localization-key"
    if not value:
        return "empty"
    return "symbol-or-text"


def xml_inventory(corpus):
    types, contexts, resources, diagnostics = {}, [], defaultdict(lambda: defaultdict(list)), []
    control_ids = defaultdict(lambda: defaultdict(set))
    instances = defaultdict(lambda: defaultdict(set))
    raw_docs = {}
    for file, row in sorted(corpus.items()):
        if Path(row["path"]).suffix.lower() not in {".xml", ".ggxml", ".modinfo"}:
            continue
        text = row["text"]
        try:
            parser = expat.ParserCreate()
            parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
            parser.ExternalEntityRefHandler = lambda *args: 0
            parser.Parse(text, True)
        except expat.ExpatError as error:
            diagnostics.append({"file": file, "line": error.lineno, "confidence": "UNKNOWN",
                                "issue": "not strict XML; lexical start tags retained", "detail": str(error)})
        elements, stack, instance_stack = [], [], []
        for m in TAG_RE.finditer(text):
            if not m[1]:
                continue
            tag = m[1]
            if m[0].startswith("</"):
                if stack:
                    stack.pop()
                if tag == "Instance" and instance_stack:
                    instance_stack.pop()
                continue
            attr_pairs = [(a[1], a[2] if a[2] is not None else a[3]) for a in ATTR_RE.finditer(m[2])]
            attrs = dict(attr_pairs)
            line = text.count("\n", 0, m.start())+1
            elements.append((tag, attrs, line, tuple(stack), attr_pairs))
            duplicates = [a for a,n in Counter(a for a,v in attr_pairs).items() if n>1]
            if duplicates:
                diagnostics.append({'file':file,'line':line,'confidence':'UNKNOWN','issue':'duplicate attributes; frequencies retain all occurrences; link/ID projection uses last lexical occurrence, not an engine rule',
                                    'attributes':{a:[v for k,v in attr_pairs if k==a] for a in duplicates}})
            if tag == "Instance":
                instance_stack.append(attrs.get("Name", "UNKNOWN"))
            if "ID" in attrs:
                control_ids[file][attrs["ID"]].add(tag)
                if instance_stack:
                    instances[instance_stack[-1]][attrs["ID"]].add(tag)
            if not m[0].rstrip().endswith("/>"):
                stack.append(tag)
            elif tag == "Instance":
                instance_stack.pop()
        if not elements:
            raw_docs[file]={'root':'<no root element>','elements':[]}
            continue
        root = elements[0][0]
        raw_docs[file] = {"root": root, "elements": elements}
        is_ui = root == "Context"
        links = []
        for tag, attrs, line, parents, attr_pairs in elements:
            if is_ui:
                entry = types.setdefault(tag, {"name": tag, "frequency": 0, "files": set(), "attributes": {}, "confidence": "DERIVED"})
                entry["frequency"] += 1
                entry["files"].add(file)
                for attr, value in sorted(attr_pairs):
                    a = entry["attributes"].setdefault(attr, {"frequency": 0, "grammars": Counter(), "values": {}, "confidence": "DERIVED"})
                    a["frequency"] += 1
                    a["grammars"][value_grammar(value)] += 1
                    # Names and grammar examples only, never localized prose or inline bodies.
                    safe = value if len(value) <= 140 and attr.lower() not in {"text", "tooltip", "string"} else "<text-or-long-value>"
                    a["values"].setdefault(safe, {"count": 0, "file": file, "line": line})["count"] += 1
            if tag in {"Include", "LuaContext", "Script", "Lua", "Load"}:
                links.append({"element": tag, "attributes": attrs, "line": line, "confidence": "DERIVED"})
            for attr, value in attrs.items():
                category = None
                low = attr.lower()
                if "texture" in low or low in {"filename", "file", "source", "src"} and re.search(r"\.(dds|png|tga|bmp|jpg|jpeg)$", value, re.I):
                    category = "textures"
                elif "atlas" in low:
                    category = "atlases"
                elif low in {"font", "fontname", "fontface"}:
                    category = "fonts"
                elif "style" in low:
                    category = "styles"
                elif low in {"color", "colorset", "color0", "color1", "color2"} and value_grammar(value) == "symbol-or-text":
                    category = "colors"
                if category and value:
                    resources[category][value].append({"file": file, "line": line, "source": "XML attribute", "confidence": "DERIVED"})
            if root == "StyleSheet" and len(parents) == 1:
                resources["style_definitions"][tag].append({"file": file, "line": line, "confidence": "DERIVED"})
        if is_ui:
            lua = file.rsplit(".", 1)[0]+".lua"
            contexts.append({"file": file, "root_attributes": elements[0][1], "links": links,
                             "same_stem_lua": lua if lua in corpus else None,
                             "attachment_confidence": "DERIVED" if lua in corpus else "UNKNOWN",
                             "attachment_basis": "same basename; actual loader precedence UNKNOWN"})
        # Database XML stores resource names as leaf text rather than attributes.
        for m in re.finditer(r'<(\w*(?:Atlas|Font|Style|Texture|Filename|FileName)\w*)\b[^>]*>\s*([^<>]+?)\s*</\1>',text,re.I):
            tag,value=m[1].lower(),m[2].strip()
            if len(value)>200:
                continue
            category='atlases' if 'atlas' in tag else 'fonts' if 'font' in tag else 'styles' if 'style' in tag else 'textures'
            resources[category][value].append({'file':file,'line':text.count('\n',0,m.start())+1,'source':'XML leaf name','confidence':'DERIVED'})
    return types, contexts, resources, diagnostics, control_ids, instances, raw_docs


def resolve_alias(name, aliases):
    for _ in range(12):
        root = re.split(r"[.:[(]", name, maxsplit=1)[0]
        target = aliases.get(root)
        if not target or target == root or target.startswith(root+"."):
            break
        name = target + name[len(root):]
    return name


def lua_metadata(corpus):
    docs, all_functions = {}, defaultdict(list)
    for file, row in sorted(corpus.items()):
        if not file.endswith(".lua"):
            continue
        tokens = lex(row["text"])
        pairs = pairs_for(tokens)
        refs = chains(tokens, pairs)
        funcs, locals_ = definitions(tokens, pairs)
        defined_roots = set()
        # Preserve exports such as Namespace.Helper = local_helper as Lua-owned.
        for ref in refs:
            if not ref['call'] and ref['end'] < len(tokens) and tokens[ref['end']].value == '=':
                if '.' in ref['name'] and ':' not in ref['name'] and '[*]' not in ref['name']:
                    funcs.setdefault(ref['name'], {'line':ref['line'],'parameters':[], 'end':ref['end'], 'export':True})
                if ref['end']+1 < len(tokens) and tokens[ref['end']+1].value == '{':
                    defined_roots.add(ref['name'])
        for name, detail in funcs.items():
            all_functions[name].append({"file": file, "line": detail["line"]})
        docs[file] = {"tokens": tokens, "pairs": pairs, "refs": refs, "functions": funcs, "locals": locals_, "defined_roots": defined_roots}
    return docs, all_functions


def aliases_for(doc):
    tokens, refs, pairs = doc["tokens"], doc["refs"], doc["pairs"]
    by_start = {r["start"]: r for r in refs}
    aliases, origins = {}, {}
    # A file-level alias is a candidate only; branch/scope conflicts are retained.
    assignments = defaultdict(set)
    table_ends=[]
    for i, t in enumerate(tokens):
        while table_ends and i>table_ends[-1]:
            table_ends.pop()
        if t.value=='{' and i in pairs:
            table_ends.append(pairs[i])
        if t.value != "=" or t.kind == "string" or i == 0:
            continue
        if table_ends:
            continue
        left, j = [], i-1
        while j >= 0 and tokens[j].kind == "id":
            if j and tokens[j-1].value in {".", ":", "]"}:
                break
            left.append(tokens[j].value)
            j -= 1
            if j < 0 or tokens[j].value != ",":
                break
            j -= 1
        left.reverse()
        pos = i+1
        for name in left:
            r = by_start.get(pos)
            if r:
                target = r["name"] + ("()" if r["call"] else "")
                if r['end'] < len(tokens) and tokens[r['end']].value in {'and','or','+','-','*','/','^','%','..','==','~=','<','>','<=','>='}:
                    target='<non-reference>'
                if r["call"] and target.startswith("ContextPtr:LookUpControl"):
                    target = "Controls.<lookup>"
                assignments[name].add(target)
                origins[name] = t.line
                pos = r["end"]
            elif pos < len(tokens):
                if tokens[pos].value not in {"nil", "false"}:
                    assignments[name].add("<non-reference>")
                pos = pairs.get(pos, pos)+1
            if pos >= len(tokens) or tokens[pos].value != ",":
                break
            pos += 1
    shadowed = set()
    for i,t in enumerate(tokens):
        if t.value == 'function' and t.kind != 'string':
            j=i+1
            while j < len(tokens) and tokens[j].value != '(':
                j+=1
            if j in pairs:
                shadowed.update(x.value for x in tokens[j+1:pairs[j]] if x.kind=='id')
        if t.value == 'for' and t.kind != 'string':
            j=i+1
            while j < len(tokens) and (tokens[j].kind=='id' or tokens[j].value==','):
                shadowed.add(tokens[j].value)
                j+=1
    for name, targets in assignments.items():
        if name in shadowed:
            targets.add('<parameter-or-loop-shadow>')
        if len(targets) == 1 and "<non-reference>" not in targets and name not in targets:
            aliases[name] = next(iter(targets))
    for name in list(aliases):
        aliases[name] = resolve_alias(aliases[name], aliases)
    return aliases, {k: sorted(v) for k,v in assignments.items() if len(v)>1}, origins


def literal_type(tokens, start, end, functions):
    if start >= end:
        return "UNKNOWN"
    t = tokens[start]
    if end == start+1:
        if t.kind in {"string", "number"}:
            return t.kind
        if t.value in {"true", "false"}:
            return "boolean"
        if t.value == "nil":
            return "nil"
        if t.value == "...":
            return "variadic"
        if t.value in functions:
            return "function-reference"
    if t.value == "function":
        return "function"
    if t.value == "{" :
        return "table"
    values = [t.value for t in tokens[start:end] if t.kind != "string"]
    if any(v in {"==", "~=", "<", ">", "<=", ">=", "not"} for v in values):
        return "boolean-expression"
    if ".." in values:
        return "string-expression"
    if any(v in {"+", "-", "*", "/", "%", "^", "#"} for v in values) and not any(v in {"and", "or"} for v in values):
        return "number-expression"
    if t.value == "Controls" or t.value == "ContextPtr":
        return "control-or-context-reference"
    if t.value in {'Mouse','MouseEvents','Keys','KeyEvents','PopupPriority','SlotStatus','SlotClaim'} or t.value.endswith('Types'):
        return 'enum-or-constant-reference (value type UNKNOWN)'
    return "UNKNOWN"


def return_use(tokens, ref):
    before = tokens[ref["start"]-1].value if ref["start"] else ""
    after = tokens[ref["end"]].value if ref["end"] < len(tokens) else ""
    if before in {"if", "while", "not", "and", "or"} or after in {"then", "and", "or"}:
        return "truth-tested (not proof of boolean return)"
    if before == ".." or after == "..":
        return "string-or-number (concatenation)"
    if before in {"+", "-", "*", "/", "%", "^"} or after in {"+", "-", "*", "/", "%", "^"}:
        return "number-compatible (arithmetic)"
    if after in {".", ":", "["}:
        return "indexable-or-userdata"
    if before == "=":
        return "assigned; type UNKNOWN"
    if before == "return":
        return "forwarded; type UNKNOWN"
    if after in {"==", "~="}:
        return "compared; type UNKNOWN"
    if after in {'<','>','<=','>='}:
        return 'orderable value (comparison; exact type UNKNOWN)'
    return "UNKNOWN (no constraining consumer)"


def expands_last(tokens, pairs, arg):
    start,end=arg
    if end == start+1 and tokens[start].value == '...':
        return True
    if tokens[start].kind != 'id':
        return False
    i=start+1
    while i < end:
        if tokens[i].value in {'.',':'} and i+1 < end and tokens[i+1].kind=='id':
            i+=2
        elif tokens[i].value in {'[','('} and i in pairs:
            closing=pairs[i]
            if tokens[i].value=='(' and closing==end-1:
                return True
            i=closing+1
        else:
            return False
    return False


def instance_bindings(doc):
    """Named factory/BuildInstance/tooltip output tables, not arbitrary field guesses."""
    tokens=doc['tokens']
    managers,bindings=defaultdict(set),defaultdict(set)
    def literal(arg):
        a,b=arg
        return tokens[a].value if b==a+1 and tokens[a].kind=='string' else None
    def lhs(ref):
        i=ref['start']
        return tokens[i-2].value if i>1 and tokens[i-1].value=='=' and tokens[i-2].kind=='id' else None
    for r in doc['refs']:
        if r['call'] and re.fullmatch(r'(?:Generational|Simple)?InstanceManager:new',r['name']) and r['args']:
            target,template=lhs(r),literal(r['args'][0])
            if target and template:
                managers[target].add(template)
        if r['call'] and r['name'] in {'ContextPtr:BuildInstance','ContextPtr:BuildInstanceForControl','TTManager:GetTypeControlTable'} and len(r['args'])>1:
            template=literal(r['args'][0])
            a,b=r['args'][1]
            target=spelling(tokens,a,b)
            if template and re.fullmatch(r'[\w.]+',target):
                bindings[target].add(template)
    for r in doc['refs']:
        if r['call'] and r['name'].endswith(':GetInstance'):
            manager=r['name'].split(':')[0]
            target=lhs(r)
            if target:
                bindings[target].update(managers.get(manager,set()))
    return bindings,managers


def normalize_gamecore(name, registry):
    name = re.sub(r"^(Game|Map):", r"\1.", name)
    name = re.sub(r"^Players\[\*\][: .]", "Player:", name)
    name = re.sub(r"^Teams\[\*\][: .]", "Team:", name)
    name = re.sub(r"^LuaTypes\.(\w+)\.", r"\1:", name)
    name = re.sub(r"^(Player|Team|City|Plot|Unit|Deal|Area|League|TeamTech)\.", r"\1:", name)
    for prefix, cls in [("UI.GetHeadSelectedUnit()", "Unit"), ("UI.GetHeadSelectedCity()", "City"),
                        ("Map.GetPlot()", "Plot"), ("Map.GetPlotByIndex()", "Plot"),
                        ("UI.GetScratchDeal()", "Deal"), ("Game.GetActiveLeague()", "League")]:
        if name.startswith(prefix+":"):
            name = cls + name[len(prefix):]
    for _ in range(8):
        m = re.match(r"^([^()]+)\(\)[.:](.+)$", name)
        if not m:
            break
        classes = registry.get(m[1],{}).get('pushed_object_classes',[])
        if len(classes) != 1:
            break
        name = classes[0]+':'+m[2]
    return name


def classify(name, ref, registry, functions, control_methods, locals_, lua_roots):
    canonical = normalize_gamecore(name, registry)
    root = re.split(r"[.:[(]", name, maxsplit=1)[0]
    if canonical in registry:
        return canonical, "provided by gamecore", "DERIVED"
    if registry.get(root,{}).get('dynamic_members'):
        return canonical, 'provided by gamecore', 'DERIVED'
    if root in {"GameInfoTypes", "GameInfoActions", "LuaTypes"} or name in {"Players[*]", "Teams[*]"}:
        return canonical, "provided by gamecore", "DERIVED"
    if root in {"Events", "LuaEvents", "GameEvents"}:
        return name, {"Events": "client event bridge", "LuaEvents": "Lua-to-Lua", "GameEvents": "gamecore event bridge"}[root], "DERIVED" if "[*]" not in name else "UNKNOWN"
    if root == "ContextPtr":
        return name.replace("ContextPtr.", "ContextPtr:"), "client framework", "DERIVED"
    if root == "Controls":
        if ":" in name:
            return "Controls.*:" + name.rsplit(":", 1)[1], "client framework", "DERIVED"
        if len(name.split('.'))>=3 and (ref['call'] or name.rsplit('.',1)[-1] in control_methods):
            return 'Controls.*:'+name.rsplit('.',1)[-1], 'client framework', 'DERIVED'
        return name, "context control field", "DERIVED" if "[*]" not in name else "UNKNOWN"
    if root in CLIENT_ROOTS or root in CLIENT_GLOBALS:
        return canonical, 'client framework candidate', 'DERIVED' if '[*]' not in name else 'UNKNOWN'
    if name in functions or name.removesuffix('()') in functions or (root in lua_roots and root not in CLIENT_ROOTS):
        return name, "corpus Lua helper", "DERIVED"
    if root in RUNTIME_ROOTS or root in RUNTIME_GLOBALS:
        return name, "Lua runtime", "DERIVED"
    if root.endswith("Types"):
        return canonical, "client framework candidate", "DERIVED" if "[*]" not in name else "UNKNOWN"
    if ":" in name:
        method = name.rsplit(":", 1)[1]
        if method in control_methods:
            return "Controls.*:" + method, "client framework", "UNKNOWN"
        return "<unresolved receiver>:" + method, "UNKNOWN", "UNKNOWN"
    if ref["call"] and "." not in name and "[" not in name and root not in locals_:
        return name, "UNKNOWN", "UNKNOWN"
    if ref["call"] and root not in locals_ and root[:1].isupper():
        return name, "UNKNOWN", "UNKNOWN"
    if '.' in name and root not in locals_ and root[:1].isupper():
        return name, "UNKNOWN", "UNKNOWN"
    return None


def catalog_lua(docs, functions, registry, control_ids, instances):
    entries, sites, excluded, callbacks, includes, gaps = {}, [], {}, [], [], []
    control_methods = set()
    lua_roots = {root for doc in docs.values() for root in doc['defined_roots'] if '.' not in root}
    for doc in docs.values():
        bindings,managers=instance_bindings(doc)
        doc['instances'],doc['managers']=bindings,managers
        for ref in doc["refs"]:
            if re.match(r"Controls[.\[].*:", ref["name"]):
                control_methods.add(ref["name"].rsplit(":",1)[1])
            if ':' in ref['name']:
                receiver,method=ref['name'].rsplit(':',1)
                if '.' in receiver:
                    table,field=receiver.rsplit('.',1)
                    if any(field in instances.get(template,{}) for template in bindings.get(table,set())):
                        control_methods.add(method)
    method_types = defaultdict(lambda: defaultdict(list))
    gamecore_methods=defaultdict(list)
    for registered in registry:
        if ':' in registered:
            gamecore_methods[registered.split(':',1)[1]].append(registered)
    def exclude(canonical,provider,ref,file):
        key=(canonical,provider)
        item=excluded.setdefault(key,{'name':canonical,'provider':provider,'call_site_count':0,'reference_count':0,'files':set(),'evidence':{'file':file,'line':ref['line']}})
        item['call_site_count']+=int(ref['call'])
        item['reference_count']+=1
        item['files'].add(file)
    for file, doc in sorted(docs.items()):
        aliases, conflicts, alias_lines = aliases_for(doc)
        tokens = doc["tokens"]
        for key, targets in sorted(conflicts.items()):
            if any(t.startswith(tuple(CLIENT_ROOTS)) for t in targets):
                gaps.append({"file": file, "line": alias_lines[key], "symbol": key, "reason": "conflicting file-level alias; no scope/branch proof", "confidence": "UNKNOWN"})
        for ref in doc["refs"]:
            raw_name = ref["name"]
            name = resolve_alias(raw_name, aliases)
            if not ref['call'] and re.fullmatch(r'\w+',raw_name) and name.endswith('()'):
                continue
            if not ref["call"] and ("." not in name and ":" not in name and "[" not in name) and name not in CLIENT_ROOTS:
                continue
            # Assignment LHS is a definition/write, not a read/call to the host.
            if not ref["call"] and ref["end"] < len(tokens) and tokens[ref["end"]].value == "=":
                continue
            classified = classify(name, ref, registry, functions, control_methods, doc["locals"],lua_roots)
            if not classified:
                if ref['call']:
                    gaps.append({'file':file,'line':ref['line'],'symbol':raw_name,
                                 'reason':'call through local/parameter/table expression; host ownership not established',
                                 'confidence':'UNKNOWN'})
                continue
            canonical, provider, confidence = classified
            typed_controls=[]
            if ':' in raw_name:
                receiver,method=raw_name.rsplit(':',1)
                if '.' in receiver:
                    table,field=receiver.rsplit('.',1)
                    for template in sorted(doc['instances'].get(table,set())):
                        for typ in sorted(instances.get(template,{}).get(field,set())):
                            typed_controls.append((typ,field,template))
                    if typed_controls:
                        canonical,provider,confidence='Controls.*:'+method,'client framework','DERIVED'
            if raw_name.split(':')[0] in doc['managers'] and raw_name.split(':')[-1] in {'GetInstance','ResetInstances','ReleaseInstance','DestroyInstances','BuildInstance','new'}:
                canonical,provider,confidence='InstanceManager:'+raw_name.split(':')[-1],'corpus Lua helper','DERIVED'
            if provider in {"provided by gamecore", "corpus Lua helper"}:
                exclude(canonical,provider,ref,file)
                continue
            if provider == 'UNKNOWN' and canonical.startswith('<unresolved receiver>:'):
                method=canonical.split(':',1)[1]
                possible=gamecore_methods.get(method,[])
                if possible:
                    # Keep the unresolved receiver as a reference, never call it exe-owned.
                    exclude(canonical,'UNKNOWN receiver; possible provided by gamecore: '+', '.join(possible),ref,file)
                    continue
            canonical=re.sub(r'^(Events|LuaEvents|GameEvents)\[\*\]',r'\1.<dynamic>',canonical)
            event = re.match(r"^(Events|LuaEvents|GameEvents)\.([^.:]+)(?:[.:](\w+))?$", canonical)
            operation = "call" if ref["call"] else "read"
            if event:
                canonical = event[1]+"."+event[2]
                operation = event[3] or ("fire" if ref["call"] else "read")
            kind = "event" if event else "method" if ref["method"] else "function" if ref["call"] else "field"
            if re.fullmatch(r'(?:Controls\.\*|ContextPtr):\w+',canonical):
                kind='method'
            key = canonical
            entry = entries.setdefault(key, {"name": canonical, "kind": kind, "provider": provider,
                "confidence": confidence, "call_site_count": 0, "reference_count": 0,
                "derived_receiver_call_sites":0,"unknown_receiver_call_sites":0,
                "files": set(), "arity_patterns": {}, "argument_types": {}, "return_types": {},
                "operations": Counter(), "receiver_evidence": Counter(), "handlers": []})
            entry['provider_confidence']='UNKNOWN' if provider in {'client framework candidate','UNKNOWN'} else 'DERIVED'
            entry.setdefault('evidence',{'file':file,'line':ref['line'],'offset':tokens[ref['start']].offset})
            if name in functions:
                entry['lua_definition_candidates']=functions[name]
            if confidence == "DERIVED":
                entry["confidence"] = "DERIVED"
            if ref["call"] and entry["kind"] == "field":
                entry["kind"] = kind
            entry["files"].add(file)
            entry["reference_count"] += 1
            entry["call_site_count"] += int(ref["call"])
            entry['derived_receiver_call_sites' if confidence=='DERIVED' else 'unknown_receiver_call_sites']+=int(ref['call'])
            entry["operations"][operation] += 1
            entry["receiver_evidence"][confidence] += 1
            evidence = {"file": file, "line": ref["line"], "offset":tokens[ref['start']].offset}
            arity = None
            if ref["call"]:
                argc = len(ref["args"])
                tail = ref["args"][-1] if argc else None
                expandable = bool(tail and expands_last(tokens,doc['pairs'],tail))
                arity = str(argc) + (" expressions; last may expand" if expandable else "")
                ap = entry["arity_patterns"].setdefault(operation+":"+arity+(' self' if ref['method'] else ' no-self'), {"explicit_arguments": argc, "last_may_expand": expandable,
                    "implicit_self": ref["method"], "count": 0, "confidence": "DERIVED", "evidence": evidence})
                ap["count"] += 1
                for pos, (start,end) in enumerate(ref["args"], 1):
                    typ = literal_type(tokens,start,end,functions)
                    entry["argument_types"].setdefault(f"{operation}:{pos}:{typ}", {"position": pos, "operation": operation,
                        "type": typ, "confidence": "UNKNOWN" if typ == "UNKNOWN" else "DERIVED", "evidence": {"file": file, "line": tokens[start].line}})
                use = return_use(tokens,ref)
                entry["return_types"].setdefault(use, {"usage": use, "confidence": "UNKNOWN" if "UNKNOWN" in use else "DERIVED", "evidence": evidence})
            handler = None
            if ref["call"] and (operation == "Add" or name.endswith((":SetShowHideHandler", ":SetInputHandler", ":SetUpdate", ":RegisterCallback", ":RegisterCheckHandler", ":RegisterSelectionCallback"))):
                pos = 1 if name.endswith(":RegisterCallback") else 0
                if len(ref["args"]) > pos:
                    start,end = ref["args"][pos]
                    if end == start+1 and tokens[start].kind == "id":
                        handler = tokens[start].value
                        detail = doc["functions"].get(handler)
                        parameters = detail["parameters"] if detail else None
                    else:
                        handler, parameters = "<anonymous-or-expression>", None
                        if tokens[start].value == "function" and start+1 in doc["pairs"]:
                            parameters = [t.value for t in tokens[start+2:doc["pairs"][start+1]] if t.kind == "id" or t.value == "..."]
                    record = {"api": canonical, "handler": handler, "parameters": parameters,
                              "file": file, "line": ref["line"], "confidence": "DERIVED" if parameters is not None else "UNKNOWN"}
                    callbacks.append(record)
                    if event:
                        entry["handlers"].append(record)
            if ref["call"] and name in {"include", "Include", "dofile", "require", "loadfile"}:
                args = ref["args"]
                literal = tokens[args[0][0]].value if args and args[0][1] == args[0][0]+1 and tokens[args[0][0]].kind == "string" else None
                includes.append({"file": file, "line": ref["line"], "api": name, "target": literal,
                                 "confidence": "DERIVED" if literal is not None else "UNKNOWN"})
            if canonical.startswith("Controls.*:") and ref['call']:
                method = canonical.split(":")[-1]
                match = re.fullmatch(r"Controls\.([\w]+)[.:]\w+", name)
                xml = file.rsplit(".",1)[0]+".xml"
                if match:
                    for typ in control_ids.get(xml,{}).get(match[1],set()):
                        method_types[typ][method].append({**evidence, "control_id": match[1], "xml": xml, "confidence": "DERIVED", "basis": "same-stem XML ID"})
                for typ,field,template in typed_controls:
                    method_types[typ][method].append({**evidence,'control_id':field,'instance':template,'confidence':'DERIVED','basis':'named instance factory/output table + XML template ID; overlay precedence UNKNOWN'})
            if re.fullmatch(r'ContextPtr:\w+',canonical) and ref['call']:
                method_types['Context'][canonical.split(':',1)[1]].append({**evidence,'confidence':'DERIVED','basis':'ContextPtr method receiver; attached XML selection UNKNOWN'})
            sites.append({"name": canonical, "file": file, "line": ref["line"], "offset": tokens[ref["start"]].offset,
                          "operation": operation, "arity": arity, "receiver_confidence": confidence,
                          "receiver": raw_name if len(raw_name) <= 160 else "<long dynamic chain>", "handler": handler})
    return entries, sites, excluded, callbacks, includes, gaps, method_types


def asset_references(corpus, docs, resources):
    for file, row in sorted(corpus.items()):
        if row["root"] in {"vp-src", "launcher", "cl1", "mandate", "handoff", "host-report", "baseline-mandate"}:
            continue
        if file.endswith(".lua"):
            strings = [(t.value,t.line) for t in docs[file]["tokens"] if t.kind == "string"]
        elif file.endswith('.sql'):
            strings=[]
            # SQL comments and quoted literals must not be confused with each other.
            sql_tokens=list(re.finditer(r"--[^\n]*|/\*.*?\*/|'((?:''|[^'])*)'|\"((?:\"\"|[^\"])*)\"",row['text'],re.S))
            sql=row['text']
            masked=list(sql)
            for m in sql_tokens:
                if m[1] is not None or m[2] is not None:
                    strings.append(((m[1] if m[1] is not None else m[2]).replace("''","'"),sql.count('\n',0,m.start())+1))
                else:
                    masked[m.start():m.end()]=['\n' if c=='\n' else ' ' for c in m[0]]
            sql=''.join(masked)
            for m in re.finditer(r"\b(\w*(?:Atlas|Font|Style|Texture)\w*)\s*=\s*'((?:''|[^'])*)'",sql,re.I):
                field,value=m[1].lower(),m[2].replace("''","'")
                category='atlases' if 'atlas' in field else 'fonts' if 'font' in field else 'styles' if 'style' in field else 'textures'
                resources[category][value].append({'file':file,'line':sql.count('\n',0,m.start())+1,'source':'SQL literal column assignment','confidence':'DERIVED'})
        else:
            xml=re.sub(r'<!--.*?-->',lambda m:''.join('\n' if c=='\n' else ' ' for c in m[0]),row['text'],flags=re.S)
            strings = [(m[1],xml.count("\n",0,m.start())+1) for m in re.finditer(r"['\"]([^'\"\n]+)['\"]", xml)]
        for value,line in strings:
            if re.fullmatch(r"[^\n]+\.(?:dds|png|tga|bmp|jpg|jpeg)",value,re.I):
                category = "textures"
            elif re.fullmatch(r"[\w .:/\\-]+(?:_ATLAS|Atlas)(?:_[\w]+)?",value):
                category = "atlases"
            elif re.fullmatch(r"[^\n]+\.(?:ttf|otf|ggxml)",value,re.I):
                category = "fonts"
            else:
                continue
            if len(value) <= 200:
                resources[category][value].append({"file":file,"line":line,"source":"literal reference; reachability UNKNOWN","confidence":"DERIVED"})
        if file.endswith(".lua"):
            for ref in docs[file]["refs"]:
                if not ref["call"] or not ref["args"]:
                    continue
                method = ref["name"].rsplit(":",1)[-1]
                category = {"SetTexture":"textures","SetFont":"fonts","SetFontByName":"fonts","SetStyle":"styles"}.get(method)
                if category:
                    a,b=ref["args"][0]
                    ts=docs[file]["tokens"]
                    if b == a+1 and ts[a].kind == "string":
                        resources[category][ts[a].value].append({"file":file,"line":ref["line"],"source":"Lua literal setter","confidence":"DERIVED"})


def load_structure(corpus, contexts, includes, raw_docs):
    by_name=defaultdict(list)
    for file,row in sorted(corpus.items()):
        if Path(row['path']).suffix.lower() in {'.lua','.xml'}:
            by_name[Path(row['path']).name.lower()].append(file)
    def candidates(target,suffix):
        if not target:
            return []
        name=target.replace('\\','/').rsplit('/',1)[-1]
        if not Path(name).suffix:
            name+=suffix
        return by_name.get(name.lower(),[])
    for context in contexts:
        stem=Path(context['file'].split(':',1)[1]).stem
        context['lua_candidates']=candidates(stem,'.lua')
        for link in context['links']:
            attrs=link['attributes']
            target=next((attrs[k] for k in ('FileName','File','Name','Src') if k in attrs),None)
            link['target_candidates']=candidates(target,'.xml')
            link['resolution']='UNKNOWN; filename candidates only, no VFS precedence or existence proof outside corpus'
    for item in includes:
        item['target_candidates']=candidates(item['target'],'.lua')
        item['resolution']='UNKNOWN; case/path search and duplicate selection require C2'
    entrypoints,vfs=[],[]
    for file,row in sorted(corpus.items()):
        if not file.endswith('.modinfo'):
            continue
        for tag,attrs,line,parents,attr_pairs in raw_docs[file]['elements']:
            if tag=='EntryPoint':
                entrypoints.append({'file':file,'line':line,'type':attrs.get('type'),'target':attrs.get('file'),
                                    'target_candidates':candidates(attrs.get('file'),'.lua'),'confidence':'DERIVED'})
        for m in re.finditer(r'<File\b([^>]*)>\s*([^<]+?)\s*</File>',row['text']):
            attrs={a[1]:a[2] if a[2] is not None else a[3] for a in ATTR_RE.finditer(m[1])}
            target=m[2]
            if Path(target).suffix.lower() in {'.lua','.xml','.sql'}:
                vfs.append({'file':file,'line':row['text'].count('\n',0,m.start())+1,'target':target,
                            'import':attrs.get('import'),'confidence':'DERIVED'})
    collisions=[{'basename':name,'files':files,'confidence':'UNKNOWN','meaning':'same basename is an override candidate, not measured loader precedence'}
                for name,files in sorted(by_name.items()) if len(files)>1]
    return {'mod_entrypoints':entrypoints,'mod_file_declarations':vfs,'basename_collisions':collisions}


def cl1_reference(corpus,registry):
    result={'meaning':'provided by gamecore; instrumentation workload, not an exe UI API inventory'}
    for file,row in corpus.items():
        if row['root']!='cl1':
            continue
        data=json.loads(row['text'])
        columns=data['columns']
        entries=[dict(zip(columns,r)) for r in data['entries']]
        unmatched=[]
        for e in entries:
            m=re.fullmatch(r'CvLua(\w+)::(.+)',e['name'])
            if m:
                name=m[1]+('.' if m[1] in {'Game','Map'} or m[1]=='Fractal' and m[2].startswith('Create') else ':')+m[2]
                if name=='Fractal:Destroy':
                    name='Fractal:__gc'
                if name not in registry:
                    unmatched.append(e['name'])
        result.update({'file':file,'instrumented_names':len(entries),'client_only_names':sum(bool(e['client_only']) for e in entries),
                       'unmatched_source_registration_names':unmatched,'confidence':'DERIVED',
                       'limit':'A source-registration union includes unexercised and conditional bindings; unmatched instrumentation names remain gamecore references.'})
    return result


def finalize_entries(entries):
    result=[]
    for name, entry in sorted(entries.items()):
        entry["files"] = sorted(entry["files"])
        for key in ("arity_patterns","argument_types","return_types"):
            entry[key] = list(entry[key].values())
        entry["operations"] = dict(sorted(entry["operations"].items()))
        entry["receiver_evidence"] = dict(sorted(entry["receiver_evidence"].items()))
        if entry['kind']=='event':
            fired=sum(entry['operations'].get(op,0) for op in ('fire','Call','CallImmediate','TestAll','TestAny','Accumulate'))
            entry['emission']={'observed_lua_fires':fired,'handler_registrations':entry['operations'].get('Add',0),
                'confidence':'DERIVED','expected_external_source':'UNKNOWN — external emitter or out-of-corpus Lua required' if not fired and entry['operations'].get('Add',0) else 'UNKNOWN — Lua emission observed; additional native emitters not excluded'}
        if entry['provider']=='client framework candidate':
            entry['ownership_note']='Absence from the scanned DLL registrations is not proof of exe ownership; legacy/inactive branches and missing Lua providers remain possible.'
        if entry['kind']=='field':
            entry['field_type']={'type':('control lookup table' if entry['name']=='Controls' else 'control reference') if entry['provider']=='context control field' else 'UNKNOWN',
                                 'confidence':'DERIVED' if entry['provider']=='context control field' else 'UNKNOWN','evidence':entry['evidence']}
        entry["semantics"] = "UNKNOWN — needs C2; observations are usage constraints, not runtime guarantees"
        result.append(entry)
    return result


def unknown_issue(entry):
    name,provider=entry['name'],entry['provider']
    if provider=='UNKNOWN':
        return 'C2-OWNERSHIP','Resolve provider before duplicating helpers or inventing a host API.'
    if provider=='context control field':
        return 'C2-ENV','Control lookup scope, type and lifetime must match the selected XML.'
    if entry['kind']=='field' and re.fullmatch(r'\w+',name):
        return 'C2-ENV','Namespace/object identity, initialization and lifetime must match the host environment.'
    rules=[
        (r'^Controls\.\*:(?:.*ToolTip.*)$','C2-TOOLTIP','Tooltip timing, callbacks and placement affect unchanged hover behavior.'),
        (r'^Controls\.\*:(?:.*Scroll.*|CalculateInternalSize|CalculateInternals)$','C2-SCROLL','Content bounds, clamping and scroll units must preserve the viewport.'),
        (r'^Controls\.\*:(?:.*Text.*|.*Font.*|DoAutoSize)$','C2-TEXT','Text metrics, markup and autosizing determine panel geometry.'),
        (r'^Controls\.\*:(?:.*Texture.*)$','C2-TEXTURE','Resource lookup, UVs and filtering determine pixel output.'),
        (r'^Controls\.\*:(?:.*Color.*|.*Alpha.*)$','C2-STYLE','State precedence and alpha/color composition determine pixel output.'),
        (r'^Controls\.\*:(?:CalculateSize|SortChildren|ChangeParent|Reverse)$','C2-STACK','Layout/reparent order and hidden-child rules determine list geometry.'),
        (r'^Controls\.\*:(?:.*Size.*|.*Offset.*|.*Anchor.*)$','C2-LAYOUT','Units, rounding and invalidation determine exact control bounds.'),
        (r'^Controls\.\*:(?:.*Callback.*|.*Handler.*|.*Mouse.*|.*Void.*|.*Focus.*|.*Disabled.*)$','C2-INPUT','Input/callback payloads, focus and control state must remain compatible.'),
        (r'^Controls\.\*:(?:.*World.*)$','C2-WORLD','World-to-screen transforms must align overlays with the map.'),
        (r'^Controls\.\*:(?:.*Play.*|.*Stop.*|.*Beginning.*|.*End.*|.*Pause.*|.*Resume.*)$','C2-ANIM','Animation clocks and phase/state changes affect visual behavior.'),
        (r'^Controls\.\*:(?:.*Entry.*|GetButton|GetTextControl|.*Children.*)$','C2-INSTANCE','Factory outputs, child ownership and stable ordering affect instance pools.'),
        (r'^Controls\.\*:(?:.*Value.*|.*Check.*|.*Percent.*|.*Selection.*)$','C2-EDIT','Ranges, clamping and programmatic callback behavior affect editable controls.'),
        (r'^Controls\.\*:','C2-DEFAULTS','Defaults, state transitions, returns and invalid-handle behavior need a native contract.'),
        (r'^ContextPtr:.*(?:Load|LookUp).*|^(?:include|Include|dofile|Path\.)','C2-LOAD','Resolution and execution order must select the correct unchanged files.'),
        (r'^ContextPtr:.*(?:BuildInstance).*','C2-INSTANCE','Template lookup and output-table mutation must fit existing Lua managers.'),
        (r'^ContextPtr:.*(?:Input).*','C2-INPUT','Message delivery and consumption determine keyboard/mouse behavior.'),
        (r'^ContextPtr:.*(?:Update).*|^os\.(?:clock|time)','C2-TIME','Clock units, cadence and pause behavior determine timing.'),
        (r'^ContextPtr:','C2-LIFETIME','Initialization, visibility and teardown order determine safe context lifetimes.'),
        (r'^TTManager:','C2-TOOLTIP','Tooltip template ownership, timing and callback arguments must agree.'),
        (r'^Events\..*(?:Audio|Sound)|^(?:Get|Set)Volume|^SaveAudio','C2-AUDIO','Audio lookup, mixing, setting ranges and completion behavior must agree.'),
        (r'^(?:Events|LuaEvents|GameEvents)\.','C2-EVENT','Dispatch order, synchrony, payload lifetime and handler mutation affect refreshes.'),
        (r'^Locale[.:]','C2-LOCALE','Formatting, Unicode and missing-key behavior affect text and its extent.'),
        (r'^(?:GameInfo|GameDefines|DB)[.\[]','C2-DB','Index/iterator, null and cache semantics must match database consumers.'),
        (r'^PreGame[.:]','C2-PREGAME','Defaults and state transitions must match setup screens.'),
        (r'^(?:Modding|ContentManager)[.:]','C2-MOD','Activation, persistence and overlays must select the same UI/data.'),
        (r'^(?:Network|Matchmaking|Steam|Steamworks|LobbyManager)[.:]','C2-NET','Asynchronous results, failures and payload schemas must match menu expectations.'),
        (r'^UIManager[.:].*(?:Popup|Modal)','C2-POPUP','Priority, focus and nested queue transitions must preserve dialog behavior.'),
        (r'^UIManager[.:].*ScreenSize','C2-SCALE','Logical versus physical viewport size controls layout and input alignment.'),
        (r'^UIManager[.:]','C2-INPUT','Cursor, focus and modifier state must agree with control dispatch.'),
        (r'^UI[.:].*TurnTimer','C2-TIME','Timer nesting and pause semantics must not stall or accelerate turns.'),
        (r'^UI[.:]AddPopup','C2-POPUP','Request routing and popup acknowledgement timing must agree.'),
        (r'^(?:UI|Game|Map|Player|Team|City|Unit|Plot)[.:]','C2-GAME','Resolve provider/version, state preconditions, result lifetime and event effects.'),
        (r'^(?:ToHexFromGrid|ToGridFromHex|HexToWorld|GridToWorld|WorldToHex|Vec\w*|Vector\w*)','C2-WORLD','Coordinate and vector conventions must align controls and world overlays.'),
    ]
    for pattern,issue,why in rules:
        if re.search(pattern,name):
            return issue,why
    if provider=='Lua runtime':
        return 'C2-RUNTIME','Host sandbox, Lua version, errors and module/logging behavior remain unspecified.'
    if entry['kind']=='field':
        return 'C2-CONSTANT','Value, aliases/coercion and missing-value behavior affect unchanged callers.'
    return 'C2-OWNERSHIP','Resolve the provider and callable/result contract before implementation.'


def render_unknown_index(out,entries,sites):
    first={}
    for site in sites:
        point=(site['file'],site['line'])
        if site['name'] not in first or point<first[site['name']]:
            first[site['name']]=point
    header='# C0 — per-API UNKNOWN semantics\n\nGenerated from the catalog. Every row is **UNKNOWN — needs C2**; a DERIVED name is not a verified semantic contract. Issue details: [ui-unknowns.md](ui-unknowns.md). Evidence uses manifest root IDs.\n\n| API | C2 issue | Evidence | Why 1:1 depends on this |\n|---|---|---|---|\n'
    result,lines,size=[],[],len(header.encode('utf-8'))
    def flush():
        path=out/f'ui-unknown-api-{len(result)+1:03d}.md'
        data=(header+''.join(lines)).encode('utf-8')
        if len(data)>1_048_576:
            raise ValueError('unknown appendix exceeds 1 MiB')
        path.write_bytes(data)
        result.append({'path':path.name,'records':len(lines),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    for entry in entries:
        issue,why=unknown_issue(entry)
        file,line=first[entry['name']]
        row=f"| `{entry['name']}` | {issue} | `{file}:{line}` | {why} |\n"
        length=len(row.encode('utf-8'))
        if lines and size+length>LIMIT:
            flush()
            lines,size=[],len(header.encode('utf-8'))
        lines.append(row)
        size+=length
    if lines:
        flush()
    return result


def markdown_parts(out,stem,header,rows):
    result,batch,size=[],[],len(header.encode('utf-8'))
    def flush():
        name=f'{stem}-{len(result)+1:03d}.md'
        data=(header+''.join(batch)).encode('utf-8')
        if len(data)>1_048_576:
            raise ValueError(f'Markdown record exceeds 1 MiB: {name}')
        (out/name).write_bytes(data)
        result.append({'path':name,'records':len(batch),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    for row in rows:
        length=len(row.encode('utf-8'))
        if batch and size+length>LIMIT:
            flush()
            batch,size=[],len(header.encode('utf-8'))
        batch.append(row)
        size+=length
    if batch:
        flush()
    return result


def api_markdown(out,entries):
    rows=[]
    for entry in entries:
        arities=sorted({str(a['explicit_arguments'])+(' + tail expansion' if a['last_may_expand'] else '')+(' + implicit self' if a['implicit_self'] else '') for a in entry['arity_patterns']})
        args=sorted({f"{a['operation']} arg{a['position']}={a['type']}" for a in entry['argument_types']})
        returns=[r['usage'] for r in entry['return_types']]
        evidence=next((p['evidence'] for field in ['arity_patterns','argument_types','return_types'] for p in entry[field]),None)
        evidence=evidence or entry['evidence']
        point=f"{evidence['file']}:{evidence['line']}"
        rows.append(f"| `{entry['name']}` | {entry['kind']} | {entry['provider']} | {entry['call_site_count']} | {entry['confidence']} | {'; '.join(arities) or 'n/a'} | {'; '.join(args) or 'n/a'} | {'; '.join(returns) or 'field; value type in JSON'} | `{point}` |\n")
    return markdown_parts(out,'ui-api-table','# C0 — complete API name and signature index\n\nDERIVED refers to observed usage only; semantics and unproved ownership remain UNKNOWN. Counts are static call expressions. Every referring file, per-type evidence and exact site are in the JSON shards linked by [ui-api-catalog.json](ui-api-catalog.json).\n\n| API | Kind | Provider | Calls | Confidence | Arity expressions | Argument constraints | Return constraints | Example evidence |\n|---|---|---|---:|---|---|---|---|---|\n',rows)


def xml_markdown(out,types,resources):
    rows=[]
    for t in types:
        text=f"\n## {t['name']}\n\nDERIVED: {t['frequency']} elements in {len(t['files'])} files. Runtime semantics UNKNOWN.\n\nObserved Lua methods: "+(', '.join('`'+m['name']+'`' for m in t['lua_methods']) or 'No typed call-site link established')+'.\n\n| Attribute | Frequency | Observed grammar frequencies | Examples |\n|---|---:|---|---|\n'
        for attr,a in sorted(t['attributes'].items()):
            grammar='; '.join(f'{g}: {n}' for g,n in a['grammars'].items())
            examples='; '.join('`'+v['value'].replace('|','\\|').replace('\n',' ')+'`' for v in a['values'][:3])
            text+=f"| `{attr}` | {a['frequency']} | {grammar} | {examples} |\n"
        rows.append(text)
    schema=markdown_parts(out,'ui-xml-schema','# C0 — complete Context element/attribute grammar index\n\nAll observations DERIVED, native interpretation UNKNOWN. Examples are bounded; every observed value and its source evidence is retained in the XML JSON shards. Structural/template elements are not proof of constructible native control classes.\n',rows)
    resource_rows=[]
    for r in resources:
        escaped=r['name'].replace('|','\\|')
        resource_rows.append(f"| {r['category']} | `{escaped}` |\n")
    names=markdown_parts(out,'ui-resource-list','# C0 — referenced resource names\n\nDERIVED literal/XML names only. Computed/database-selected closure and active overlay selection are UNKNOWN. Source references are in ui-resource-names JSON shards. No assets are reproduced.\n\n| Category | Name |\n|---|---|\n',resource_rows)
    return schema,names


def build(corpus, manifest, out):
    guard_destination(out,manifest['roots'])
    out.mkdir(parents=True,exist_ok=True)
    registry=gamecore(corpus)
    types,contexts,resources,xml_gaps,ids,instances,raw_docs=xml_inventory(corpus)
    docs,functions=lua_metadata(corpus)
    entries,sites,excluded,callbacks,includes,gaps,method_types=catalog_lua(docs,functions,registry,ids,instances)
    asset_references(corpus,docs,resources)
    structure=load_structure(corpus,contexts,includes,raw_docs)
    cl1=cl1_reference(corpus,registry)
    entry_rows=finalize_entries(entries)
    lexical_calls=sum(r['call'] for doc in docs.values() for r in doc['refs'])
    included_calls=sum(e['call_site_count'] for e in entry_rows)
    excluded_calls=sum(e['call_site_count'] for e in excluded.values())
    unresolved_calls=sum(g['reason'].startswith('call through') for g in gaps)
    if lexical_calls != included_calls+excluded_calls+unresolved_calls:
        raise AssertionError('every lexical Lua call must have an inventory disposition')
    api={"schema":"c0-ui-api-v1","confidence":"DERIVED","semantics":"UNKNOWN — needs C2",
         "extraction_status":"PARTIAL: static catalog delivered; exhaustive dynamic/scope/include closure not established",
         "counts":{"entries":len(entry_rows),"confidence":dict(Counter(e['confidence'] for e in entry_rows)),
                   "providers":dict(Counter(e['provider'] for e in entry_rows)),"lua_files":len(docs),"sites":len(sites),
                   "gamecore_registration_names":len(registry),"corpus_files":manifest['files_count'],"corpus_bytes":manifest['bytes']},
         "coverage":{"lexical_calls":lexical_calls,"catalogued_calls":included_calls,'reference_only_calls':excluded_calls,
                     'unresolved_local_calls':unresolved_calls,'disposition_sum_checked':True,
                     'boundary':'All lexer-recognized call expressions assigned a disposition; not a proof of Lua parsing, runtime reachability or dynamic API closure.'},
         "source_files":shards(out,'ui-source-files',[{'file':file,'size':row['size'],'encoding':row['encoding'],
              'role':'Lua' if file.endswith('.lua') else 'XML/schema' if file.endswith(('.xml','.ggxml','.modinfo')) else 'SQL' if file.endswith('.sql') else 'reference',
              'confidence':'DERIVED'} for file,row in sorted(corpus.items())]),
         "entries":shards(out,"ui-api-entries",entry_rows),
         "markdown_entries":api_markdown(out,entry_rows),
         "sites":shards(out,"ui-api-sites",sorted(sites,key=lambda s:(s['name'],s['file'],s['line'],s['offset']))),
         "provided_by_gamecore":shards(out,"ui-gamecore-references",list(registry.values())),
         "cl1_reference":cl1,
         "excluded_references":shards(out,"ui-excluded-references",[{**item,'files':sorted(item['files'])} for key,item in sorted(excluded.items())]),
         "callbacks":shards(out,"ui-callbacks",callbacks),"includes":shards(out,"ui-lua-includes",includes),
         "unknown_api_index":render_unknown_index(out,entry_rows,sites),
         "static_analysis_gaps":shards(out,"ui-lua-gaps",gaps)}
    write_json(out/'ui-api-catalog.json',api)
    type_rows=[]
    for tag,entry in sorted(types.items()):
        entry['files']=sorted(entry['files'])
        for attr,a in entry['attributes'].items():
            a['grammars']=dict(sorted(a['grammars'].items()))
            a['values']=[{"value":v,**d} for v,d in sorted(a['values'].items())]
        entry['lua_methods']=[{"name":m,"call_sites":len(e),"evidence":e[:3],"confidence":"DERIVED"} for m,e in sorted(method_types[tag].items())]
        type_rows.append(entry)
    resource_rows=[{"category":cat,"name":name,"confidence":"DERIVED","references":len(evidence),"evidence":evidence[0]}
                   for cat,values in sorted(resources.items()) for name,evidence in sorted(values.items()) if name]
    schema_docs,resource_docs=xml_markdown(out,type_rows,resource_rows)
    linked=defaultdict(set)
    for typ,methods in method_types.items():
        if typ=='Context':
            continue
        for method,evidence in methods.items():
            linked[method].update((e['file'],e['line'],e['offset']) for e in evidence)
    untyped=defaultdict(list)
    for site in sites:
        if site['name'].startswith('Controls.*:') and site['arity'] is not None:
            method=site['name'].split(':',1)[1]
            if (site['file'],site['line'],site['offset']) not in linked[method]:
                untyped[method].append({'file':site['file'],'line':site['line'],'offset':site['offset']})
    xml={"schema":"c0-ui-xml-v1","confidence":"DERIVED","counts":{"control_element_types":len(types),
         "elements":sum(t['frequency'] for t in types.values()),"contexts":len(contexts),"xml_like_files":len(raw_docs),
         "resource_names":len(resource_rows),"strict_xml_diagnostics":len(xml_gaps),
         "rootless_documents":sum(d['root']=='<no root element>' for d in raw_docs.values())},
         "control_types":shards(out,'ui-xml-types',type_rows),"contexts":shards(out,'ui-xml-contexts',contexts),
         "resource_names":shards(out,'ui-resource-names',resource_rows),"diagnostics":xml_gaps,
         "empty_resource_sentinels":[{'category':cat,'references':len(values['']),'evidence':values[''][0],
                                      'confidence':'DERIVED','semantics':'UNKNOWN; empty assignment, not an asset name'} for cat,values in sorted(resources.items()) if '' in values],
         "markdown_schema":schema_docs,"markdown_resources":resource_docs,
         "load_structure":shards(out,'ui-load-structure',[{'kind':k,**row} for k,rows in structure.items() for row in rows]),
         "control_method_sites":shards(out,'ui-control-method-sites',[{'control_type':t,'method':m,**e} for t,methods in sorted(method_types.items()) for m,ev in sorted(methods.items()) for e in ev]),
         "untyped_control_method_calls":[{'method':method,'calls':len(evidence),'confidence':'UNKNOWN','evidence':evidence[:3],
                                         'reason':'No direct XML ID or named-instance type link for these receiver sites.'} for method,evidence in sorted(untyped.items())],
         "instance_names":sorted(instances),"other_document_roots":dict(sorted(Counter(d['root'] for d in raw_docs.values()).items()))}
    xml['rootless_documents']=[{'file':f,'confidence':'DERIVED','semantics':'UNKNOWN — no root/start element; native override/load behavior requires C2'} for f,d in sorted(raw_docs.items()) if d['root']=='<no root element>']
    write_json(out/'ui-xml-catalog.json',xml)
    render_summaries(out,api,xml,entry_rows,type_rows,manifest)
    return api,xml


def render_summaries(out,api,xml,entries,types,manifest):
    lines=["# C0 UI API usage catalog", "", "ANALYST / open corpus only. Generated by `client/tools/ui_catalog.py`.", "",
           "**DERIVED** means an observed name, call expression, argument use, or registration. **UNKNOWN** means runtime semantics or unresolved ownership; C2 must establish it. No entry is a tested client contract.","",
           "The JSON index links bounded shards. Each entry includes all referring files, static call/reference counts, explicit arity patterns (colon self excluded), argument constraints and return-consumer evidence. Sites retain file, one-based line, zero-based character offset, operation and receiver confidence; offsets are in normalized text. No script bodies are reproduced. Namespace spelling/call syntax is preserved; distinct observed forms are not proof of distinct native implementations.","",
           "Counts include all shipped variants, disabled branches and mod files, not execution frequency. `UNKNOWN` receiver calls sharing an observed control method name are retained separately in receiver_evidence; do not treat those as proved controls. A DERIVED entry may contain UNKNOWN arguments, receivers and semantics.","",
           "Gamecore registrations are a conservative union of source branches, not a build-macro evaluation. Their reference shards contain names and source locations only. CL1's 591 additional client-session bindings are DLL work, not client-framework functions. Corpus Lua helpers and standard Lua runtime services are separated from host candidates.","",
           "Static limits: lexical postfix analysis, file-level unambiguous aliases, no execution or full Lua scope/dataflow proof; dynamically constructed names, metatable behavior and conflicting aliases remain UNKNOWN. Resource/data fields are requirements on the exposed environment, not necessarily functions implemented in the exe.","",
           "**C0 status: PARTIAL.** All selected inputs and lexer-recognized calls have been inventoried, but this is not a certified exhaustive runtime API closure. Native namespaces with possible Lua definitions retain those definition locations and UNKNOWN provider ownership. Planning-document read receipts are separate from hash-verified catalog inputs; the changing main-tree mandate does not participate in extraction.","",
           f"Scanned {api['counts']['lua_files']} Lua files; {len(entries)} entries; {api['counts']['sites']} references/call sites. Manifest: {manifest['files_count']} files, {manifest['bytes']} bytes.","",
           "| Provider | Entries |", "|---|---:|"]
    lines.extend(f"| {p} | {n} |" for p,n in sorted(api['counts']['providers'].items()))
    lines += ['', '## Complete Markdown catalog', '', ', '.join(f"[Part {i}]({part['path']})" for i,part in enumerate(api['markdown_entries'],1)), '',
              'Per-API C2 questions: '+', '.join(f"[Part {i}]({part['path']})" for i,part in enumerate(api['unknown_api_index'],1))+'.']
    lines += ["", "## Most-used host API candidates", "", "Ranked by calls with a DERIVED receiver. Unknown-receiver candidates are a separate count; neither is runtime frequency or proof of provider ownership.","", "| API | DERIVED receiver calls | UNKNOWN receiver calls |", "|---|---:|---:|"]
    top=sorted((e for e in entries if e['provider'] in {'client framework','client framework candidate','client event bridge'}),key=lambda e:(-e['derived_receiver_call_sites'],e['name']))[:30]
    lines.extend(f"| `{e['name']}` | {e['derived_receiver_call_sites']} | {e['unknown_receiver_call_sites']} |" for e in top)
    lines += ["", "## Reproduction", "", "Python 3.10+; standard library only. Create a roots JSON mapping the manifest root IDs to local directories/files, or omit --roots to use the recorded owner paths. Use a fresh output directory:", "", "```powershell", "python client/tools/ui_catalog.py --roots roots.json --manifest client/spec/corpus-manifest.json --out host/work/C0/rebuilt", "python -m unittest discover -s client/tools -p test_ui_catalog.py", "```", "", "`--write-manifest` intentionally creates a fresh manifest; ordinary rebuilds verify every catalog input SHA256 before parsing and fail on any drift. Historical planning-reference receipts are not parser inputs. Roots may be relocated without changing relative evidence paths. Outputs are deterministic UTF-8 JSON/Markdown shards, each <= 1 MiB. Rebuilds never delete old unreferenced shards; use a fresh directory for byte comparison. The lifecycle and main C2 handoff documents are authored analysis; the catalogs, signature/schema tables and per-API C2 appendix are generated.", ""]
    (out/'ui-api-catalog.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
    lines=["# C0 UI XML usage catalog","","ANALYST / **DERIVED** from selected open text. Exact defaults, evaluation rules and rendering are **UNKNOWN — needs C2**.","",
           "Control elements are counted only in documents rooted at Context; StyleSheet definitions, ColorAtlas, font metadata and GameData are not mislabelled as controls. Strict XML errors are retained; lexical tags in those files remain observations, not proof the client accepts them.","",
           "Each type shard lists attribute frequencies, observed value grammars, values with file:line evidence, and methods linked by same-stem Lua/XML control ID. This linkage is a candidate under loader precedence; untyped instance/parameter receivers are not assigned to a control type by name alone. Text/tooltip prose is suppressed. XML links retain their source order; same-stem Lua attachment is an inference, not a measured load order.","",
           "Resource shards list names only (plus evidence/counts), including extensions and symbolic setter/XML names. Computed/database-supplied names cannot be enumerated from literals and remain UNKNOWN. No assets are copied or opened.","",
           f"{len(types)} element types; {xml['counts']['elements']} elements; {xml['counts']['contexts']} contexts; {xml['counts']['resource_names']} categorized resource names.","",
           "| Element | Frequency | Attributes | Linked Lua methods |", "|---|---:|---:|---:|"]
    lines.extend(f"| `{t['name']}` | {t['frequency']} | {len(t['attributes'])} | {len(t['lua_methods'])} |" for t in sorted(types,key=lambda t:(-t['frequency'],t['name'])))
    lines += ['', '## Full attribute and resource tables', '', 'Element/attribute grammars: '+', '.join(f"[Part {i}]({part['path']})" for i,part in enumerate(xml['markdown_schema'],1))+'.', '',
              'Referenced resource names: '+', '.join(f"[Part {i}]({part['path']})" for i,part in enumerate(xml['markdown_resources'],1))+'.', '',
              'Untyped control-method calls are explicitly listed in the JSON index. Same-stem IDs, named instance factories and ContextPtr receivers support the typed links; inherited/returned controls and unresolved aliases do not acquire a type by guesswork.']
    lines += ["", "Grammar labels describe the lexical corpus, not accepted ranges: number, percentage, layout-keyword (Full/Auto), tuples, enum letters, symbolic names, localization keys and asset paths. Values such as 0/1 are recorded as numbers; boolean coercion is UNKNOWN.", ""]
    (out/'ui-xml-catalog.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--roots',type=Path,help='JSON root-id -> directory/file; defaults to manifest roots')
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--write-manifest',action='store_true')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    roots=json.loads(args.roots.read_text(encoding='utf-8')) if args.roots else None
    if args.write_manifest:
        if not roots:
            p.error('--write-manifest requires --roots')
        guard_destination(args.manifest,roots)
        guard_destination(args.out,roots)
        manifest=discover(roots)
        args.manifest.parent.mkdir(parents=True,exist_ok=True)
        write_json(args.manifest,manifest)
    else:
        manifest=json.loads(args.manifest.read_text(encoding='utf-8'))
    guard_destination(args.out,roots or manifest['roots'])
    corpus=load_corpus(manifest,roots or manifest['roots'])
    api,xml=build(corpus,manifest,args.out)
    print(json.dumps({'api':api['counts'],'xml':xml['counts']},ensure_ascii=False))


if __name__ == '__main__':
    main()
