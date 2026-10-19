"""Validate contract vector documents, not UI behavior. Stdlib only; no game access.

python client/tools/contract_vectors.py --self-test
python client/tools/contract_vectors.py
python client/tools/contract_vectors.py --suite m4 --self-test
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import struct

FAMILIES = {"C2-" + x for x in (
    "LOAD", "ENV", "LIFETIME", "LAYOUT", "DEFAULTS", "STACK", "TEXT", "LOCALE",
    "STYLE", "TEXTURE", "SCALE", "INPUT", "POPUP", "EVENT", "TIME",
    "GAME-menu", "NET-menu", "MOD-menu", "INSTANCE", "EDIT", "SCROLL",
    "PREGAME-menu", "OPTIONS-menu", "GAMECORE-exposure", "DB", "AUDIO-menu", "TOOLTIP")}
FAMILIES |= {"C4-" + x for x in ("LOAD", "EVENT", "STATE", "MINIMAP", "PROGRESS", "CORE", "TEXTBUTTON")}
FAMILIES |= {"C4-" + x for x in ("PROVIDERS", "SOURCES", "AUTOSIZE", "GLYPHS", "WIDGETS", "ENV")}
FAMILIES |= {"C4-" + x for x in ("EXPORTS", "CONTROL", "ANIMATION", "OPTIONS", "SESSION", "DATA", "PROFILE", "CALLBACKS")}
# C4g addendum: new documents only; retain every existing suite member.
FAMILIES |= {"C4-" + x for x in ("SURFACE", "HANDLES", "MOTION", "UNICODE", "NATIVEUI", "SIGNALS", "SETTINGS", "PROTOCOLS", "RENDERAPI")}
FAMILIES |= {"C5-" + x for x in ("COMMAND", "INPUT", "SELECT", "TURN", "EVENT", "DIRTY", "POPUP", "NOTIFY")}
# C4j addendum: only these new families require the new group checks below.
C4J_FAMILIES = {"C4-ARTREG", "C4-VFS"}
FAMILIES |= C4J_FAMILIES
COMPUTATION = {"C2-" + x for x in (
    "LAYOUT", "STACK", "TEXT", "TEXTURE", "SCALE", "LOCALE", "STYLE", "LOAD", "INSTANCE", "EDIT", "SCROLL",
    "PREGAME-menu", "GAMECORE-exposure", "DB", "TOOLTIP")}
COMPUTATION |= {"C4-PROGRESS", "C4-TEXTBUTTON"}
COMPUTATION |= {"C4-SOURCES", "C4-AUTOSIZE", "C4-GLYPHS", "C4-WIDGETS"}
COMPUTATION |= {"C4-CONTROL", "C4-ANIMATION", "C4-DATA", "C4-PROFILE", "C4-CALLBACKS"}
COMPUTATION |= {"C4-" + x for x in ("SURFACE", "HANDLES", "MOTION", "UNICODE", "NATIVEUI", "SIGNALS", "SETTINGS", "PROTOCOLS", "RENDERAPI")}
COMPUTATION |= {"C5-COMMAND", "C5-TURN", "C5-DIRTY", "C5-NOTIFY"}
COMPUTATION |= C4J_FAMILIES
RULE_ROW = r"^\| (C[245]-[A-Z]+(?:-(?:menu|exposure))?-\d+) \| (CORPUS-public|CORPUS|DATA|BINARY|UNKNOWN) \|"
LIMIT = 1 << 20
# C5c addendum: isolated suite, preserving the existing suite inventories.
C5C_FILES = {
    "c5c-popupq": "C5-POPUPQ", "c5c-endturn": "C5-ENDTURN", "c5c-mode": "C5-MODE",
    "c5c-turnclock": "C7-TURNCLOCK", "c5c-autosave": "C7-AUTOSAVE",
    "c5c-savewrap": "C7-SAVEWRAP", "c5c-loadflow": "C7-LOADFLOW",
}
# C4l addendum: a separate suite leaves every inherited inventory intact.
C4L_FILES = {
    "c4l-richtext": "C4-RICHTEXT", "c4l-world": "C4-WORLDHUD",
    "c4l-gameevents": "C4-GAMEEVENTS", "c4l-session": "C4-SPSESSION",
    "c4l-receivers": "C4-RECEIVERS", "c4l-uniticons": "C4-UNITICONS",
    "c4l-lifecycle": "C4-LIFECYCLE", "c4l-artlabels": "C4-ARTLABELS",
}
# C6h addendum: isolated native-world suite; no inherited inventory changes.
C6H_FILES = {
    "c6h-world": "C6-WORLD", "c6h-camera3d": "C6-CAMERA3D", "c6h-pick3d": "C6-PICK3D",
}
# C5e addendum: isolated diplomacy suite; preserve every inherited vector file.
C5E_FILES = {
    "c5e-diploui": "C5-DIPLOUI", "c5e-diploans": "C5-DIPLOANS",
    "c5e-diploexit": "C5-DIPLOEXIT", "c5e-diplotext": "C5-DIPLOTEXT",
    "c5e-diplocase": "C5-DIPLOCASE",
}
# C4o addendum: isolated analyst suite; every inherited inventory is preserved.
C4O_FILES = {
    "c4o-locale": "C4-LOCALEBRIDGE", "c4o-hudnumbers": "C4-HUDNUMBERS",
    "c4o-modtext": "C4-MODTEXT", "c4o-button": "C4-BUTTONVALUE",
    "c4o-palette": "C4-NAMEDPALETTE", "c4o-unitera": "C4-UNITERA",
    "c4o-tutorial": "C4-TUTORIALSERVICE",
}
# C7c addendum: analyst-only window suite; inherited inventories remain unchanged.
C7C_FILES = {
    "c7c-source": "C7-WINDOWSOURCE", "c7c-saveui": "C7-SAVEUI",
    "c7c-savefiles": "C7-SAVEFILES", "c7c-autosave": "C7-SAVEAUTO",
    "c7c-case": "C7-CASE", "c7c-choice": "C7-CHOICEUI",
    "c7c-splash": "C7-SPLASHUI", "c7c-tail": "C7-MTAIL",
}
# C4q addendum: separate M2-cause suite; inherited files and inventories stay intact.
C4Q_FILES = {
    "c4q-stack": "C4-QSTACK", "c4q-text": "C4-QTEXT", "c4q-bar": "C4-QBAR",
    "c4q-scroll": "C4-QSCROLL", "c4q-texture": "C4-QTEXTURE",
    "c4q-network": "C4-QNETWORK", "c4q-locale": "C4-QLOCALE",
}
# C4s addendum: isolated progress-control suite; inherited inventories unchanged.
C4S_FILES = {
    "c4s-texturebar": "C4-STEXTUREBAR", "c4s-bar": "C4-SBAR",
    "c4s-progress": "C4-SPROGRESS",
}
# C6i addendum: flat analyst documents under spec/3d; inherited inventories stay intact.
C6I_FILES = {"c6i-" + name.lower() + "-vectors": "C6-" + name for name in (
    "TERRAIN3D", "MATERIAL3D", "WATER3D", "RIVERROAD3D", "FOG3D", "FEATURE3D")}
# C6j addendum: isolated composed-height suite; inherited inventories stay intact.
C6J_FILES = {"c6j-worldz": "C6-WORLDZ"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def finite_tree(value):
    if isinstance(value, float):
        require(math.isfinite(value), "non-finite number")
    elif isinstance(value, list):
        for item in value:
            finite_tree(item)
    elif isinstance(value, dict):
        for item in value.values():
            finite_tree(item)


def strings(value, label):
    require(isinstance(value, list) and value and
            all(isinstance(x, str) and x.strip() for x in value), f"{label}: expected nonempty string list")


def validate_document(doc, known_rules, known_assets):
    require(isinstance(doc, dict), "document must be an object")
    required_fields = {"schema", "family", "profile", "vectors"}
    require(required_fields <= set(doc) <= required_fields | {"changelog"}, "document fields")
    if "changelog" in doc:
        strings(doc["changelog"], "changelog")
    require(type(doc["schema"]) is int and doc["schema"] == 1, "schema must be 1")
    family = doc["family"]
    require(isinstance(family, str) and family in FAMILIES, "unknown family")
    require(isinstance(doc["profile"], str) and doc["profile"].strip(), "missing profile")
    vectors = doc["vectors"]
    require(isinstance(vectors, list) and len(vectors) >= (10 if family in COMPUTATION else 3), "too few vectors")
    ids = set()
    for vector in vectors:
        require(isinstance(vector, dict), "vector must be an object")
        required = {"id", "rules", "provenance", "evidence", "assets", "input", "expected"}
        require(required <= set(vector) <= required | {"confidence"}, "vector fields")
        ident = vector["id"]
        require(isinstance(ident, str) and ident.startswith(family + ".") and
                len(ident) > len(family) + 1 and ident not in ids, "invalid/duplicate vector id")
        ids.add(ident)
        strings(vector["rules"], ident + " rules")
        for rule in vector["rules"]:
            require(rule.startswith(family + "-") and rule in known_rules, ident + ": unknown rule")
            require(known_rules[rule] != "UNKNOWN", ident + ": unresolved rule cannot be a passing vector")
        provenance = vector["provenance"]
        require(isinstance(provenance, str) and provenance in {"CORPUS", "CORPUS-public", "DATA", "BINARY"}, ident + ": invalid provenance")
        if provenance == "BINARY":
            confidence = vector.get("confidence")
            require(isinstance(confidence, str) and confidence in {"high", "medium"}, ident + ": binary confidence required")
        else:
            require("confidence" not in vector, ident + ": confidence only applies to BINARY")
        strings(vector["evidence"], ident + " evidence")
        strings(vector["assets"], ident + " assets")
        require(set(vector["assets"]) <= known_assets, ident + ": asset outside family profile candidates")
        inp = vector["input"]
        require(isinstance(inp, dict), ident + ": input must be an object")
        viewport = inp.get("viewport")
        require(isinstance(viewport, list) and len(viewport) == 2 and
                all(type(n) is int and n > 0 for n in viewport), ident + ": physical viewport required")
        scale = inp.get("scale")
        require(type(scale) in (int, float) and math.isfinite(scale) and scale > 0, ident + ": positive scale required")
        require(len(inp) > 2, ident + ": missing stimulus")
        if "xml" in inp:
            # The native dialect permits duplicate attributes. Do not apply strict XML validation.
            require(isinstance(inp["xml"], str) and inp["xml"].strip(), ident + ": XML must be nonempty text")
        if "operations" in inp:
            require(isinstance(inp["operations"], list) and inp["operations"], ident + ": operations required")
            for operation in inp["operations"]:
                require(isinstance(operation, dict) and set(operation) <= {"call", "target", "args"}, ident + ": operation fields")
                require(isinstance(operation.get("call"), str) and operation["call"].strip() and
                        isinstance(operation.get("args"), list), ident + ": operation shape")
                if "target" in operation:
                    require(isinstance(operation["target"], str) and operation["target"].strip(), ident + ": target name")
        require(isinstance(vector["expected"], dict) and vector["expected"], ident + ": missing observable expectation")
        finite_tree(vector)
        serialized = json.dumps(vector, ensure_ascii=False)
        require(not re.search(r"host[/\\]+work[/\\]+analysis|(?:FUN|DAT|UNK)_[0-9a-fA-F]{8}|0x[0-9a-fA-F]{6,}", serialized),
                ident + ": private analysis reference/address")
    if (family in C4J_FAMILIES or family in C4L_FILES.values() or family in C6H_FILES.values()
            or family in C5E_FILES.values() or family in C4O_FILES.values() or family in C4Q_FILES.values()
            or family in C4S_FILES.values() or family in C6I_FILES.values()
            or family in C6J_FILES.values()):
        for rule, provenance in known_rules.items():
            if rule.startswith(family + "-") and provenance != "UNKNOWN":
                covered = [v for v in vectors if rule in v["rules"]]
                require(len(covered) >= 3, rule + ": fewer than three group vectors")
                require(all(v["provenance"] == provenance for v in covered), rule + ": provenance mismatch")
    if family.startswith("C7-") or family in C5C_FILES.values():
        # C7a requires coverage per resolved rule group, not only per family.
        for rule, provenance in known_rules.items():
            if rule.startswith(family + "-") and provenance != "UNKNOWN":
                covered = [v for v in vectors if rule in v["rules"]]
                require(len(covered) >= 3, rule + ": fewer than three group vectors")
                require(all(v["provenance"] == provenance for v in covered), rule + ": provenance mismatch")
    return len(vectors)


def self_test():
    asset = "game/Assets/DLC/Expansion/UI/FrontEnd/MainMenu.xml"
    rules = {f + "-01": "BINARY" for f in FAMILIES}
    documents = []
    for family in sorted(FAMILIES):
        rows = [dict(id=f"{family}.synthetic-{i}", rules=[family + "-01"], provenance="BINARY",
                     confidence="high", evidence=["UI-SYNTHETIC"], assets=[asset],
                     input=dict(viewport=[100,100], scale=2, xml='<Box Size="20,10"/>'),
                     expected=dict(size=[20,10])) for i in range(10 if family in COMPUTATION else 3)]
        doc = dict(schema=1, family=family, profile="synthetic validator test only", vectors=rows)
        validate_document(doc, rules, {asset})
        documents.append(doc)
    mutations = [
        lambda d: d["vectors"][0].pop("confidence"),
        lambda d: d["vectors"][0].update(confidence=["high"]),
        lambda d: d["vectors"][0]["input"].update(scale=0),
        lambda d: d["vectors"][0]["input"].update(viewport=[100,False]),
        lambda d: d["vectors"][0].update(expected={}),
        lambda d: d["vectors"][0].update(expected={"x":float("nan")}),
        lambda d: d["vectors"][0].update(assets=["not-in-M1"]),
        lambda d: d["vectors"][0].update(rules=["C2-TEXT-999"]),
        lambda d: d["vectors"][0].update(provenance="UNKNOWN"),
        lambda d: d["vectors"][0].update(evidence=["host/work/analysis/private"]),
        lambda d: d["vectors"][0]["input"].update(xml=""),
        lambda d: d["vectors"][0]["input"].update(operations=[{"call":"SetHide", "target":17, "args":[True]}]),
        lambda d: d["vectors"][1].update(id=d["vectors"][0]["id"]),
        lambda d: d.update(vectors=d["vectors"][:2]),
        lambda d: d.update(changelog=[]),
        lambda d: d.update(changelog="not a list"),
        lambda d: d.update(changelog=[""]),
    ]
    for mutate in mutations:
        bad = copy.deepcopy(documents[0])
        mutate(bad)
        try:
            validate_document(bad, rules, {asset})
        except ValueError:
            continue
        raise AssertionError("invalid synthetic vector accepted")
    try:
        json.loads('{"schema":1,"schema":2}', object_pairs_hook=unique_object)
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate key accepted")
    extra_rejections = 0
    for doc in documents:
        if doc["family"] in COMPUTATION:
            bad = copy.deepcopy(doc)
            bad["vectors"] = bad["vectors"][:9]
            try:
                validate_document(bad, rules, {asset})
            except ValueError:
                extra_rejections += 1
            else:
                raise AssertionError("computational family accepted fewer than ten vectors")
    unresolved_rules = dict(rules, **{documents[0]["family"] + "-01": "UNKNOWN"})
    try:
        validate_document(documents[0], unresolved_rules, {asset})
    except ValueError:
        extra_rejections += 1
    else:
        raise AssertionError("passing vector references UNKNOWN rule")
    if documents[0]["family"].startswith("C7-") or documents[0]["family"] in C5C_FILES.values():
        group = documents[0]["family"] + "-02"
        group_rules = dict(rules, **{group: "BINARY"})
        for count in (0, 1, 2):
            bad = copy.deepcopy(documents[0])
            for vector in bad["vectors"][:count]:
                vector["rules"].append(group)
            try:
                validate_document(bad, group_rules, {asset})
            except ValueError:
                extra_rejections += 1
            else:
                raise AssertionError("C7 resolved group lacks three vectors")
        good = copy.deepcopy(documents[0])
        for vector in good["vectors"][:3]:
            vector["rules"].append(group)
        validate_document(good, group_rules, {asset})
        bad = copy.deepcopy(good)
        bad["vectors"][0].update(provenance="DATA")
        bad["vectors"][0].pop("confidence")
        try:
            validate_document(bad, group_rules, {asset})
        except ValueError:
            extra_rejections += 1
        else:
            raise AssertionError("C7 vector provenance differs from its rule")
    for doc in documents:
        if (doc["family"] not in C4J_FAMILIES and doc["family"] not in C4L_FILES.values()
                and doc["family"] not in C6H_FILES.values() and doc["family"] not in C5E_FILES.values()
                and doc["family"] not in C4O_FILES.values() and doc["family"] not in C4Q_FILES.values()
                and doc["family"] not in C4S_FILES.values() and doc["family"] not in C6I_FILES.values()):
            continue
        group = doc["family"] + "-02"
        group_rules = dict(rules, **{group: "BINARY"})
        for count in (0, 1, 2, 3):
            example = copy.deepcopy(doc)
            for vector in example["vectors"][:count]:
                vector["rules"].append(group)
            if count == 3:
                validate_document(example, group_rules, {asset})
                example["vectors"][0].update(provenance="DATA")
                example["vectors"][0].pop("confidence")
            try:
                validate_document(example, group_rules, {asset})
            except ValueError:
                extra_rejections += 1
            else:
                raise AssertionError("C4j group coverage/provenance violation accepted")
    rows = "\n".join(f"| {f}-01 | BINARY | UI-AREA | behavior |" for f in sorted(FAMILIES))
    assert dict(re.findall(RULE_ROW, rows, re.M)) == rules
    assert not re.findall(RULE_ROW, "| C2-GAME-menu-extra-01 | BINARY |", re.M)
    assert not re.findall(RULE_ROW, "| C2-GAMECORE-exposure-extra-01 | BINARY |", re.M)
    public = copy.deepcopy(documents[0])
    public["changelog"] = ["C2e: add independently sourced public reference vectors."]
    public["vectors"][0].update(provenance="CORPUS-public", evidence=["https://example.org/spec section 1"])
    public["vectors"][0].pop("confidence")
    public_rules = rules
    if (public["family"].startswith("C7-") or public["family"] in C5C_FILES.values()
            or public["family"] in C4L_FILES.values() or public["family"] in C6H_FILES.values()
            or public["family"] in C5E_FILES.values() or public["family"] in C4O_FILES.values()
            or public["family"] in C4Q_FILES.values() or public["family"] in C4S_FILES.values()
            or public["family"] in C6I_FILES.values() or public["family"] in C6J_FILES.values()):
        # C7 groups use one evidence class consistently in all their vectors.
        public_rules = dict(rules, **{public["family"] + "-01": "CORPUS-public"})
        for vector in public["vectors"]:
            vector.update(provenance="CORPUS-public")
            vector.pop("confidence", None)
    validate_document(public, public_rules, {asset})
    assert re.findall(RULE_ROW, "| C2-TEXTURE-13 | CORPUS-public |", re.M) == [("C2-TEXTURE-13", "CORPUS-public")]
    print(f"PASS: {len(documents)} synthetic family sets; {len(mutations) + 1 + extra_rejections} rejection cases; rule-name parsing. Schema only.")


# C6i addendum: bounded arithmetic checks, not a renderer or asset loader.
def c6i_arithmetic(vector):
    inp, expected = vector["input"], vector["expected"]
    operation = inp.get("operation")
    def f32(value):
        return struct.unpack("<f", struct.pack("<f", value))[0]
    def weights(t):
        require(type(t) in (int, float) and 0 <= t <= 1, "C6i cubic domain")
        return [(1-t)**3/8, (7*t**3-12*t*t+6)/8,
                (-7*t**3+9*t*t+3*t+1)/8, t**3/8]
    if operation in {"cpu_grid", "grid_indices"}:
        width, height = inp["extent" if operation == "cpu_grid" else "dimensions"]
        step = inp["sample_step" if operation == "cpu_grid" else "index_step"]
        require(all(type(x) is int for x in (width, height, step)) and
                1 <= width <= 65 and 1 <= height <= 65 and 1 <= step <= 64, "C6i grid domain")
        if operation == "cpu_grid":
            nx, ny = (width+step-2)//step+1, (height+step-2)//step+1
            require(expected["dimensions"] == [nx, ny] and expected["vertex_count"] == nx*ny and
                    expected["x_samples"] == [min(i*step, width-1) for i in range(nx)] and
                    expected["y_samples"] == [min(i*step, height-1) for i in range(ny)], "C6i CPU grid")
        else:
            indices = []
            for block in range(1, width, 6*step):
                for y in range(1, height, step):
                    for x in range(block, min(block+6*step, width), step):
                        tl, tr = (y-1)*width+x-1, (y-1)*width+min(x+step-1, width-1)
                        bl, br = min(y+step-1, height-1)*width+x-1, min(y+step-1, height-1)*width+min(x+step-1, width-1)
                        indices.extend([br, tr, bl, bl, tr, tl] if x%2 else [br, tr, tl, bl, br, tl])
            digest = hashlib.sha256(struct.pack("<"+"H"*len(indices), *indices)).hexdigest()
            require(expected["index_count"] == len(indices) and expected["triangles"] == len(indices)//3 and
                    expected["first"] == indices[:12] and expected["last"] == indices[-12:] and
                    expected["uint16_le_sha256"] == digest, "C6i grid connectivity")
    elif operation == "bicubic_weights":
        actual = weights(inp["t"])
        require(len(expected["weights"]) == 4 and all(
            math.isclose(a, b, rel_tol=0, abs_tol=0.00001)
            for a, b in zip(actual, expected["weights"])), "C6i cubic weights")
    elif operation == "bicubic_patch":
        heights = inp["heights"]
        require(len(heights) == 4 and all(len(row) == 4 for row in heights), "C6i patch shape")
        u, v = weights(inp["u"]), weights(inp["v"])
        actual = sum(v[j] * sum(u[i]*heights[j][i] for i in range(4)) for j in range(4))
        require(math.isclose(actual, expected["height"], rel_tol=0, abs_tol=0.00001), "C6i patch height")
    elif operation == "forest_batch":
        count = inp["authored_count"]
        require(type(count) is int and 0 <= count <= 10000, "C6i forest count domain")
        actual = math.floor(f32(f32(count)*f32(1/90)) + 0.5)*90
        require(expected["normalized_count"] == actual, "C6i forest batch")
    elif operation == "core_fog":
        actual = 1 if not inp["revealed"] else 0 if inp["visible"] else 2
        require(expected["core_fog"] == actual, "C6i core fog domain")
    elif operation == "atlas_cell":
        index, columns, size = (inp[k] for k in ("portrait_index", "icons_per_row", "icon_size"))
        require(all(type(x) is int for x in (index, columns, size)) and
                index >= 0 and columns > 0 and size > 0, "C6i atlas input")
        row, column = divmod(index, columns)
        require((expected["row"], expected["column"], expected["pixel_origin"]) ==
                (row, column, [column*size, row*size]), "C6i atlas cell")
    else:
        return 0
    return 1


def c6i_self_test():
    examples = [
        ({"operation": "cpu_grid", "extent": [10, 4], "sample_step": 8},
         {"dimensions": [3, 2], "vertex_count": 6, "x_samples": [0, 8, 9], "y_samples": [0, 3]}),
        ({"operation": "grid_indices", "dimensions": [2, 2], "index_step": 1},
         {"index_count": 6, "triangles": 2, "first": [3, 1, 2, 2, 1, 0], "last": [3, 1, 2, 2, 1, 0],
          "uint16_le_sha256": "69d90b2028701d1feeb0e8d15fddda99c72ca7baf30b4dc700031f7016854e63"}),
        ({"operation": "bicubic_weights", "t": 0.5}, {"weights": [0.015625, 0.484375, 0.484375, 0.015625]}),
        ({"operation": "bicubic_patch", "heights": [[12]*4 for _ in range(4)], "u": 0.25, "v": 0.75}, {"height": 12}),
        ({"operation": "forest_batch", "authored_count": 45}, {"normalized_count": 90}),
        ({"operation": "core_fog", "revealed": True, "visible": False}, {"core_fog": 2}),
        ({"operation": "atlas_cell", "portrait_index": 15, "icons_per_row": 4, "icon_size": 64},
         {"row": 3, "column": 3, "pixel_origin": [192, 192]}),
    ]
    for inp, expected in examples:
        c6i_arithmetic({"input": inp, "expected": expected})
        bad = copy.deepcopy(expected)
        key = next(iter(bad))
        bad[key] = [0, 0, 0, 0] if isinstance(bad[key], list) else bad[key] + 1
        try:
            c6i_arithmetic({"input": inp, "expected": bad})
        except ValueError:
            continue
        raise AssertionError("C6i incorrect arithmetic accepted")
    print(f"PASS: C6i {len(examples)} arithmetic examples and {len(examples)} incorrect-result rejections. No renderer.")


def validate_c6i(spec):
    spec /= "3d"
    def read(name):
        require(re.fullmatch(r"c6i-[a-z0-9-]+\.json", name), "C6i catalog filename")
        path = spec / name
        require(path.stat().st_size <= LIMIT, name + ": exceeds 1 MiB")
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    manifest = read("c6i-map-render.json")
    catalog_names = {name for group in manifest["catalogs"].values() for name in group}
    require(catalog_names == {row["path"] for row in manifest["catalog_integrity"]}, "C6i catalog inventory")
    for row in manifest["catalog_integrity"]:
        read(row["path"])
        canonical = (spec / row["path"]).read_text(encoding="utf-8").encode("utf-8")
        require(len(canonical) == row["bytes"] and hashlib.sha256(canonical).hexdigest() == row["sha256"],
                row["path"] + ": catalog digest mismatch")
    assets = {row["path"] for name in manifest["catalogs"]["asset_identities"] for row in read(name)["files"]}
    for name in manifest["catalogs"]["asset_requests"]:
        for row in read(name)["requests"]:
            require(set(row["candidates"]) <= assets and (row["winner"] is None or
                    row["winner"] in row["candidates"]), "C6i asset candidate reference")
    rules = dict(re.findall(RULE_ROW, (spec / "c6i-contract.md").read_text(encoding="utf-8"), re.M))
    declared = [r for f in manifest["families"] for r in f["rules"]]
    require(rules == {r["id"]: r["provenance"] for r in declared}, "C6i manifest/contract rules")
    require(len(rules) == manifest["rule_count"], "C6i rule count")
    for rule in declared:
        if rule["provenance"] == "BINARY":
            require(len(set(rule["derivations"])) >= 2, "C6i binary derivations")
        if rule["provenance"] == "UNKNOWN":
            require(rule["proposal"].startswith("A6-C6I-"), "C6i UNKNOWN proposal")
    paths = sorted(spec.glob("c6i-*-vectors.json"))
    require({p.stem for p in paths} == set(C6I_FILES), "C6i family inventory")
    total = arithmetic = 0
    family_counts, rule_counts = {}, dict.fromkeys(rules, 0)
    for path in paths:
        doc = read(path.name)
        require(doc["family"] == C6I_FILES[path.stem], "C6i family/filename mismatch")
        count = validate_document(doc, rules, assets)
        arithmetic += sum(c6i_arithmetic(v) for v in doc["vectors"])
        total += count
        family_counts[doc["family"]] = count
        for vector in doc["vectors"]:
            for rule in set(vector["rules"]):
                rule_counts[rule] += 1
        print(f"{path.stem}: {count} vectors")
    require(total == manifest["vector_count"], "C6i vector count")
    coverage = read("c6i-vector-coverage.json")
    require(coverage["families"] == family_counts and coverage["total_vectors"] == total and
            coverage["rules"] == [{"rule": r["id"], "provenance": r["provenance"],
                                  "vectors": rule_counts[r["id"]]} for r in declared], "C6i coverage ledger")
    print(f"PASS: {len(paths)} families, {total} vectors; {arithmetic} bounded arithmetic cases. "
          "Catalog hashes/references and schema checked; native rendering NOT RUN.")


C5P_STATUS = {"BINARY", "UNKNOWN"}


def c5p_check(doc):
    """C5p isolated suite: producer rows and their implementer vectors (schema only)."""
    require(doc.get("schema") == 1 and doc.get("task") == "C5p", "C5p header")
    require(re.fullmatch(r"[0-9a-f]{64}", doc.get("exe_sha256", "")), "C5p exe identity")
    rows = {r["id"]: r for r in doc["rows"]}
    require(len(rows) == len(doc["rows"]), "C5p duplicate row")
    for r in doc["rows"]:
        require(r["status"] in C5P_STATUS, r["id"] + ": status")
        require(r["evidence"] and all(isinstance(e, str) and e for e in r["evidence"]), r["id"] + ": evidence")
        require(isinstance(r["control_flow"], str) and r["control_flow"].strip(), r["id"] + ": control flow")
        if r["status"] == "UNKNOWN":
            require(r.get("boundary", "").strip(), r["id"] + ": UNKNOWN needs a boundary")
        else:
            require(len(r["evidence"]) >= 2, r["id"] + ": BINARY needs two derivations")
    bits = [d["bit"] for d in doc["dirty_table"]]
    require(bits == list(range(37)), "C5p dirty table must cover InterfaceDirtyBits 0..36")
    require(set(doc["flush_order_bits"]) <= set(bits), "C5p flush order bits")
    covered = set()
    for v in doc["vectors"]:
        require(v["rows"] and set(v["rows"]) <= set(rows), v["id"] + ": unknown row")
        require(all(rows[x]["status"] == "BINARY" for x in v["rows"]), v["id"] + ": vector on UNKNOWN row")
        require(type(v["arity"]) is int and v["arity"] >= 0 and isinstance(v["order"], str) and v["order"], v["id"] + ": shape")
        covered |= set(v["rows"])
    require({k for k, r in rows.items() if r["status"] == "BINARY"} <= covered, "C5p BINARY row without vector")
    c = doc["counts"]
    require(c == {"rows": len(rows), "binary": sum(r["status"] == "BINARY" for r in rows.values()),
                  "unknown": sum(r["status"] == "UNKNOWN" for r in rows.values()), "vectors": len(doc["vectors"])}, "C5p counts")
    require(not re.search(r"(?:FUN|DAT|UNK)_[0-9a-fA-F]{8}|0x[0-9a-fA-F]{6,}|host[/\\]+work[/\\]+analysis",
                          json.dumps(doc)), "C5p private address/reference")
    return len(rows), len(doc["vectors"])


def validate_c5p(spec, self_test_only=False):
    path = spec / "c5p-event-producers.json"
    require(path.stat().st_size <= LIMIT, "C5p json exceeds 1 MiB")
    doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if self_test_only:
        for mutate in (lambda d: d["rows"][0].update(status="GUESS"), lambda d: d["dirty_table"].pop(),
                       lambda d: d["vectors"][0].update(rows=["C5P-NOPE"]), lambda d: d["counts"].update(rows=0),
                       lambda d: d["rows"][-1].update(boundary="") if d["rows"][-1]["status"] == "UNKNOWN" else d["counts"].update(vectors=-1)):
            bad = copy.deepcopy(doc)
            mutate(bad)
            try:
                c5p_check(bad)
            except ValueError:
                continue
            raise AssertionError("C5p bad document accepted")
        print("PASS: C5p 5 corrupted documents rejected.")
        return
    rows, vectors = c5p_check(doc)
    print(f"PASS: C5p {rows} producer rows, {vectors} vectors. Schema/references only; client NOT RUN.")
def validate_c6j(spec):
    # Schema/manifest consistency only; values are analyst computations, not native captures.
    manifest_path = spec / "c6j-height.json"
    require(manifest_path.stat().st_size <= LIMIT, "c6j-height.json: exceeds 1 MiB")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    for name in ("K1", "blend_offset_c", "cleared_weight"):
        constant = manifest["constants"][name]
        require(struct.pack("<f", constant["value"]) == struct.pack("<I", int(constant["f32_bits"], 16)),
                "C6j " + name + ": float value/bits mismatch")
    rules = dict(re.findall(RULE_ROW, (spec / "c6j-height.md").read_text(encoding="utf-8"), re.M))
    declared = [r for f in manifest["families"] for r in f["rules"]]
    require(rules and rules == {r["id"]: r["provenance"] for r in declared}, "C6j manifest/contract rules")
    require(manifest["rule_count"] == len(rules) and
            manifest["resolved_rule_count"] == sum(v != "UNKNOWN" for v in rules.values()), "C6j rule counts")
    assets = {row["path"] for row in manifest["files"]}
    require(all(re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) for row in manifest["files"]), "C6j file hashes")
    for plot in manifest["seven_plots"]:
        # Decision 130: an unresolved loaded height stays null; no constant may stand in for it.
        require(plot["z"] is None and plot["raw16"] is None and plot["world"][2] is None and plot["world"][3] == 1,
                plot["name"] + ": unresolved Z must stay null")
    require(len(manifest["seven_plots"]) == 7, "C6j seven owner tuples")
    paths = sorted((spec / "contract-vectors").glob("c6j-*.json"))
    require({p.stem for p in paths} == set(C6J_FILES), "C6j family inventory")
    total = 0
    for path in paths:
        require(path.stat().st_size <= LIMIT, str(path) + ": exceeds 1 MiB")
        doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        require(doc["family"] == C6J_FILES[path.stem], "C6j family/filename mismatch")
        count = validate_document(doc, rules, assets)
        require({r: [v["id"] for v in doc["vectors"] if r in v["rules"]] for r in rules} ==
                manifest["vectors_per_rule"], "C6j vector ledger")
        total += count
        print(f"{path.stem}: {count} vectors")
    require(total == manifest["vector_count"], "C6j vector count")
    print(f"PASS: {len(paths)} family, {total} vectors, {len(rules)} rules; seven owner Z values null. "
          "Schema/references only; native terrain NOT RUN.")


# C4v addendum: isolated text/font suite; inherited suites and inventories unchanged.
C4V_STATUS = {"BINARY", "DATA", "CORPUS", "UNKNOWN"}


def c4v_check(doc, table):
    """C4v rows (C4-TEXT) and their vectors: schema, hashes and cross-references only."""
    require(doc.get("schema") == 1 and doc.get("task") == "C4v", "C4v header")
    for key in ("exe_sha256", "lua_dll_sha256"):
        require(re.fullmatch(r"[0-9a-f]{64}", doc.get(key, "")), "C4v " + key)
    rows = {r["id"]: r for r in doc["rows"]}
    require(len(rows) == len(doc["rows"]) and rows, "C4v duplicate/empty rows")
    require(table == {k: r["status"] for k, r in rows.items()}, "C4v contract table differs from JSON rows")
    aliases = set(doc["aliases"])
    for r in doc["rows"]:
        require(r["status"] in C4V_STATUS, r["id"] + ": status")
        require(r["evidence"] and all(isinstance(e, str) and e for e in r["evidence"]), r["id"] + ": evidence")
        require(isinstance(r["rule"], str) and r["rule"].strip() and type(r["moves_p2"]) is bool, r["id"] + ": rule/moves_p2")
        if r["status"] == "UNKNOWN":
            require(r.get("boundary", "").strip(), r["id"] + ": UNKNOWN needs a boundary")
        if r["status"] == "BINARY":
            require(len(r["evidence"]) >= 2 and any(e.split()[0] in aliases for e in r["evidence"]), r["id"] + ": BINARY needs an alias and two derivations")
    for name, font in doc["fonts"].items():
        require(re.fullmatch(r"[0-9a-f]{64}", font["sha256"]) and font["records"] > 0, name + ": font identity")
    require(doc["pages"]["entries"] and all(re.fullmatch(r"[0-9a-f]{64}", p["sha256"]) for p in doc["pages"]["entries"].values()), "C4v page hashes")
    ids, covered = set(), set()
    for v in doc["vectors"]:
        require(v["id"] not in ids and v["id"].startswith("c4v."), v["id"] + ": vector id")
        ids.add(v["id"])
        require(v["rows"] and set(v["rows"]) <= set(rows), v["id"] + ": unknown row")
        require(all(rows[x]["status"] != "UNKNOWN" for x in v["rows"]), v["id"] + ": vector on UNKNOWN row")
        require(isinstance(v["input"], dict) and isinstance(v["expected"], dict) and v["expected"], v["id"] + ": shape")
        covered |= set(v["rows"])
    require({k for k, r in rows.items() if r["status"] != "UNKNOWN"} <= covered, "C4v settled row without vector")
    c = doc["counts"]
    require(c == {"rows": len(rows), **{s.lower(): sum(r["status"] == s for r in rows.values()) for s in ("BINARY", "DATA", "CORPUS", "UNKNOWN")},
                  "vectors": len(doc["vectors"]), "moves_p2": sum(r["moves_p2"] for r in rows.values())}, "C4v counts")
    require(not re.search(r"(?:FUN|DAT|UNK)_[0-9a-fA-F]{8}|0x[0-9a-fA-F]{6,}|host[/\\]+work[/\\]+analysis", json.dumps(doc)), "C4v private address/reference")
    return len(rows), len(doc["vectors"])


def validate_c4v(spec, self_test_only=False):
    path = spec / "c4v-text.json"
    require(path.stat().st_size <= LIMIT, "C4v json exceeds 1 MiB")
    doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    table = dict(re.findall(r"^\| (C4-TEXT-\d+) \| (BINARY|DATA|CORPUS|UNKNOWN) \|", (spec / "contracts/C4-TEXT.md").read_text(encoding="utf-8"), re.M))
    if self_test_only:
        unknown = next(r for r in doc["rows"] if r["status"] == "UNKNOWN")
        for mutate in (lambda d: d["rows"][0].update(status="GUESS"), lambda d: d["vectors"][0].update(rows=["C4-TEXT-99"]),
                       lambda d: d["counts"].update(rows=0), lambda d: d["rows"][d["rows"].index(unknown)].update(boundary=""),
                       lambda d: d["vectors"][0].update(rows=[unknown["id"]]), lambda d: d["fonts"][next(iter(d["fonts"]))].update(sha256="0"),
                       lambda d: d["aliases"].update(X="see 0x00504030")):
            bad = copy.deepcopy(doc)
            mutate(bad)
            try:
                c4v_check(bad, table)
            except ValueError:
                continue
            raise AssertionError("C4v bad document accepted")
        print("PASS: C4v 7 corrupted documents rejected.")
        return
    rows, vectors = c4v_check(doc, table)
    print(f"PASS: C4v {rows} C4-TEXT rows, {vectors} vectors. Schema/references only; client NOT RUN.")


def a6_check(doc, source_plots):
    """Run 5c obtained private dumps, not a qualified world-height source."""
    require(doc.get("schema") == "A6-r5-world-measurements-1" and
            doc.get("status") == "PARTIAL" and doc.get("run") == "5c" and
            doc.get("game_launched") is True, "A6 run 5c partial header")
    require(doc["computer_use"]["gate"] == "PASS" and
            doc["crash_dialogs_closed"] == 2 and
            doc["game_exit"] == "ALL_EXITED; attempt 2 normal, attempts 1 and 3 crash",
            "A6 observed game disposition")
    finite_tree(doc)
    require(doc["capture_options"] == {
        "ref_all_resources": False, "soft_memory_limit": 0, "allow_fullscreen": True,
        "callstacks": False, "hook_children": True, "verify_buffer_access": False,
        "api_validation": False}, "A6 capture options")
    attempts = doc["attempts"]
    require([(a["attempt"], a["renderdoc"], a["exit_code"], a["gpu_captures"])
             for a in attempts] == [(1, True, -529697949, 0), (2, False, 0, 0),
                                   (3, True, -1073741819, 0)], "A6 attempt outcomes")
    require([a["crash"]["button"] if a["crash"] else None for a in attempts] ==
            ["OK", None, "OK"], "A6 own-button crash closure")
    require(doc["idle_observation"]["turn"] == 129 and
            doc["idle_observation"]["date"] == "775 BC" and
            doc["idle_observation"]["end_turn_clicked"] is False,
            "A6 idle state must not be relabelled T128")
    require(doc["idle_png"]["sha256"] ==
            "23ae776e190e24afd6212701a7884ccac4837b0cb5eb704f5d9cf082dcf145cf",
            "A6 idle PNG identity")
    dumps = doc["d1_dumps"]
    require([(d["file"], d["size"], d["sha256"]) for d in dumps] == [
        ("r5c-T128-idle-1.dmp", 2976301356,
         "196b9e0bcb541dc42cb5c18c47fb6566fa0047cda289f05b955bc13072535412"),
        ("r5c-T128-idle-2.dmp", 2977609132,
         "7e0896e93318acbaddf78bd1bb6c45cb6916b686d0e7448285c25f25fcf28d82")],
        "A6 D1 artifact identities")
    for dump in dumps:
        require(set(dump) == {"file", "size", "sha256", "module_names"} and
                all(re.fullmatch(r"[\w .()-]+\.(dll|exe|drv|asi|flt)", n, re.IGNORECASE)
                    for n in dump["module_names"]), "A6 private dump metadata leaked")
        require({"CivilizationV_DX11.exe", "CvGameCore_Expansion2.dll", "d3dx9_42.dll"}
                <= set(dump["module_names"]), "A6 required module names")
    expected_phases = {
        "B1": "ATTEMPTED: two RenderDoc load crashes; zero GPU frames",
        "B2": "OBSERVED UNHOOKED: France; no GPU capture",
        "B3": "PARTIAL UNHOOKED: Back, REFUSE, T129 idle PNG and two D1 dumps",
        "B4": "OBSERVED UNHOOKED: F10 strategic and 3D return; no GPU capture",
        "B5": "RUN UNHOOKED: Yes to exit without saving; exit 0", "B6": "NOT RUN",
        **{f"C{i}": "NOT RUN" for i in range(1, 6)}, "A": "NOT RUN"}
    require(doc["phases"] == expected_phases, "A6 phase claim without capture")
    for key in ("captures", "height_resources", "measured_vectors", "resolved_rules"):
        require(doc[key] == [], "A6 unsupported " + key)
    for key in ("camera", "rome_banner", "strategic_view"):
        require(doc[key] is None, "A6 unobserved " + key)
    require(doc["raster"] == {"dimensions": None, "format": None,
                             "decoded_raw16_sha256": None, "plot_count": 0}, "A6 missing raster")
    require(doc["repeatability"] == {"result": "NOT RUN", "load1_sha256": None,
                                    "load2_sha256": None}, "A6 unmeasured repeatability")
    plots = doc["seven_plots"]
    expected = {tuple(p["grid"]): p for p in source_plots}
    require(len(plots) == len(expected) == 7 and
            {tuple(p["grid"]) for p in plots} == set(expected), "A6 seven plot identities")
    require(doc["analytical_xy_tolerance"] == 0.003, "A6 analytical tolerance")
    for plot in plots:
        source = expected[tuple(plot["grid"])]
        require(plot["xy"] == source["world"][:2] and
                plot["height_index_model"] == source["height_index_model"], "A6 model source drift")
        require(all(plot[k] is None for k in ("raw16", "z", "capture_id")) and
                plot["provenance"] == "NOT MEASURED" and plot["height_kind"] == "UNRESOLVED",
                "A6 invented plot measurement")


def validate_a6(spec, self_test_only=False):
    path = spec / "r5-a6-world-measurements.json"
    require(path.stat().st_size <= LIMIT, "A6 json exceeds 1 MiB")
    doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    source = json.loads((spec / "c6j-height.json").read_text(encoding="utf-8"))["seven_plots"]
    a6_check(doc, source)
    if self_test_only:
        mutations = (
            lambda d: d["seven_plots"][0].update(z=12),
            lambda d: d["seven_plots"][0].update(raw16=15423),
            lambda d: d["seven_plots"][0].update(provenance="MEASURED"),
            lambda d: d["seven_plots"][0].update(xy=[0, 0]),
            lambda d: d["seven_plots"].pop(),
            lambda d: d["captures"].append({"id": "invented"}),
            lambda d: d["resolved_rules"].append("C6-WORLD-09"),
            lambda d: d["phases"].update(B3="RUN"),
            lambda d: d["raster"].update(plot_count=19588),
            lambda d: d["repeatability"].update(result="EQUAL"),
            lambda d: d.update(camera={"near": 50}),
            lambda d: d.update(game_launched=False),
            lambda d: d["computer_use"].update(gate="BLOCKED"),
            lambda d: d["attempts"][0].update(exit_code=0),
            lambda d: d.update(game_exit="NORMAL"),
            lambda d: d["idle_observation"].update(turn=128),
            lambda d: d["d1_dumps"][0].update(size=1),
            lambda d: d["d1_dumps"][1].update(sha256="0" * 64),
            lambda d: d["d1_dumps"][0].update(base="private address"),
            lambda d: d["d1_dumps"][0]["module_names"].append("module.dll+offset"),
            lambda d: d["capture_options"].update(ref_all_resources=True),
            lambda d: d["attempts"][1].update(renderdoc=True),
            lambda d: d.update(crash_dialogs_closed=1),
        )
        for mutate in mutations:
            bad = copy.deepcopy(doc)
            mutate(bad)
            try:
                a6_check(bad, source)
            except ValueError:
                continue
            raise AssertionError("A6 unsupported measurement accepted")
        print(f"PASS: A6 {len(mutations)} corrupted reports rejected; no measured vectors.")
        return
    print("PASS: A6 run 5c partial-result integrity; 2 D1 artifacts, 7 null heights, "
          "0 measured vectors; native world NOT MEASURED.")


def main():
    global FAMILIES, COMPUTATION, RULE_ROW
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--suite", choices=("c2", "3d", "sv", "m4", "c5c", "c4l", "c6h", "c5e", "c4o", "c7c", "c4q", "c4s", "c6i", "c5p", "c6j", "c4v", "a6", "c6k", "c6n", "c6m", "c6o", "c6p", "c6q", "c6r", "c6s", "c6t", "c6u", "c6v", "c6w", "c6x", "c6z"), default="c2")
    args = parser.parse_args()
    if args.suite == "c6z":
        from c6z_coverage_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6x":
        from c6x_height_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6w":
        from c6w_class_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6v":
        from c6v_sample_check import validate
        print(json.dumps(validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)))
        return
    if args.suite == "c6t":
        from c6t_delta_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6u":
        from c6u_coast_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6r":
        from c6r_order_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6s":
        from c6s_scalar_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6p":
        from c6p_inputs_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6q":
        from c6q_routing_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6o":
        from c6o_scheduling_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6m":
        from c6m_placement_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6n":
        from c6n_camera_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c6k":
        from c6k_table_check import validate
        validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "a6":
        validate_a6(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "3d":
        FAMILIES = {"S1-" + x for x in ("GRANNY", "MESH", "SKELETON", "ANIMATION", "PLOT", "HEX", "TERRAIN", "MATERIAL")}
        COMPUTATION = FAMILIES.copy()
        RULE_ROW = RULE_ROW.replace("C[245]-", "(?:C[245]|S1)-")
    elif args.suite == "sv":
        FAMILIES = {"C6-" + x for x in ("VIEW", "PLOT", "HEX", "ART", "LAYERS", "INPUT", "PATH")}
        COMPUTATION = {"C6-PLOT", "C6-HEX", "C6-ART", "C6-LAYERS"}
        # C6c adds terrain/camera/pipeline families; the original SV vectors remain intact.
        FAMILIES |= {"C6-TERRAIN", "C6-PIPELINE", "C6-CAMERA"}
        COMPUTATION |= {"C6-TERRAIN", "C6-PIPELINE", "C6-CAMERA"}
        # C6e adds only new families; all previous SV documents retain their vectors.
        c6e_families = {"C6-" + x for x in ("UNITS", "CITIES", "RIVERS", "ROUTES", "BORDERS", "FOG", "GRID", "PICK")}
        FAMILIES |= c6e_families
        COMPUTATION |= c6e_families
        RULE_ROW = RULE_ROW.replace("C[245]-", "C[2456]-")
    elif args.suite == "m4":
        FAMILIES = {"C7-" + x for x in ("CHOICE", "POPUP", "DIPLO", "TURN", "NOTIFY", "UNIT", "SAVE", "RELOAD", "TIMER")}
        COMPUTATION = {"C7-" + x for x in ("POPUP", "TURN", "NOTIFY", "SAVE", "TIMER")}
        RULE_ROW = RULE_ROW.replace("C[245]-", "C[2457]-")
    elif args.suite == "c5c":
        FAMILIES = set(C5C_FILES.values())
        COMPUTATION = FAMILIES.copy()
        RULE_ROW = RULE_ROW.replace("C[245]-", "C[2457]-")
    elif args.suite == "c4l":
        FAMILIES = set(C4L_FILES.values())
        COMPUTATION = FAMILIES.copy()
    elif args.suite == "c6h":
        FAMILIES = set(C6H_FILES.values())
        COMPUTATION = FAMILIES.copy()
        RULE_ROW = RULE_ROW.replace("C[245]-[A-Z]+", "(?:C[245]-[A-Z]+|C6-(?:WORLD|CAMERA3D|PICK3D))")
    elif args.suite == "c5e":
        FAMILIES = set(C5E_FILES.values())
        COMPUTATION = FAMILIES.copy()
    elif args.suite == "c4o":
        FAMILIES = set(C4O_FILES.values())
        COMPUTATION = FAMILIES.copy()
    elif args.suite == "c7c":
        FAMILIES = set(C7C_FILES.values())
        COMPUTATION = FAMILIES.copy()
        RULE_ROW = RULE_ROW.replace("C[245]-", "C[2457]-")
    elif args.suite == "c4q":
        FAMILIES = set(C4Q_FILES.values())
        COMPUTATION = FAMILIES.copy()
    elif args.suite == "c4s":
        FAMILIES = set(C4S_FILES.values())
        COMPUTATION = FAMILIES.copy()
    elif args.suite == "c6i":
        FAMILIES = set(C6I_FILES.values())
        COMPUTATION = FAMILIES.copy()
        RULE_ROW = RULE_ROW.replace("C[245]-[A-Z]+", "(?:C[245]-[A-Z]+|C6-[A-Z]+3D)")
    if args.suite == "c4v":
        validate_c4v(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    if args.suite == "c5p":
        validate_c5p(Path(__file__).resolve().parents[1] / "spec", args.self_test)
        return
    elif args.suite == "c6j":
        FAMILIES = set(C6J_FILES.values())
        COMPUTATION = FAMILIES.copy()
        RULE_ROW = RULE_ROW.replace("C[245]-[A-Z]+", "(?:C[245]-[A-Z]+|C6-WORLDZ)")
    if args.self_test:
        self_test()
        if args.suite == "c6i":
            c6i_self_test()
        return
    spec = Path(__file__).resolve().parents[1] / "spec"
    if args.suite == "c6i":
        validate_c6i(spec)
        return
    if args.suite == "c6j":
        validate_c6j(spec)
        return
    if args.suite == "3d":
        spec /= "3d"
    prefix = {"3d": "S1", "sv": "C6", "c2": "C[245]", "m4": "C7", "c5c": "c5c", "c4l": "c4l", "c6h": "c6h", "c5e": "c5e", "c4o": "c4o", "c7c": "c7c", "c4q": "c4q", "c4s": "c4s"}[args.suite]
    rules = {}
    for path in (spec / "contracts").glob(f"{prefix}-*.md"):
        rules.update(re.findall(RULE_ROW, path.read_text(encoding="utf-8"), re.M))
    manifest_name = {"3d": "assets.json", "sv": "sv-assets.json", "c2": "m1-main-menu-assets.json", "m4": "c7a-source-identities.json", "c5c": "c5c-turnflow.json", "c4l": "c4l-sources.json", "c6h": "c6h-world-basis.json", "c5e": "c5e-diplo.json", "c4o": "c4o-sources.json", "c7c": "c7c-families.json", "c4q": "c4q-families.json", "c4s": "c4s-families.json"}[args.suite]
    manifest = json.loads((spec / manifest_name).read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    assets = {row["path"] for row in manifest["files"]}
    if args.suite == "c5c":
        require(rules == {r["id"]: r["provenance"] for f in manifest["families"] for r in f["rules"]},
                "C5c manifest/contract rule mismatch")
    if args.suite == "c4l":
        require(rules == {r["id"]: r["provenance"] for f in manifest["families"] for r in f["rules"]},
                "C4l manifest/contract rule mismatch")
    if args.suite == "c6h":
        require(rules == {r["id"]: r["provenance"] for f in manifest["families"] for r in f["rules"]},
                "C6h manifest/contract rule mismatch")
    if args.suite == "c5e":
        require(rules == {r["id"]: r["provenance"] for f in manifest["families"] for r in f["rules"]},
                "C5e manifest/contract rule mismatch")
    if args.suite == "c4o":
        require(rules == {r["id"]: r["provenance"] for f in manifest["families"] for r in f["rules"]},
                "C4o manifest/contract rule mismatch")
    if args.suite == "c7c":
        require(rules == {r["id"]: r["provenance"] for f in manifest["families"] for r in f["rules"]},
                "C7c manifest/contract rule mismatch")
    if args.suite == "c4q":
        require(rules == {r["id"]: r["provenance"] for f in manifest["families"] for r in f["rules"]},
                "C4q manifest/contract rule mismatch")
    if args.suite == "c4s":
        require(rules == {r["id"]: r["provenance"] for f in manifest["families"] for r in f["rules"]},
                "C4s manifest/contract rule mismatch")
    if args.suite == "sv":
        assets |= {row["path"] for row in manifest["inputs"]}
        source_profile = json.loads((spec / "sv-source-profile.json").read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        assets |= {row["path"] for row in source_profile["source_files"]}
        c6c_profile = json.loads((spec / "c6c-source-profile.json").read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        assets |= {row["path"] for row in c6c_profile["source_files"]}
        c6e_profile = json.loads((spec / "c6e-source-profile.json").read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        assets |= {row["path"] for row in c6e_profile["source_files"]}
    m2_assets = set()
    if args.suite == "c2":
        m2_manifest = json.loads((spec / "m2-hud-assets.json").read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        m2_assets = {row["path"] for row in m2_manifest["files"]}
    paths = sorted((spec / "contract-vectors").glob(f"{prefix}-*.json"))
    require({p.stem for p in paths} == (set(C4S_FILES) if args.suite == "c4s" else set(C4Q_FILES) if args.suite == "c4q" else set(C7C_FILES) if args.suite == "c7c" else set(C4O_FILES) if args.suite == "c4o" else set(C5E_FILES) if args.suite == "c5e" else set(C6H_FILES) if args.suite == "c6h" else set(C4L_FILES) if args.suite == "c4l" else set(C5C_FILES) if args.suite == "c5c" else FAMILIES), "missing/unexpected family file")
    total = 0
    for path in paths:
        require(path.stat().st_size <= LIMIT, str(path) + ": exceeds 1 MiB")
        doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        count = validate_document(doc, rules, m2_assets if path.stem.startswith(("C4-", "C5-")) else assets)
        require(doc["family"] == (C4S_FILES[path.stem] if args.suite == "c4s" else C4Q_FILES[path.stem] if args.suite == "c4q" else C7C_FILES[path.stem] if args.suite == "c7c" else C4O_FILES[path.stem] if args.suite == "c4o" else C5E_FILES[path.stem] if args.suite == "c5e" else C6H_FILES[path.stem] if args.suite == "c6h" else C4L_FILES[path.stem] if args.suite == "c4l" else C5C_FILES[path.stem] if args.suite == "c5c" else path.stem), "family/filename mismatch")
        total += count
        print(f"{path.stem}: {count} vectors")
    print(f"PASS: {len(paths)} families, {total} vectors. Schema/references only; UI behavior NOT RUN.")


if __name__ == "__main__":
    main()
