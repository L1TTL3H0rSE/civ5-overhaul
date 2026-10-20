"""S2b: the static rest of S2a — G02 unresolved-file diagnostics, G03 improvement/route art,
G04 data rules (observation generation, wrap bit), A07 closure of the client-DB landmark rows outside C6i.

python client/s2/s2b.py --evidence stand/evidence/s2b-summary.json
Reuses S2a's inputs/steps (knowledge, assets) in client/s2/out (junction to E:). Installed game/mod files and FPK
entry tables are only read (names, never payloads); no game, engine, native core or renderer is started.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import assets
import s2a
import world

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import fpk_probe  # noqa: E402  (repository FPK table reader, read-only)

SPEC = HERE.parent / "spec"
G02_FILES = ["fx_triggers_resource_whale_breach.ftsxml", "olive_trees_pil_diff.dds", "generic_gibraltar_h.dds"]
GENERATION_FIELDS = ("producer", "point", "turn", "file")
ROUTE_PARTS = {"ROUTE_ROAD": "Road_", "ROUTE_RAILROAD": "RR_"}  # source part-name prefixes (C6-RIVERROAD3D-02)
ROUTE_MODELS = ("roadsandrails_new.gr2", "bridges.gr2")


def key(name):
    """C4j mounted key: ASCII-lowercased basename after slash normalization; extension kept."""
    return name.replace("\\", "/").rsplit("/", 1)[-1].rsplit("::", 1)[-1].lower()


# ---------- installed name index (G02, A07) ----------

def installed_index(roots):
    """Every loose file and every FPK entry name under the given roots: [(path, key)]. Names only."""
    out = []
    for tag, root in roots.items():
        for d, _, files in os.walk(root):
            for f in files:
                p = os.path.join(d, f)
                rel = f"{tag}/{os.path.relpath(p, root).replace(os.sep, '/')}"
                out.append(rel)
                if f.lower().endswith(".fpk"):
                    out += [f"{rel}::{e['name']}" for e in fpk_probe.inspect(p)["entries"]]
    return sorted(out)


def tokens(k):
    stem, _, ext = k.rpartition(".")
    return set(stem.split("_")), ext


def near_names(k, index, threshold=0.5):
    """Same-extension names whose stem tokens overlap (Jaccard >= threshold). Diagnostic only:
    the VFS key is exact, so a near name never substitutes for the request."""
    want, ext = tokens(k)
    hits = {}
    for path in index:
        t, e = tokens(key(path))
        if e != ext or key(path) == k:
            continue
        score = len(want & t) / len(want | t)
        if score >= threshold:
            hits.setdefault(key(path), {"key": key(path), "score": round(score, 3), "paths": [],
                                        "same_tokens_permuted": t == want})["paths"].append(path)
    return sorted(hits.values(), key=lambda h: (-h["score"], h["key"]))


# ---------- G02 ----------

def requesters(cat, k):
    """Who asks for a key: declaring FXSXML candidates and material-table rows."""
    out = [{"by": "fxsxml", "path": path, "kind": d["kind"], "attributes": d.get("attributes")}
           for path, deps in sorted(cat.deps.items()) for d in deps if d.get("file") and key(d["file"]) == k]
    for t in cat.materials["tables"]:
        for r in t["rows"]:
            for col in ("diffuse", "heightmap", "specmap"):
                if r[col] and key(r[col]) == k:
                    out.append({"by": "material-table", "path": t["path"], "column": col,
                                "continent": r["continent"], "material_id": r["material_id"]})
    return out


def alternates(cat, req):
    """For a material-table request: the same (continent, material_id, column) in the other table."""
    if req["by"] != "material-table":
        return None
    for t in cat.materials["tables"]:
        if t["path"] == req["path"]:
            continue
        for r in t["rows"]:
            if (r["continent"], r["material_id"]) == (req["continent"], req["material_id"]):
                v = r[req["column"]]
                return {"table": t["path"], "value": v, **cat.request(v)}
    return None


def diagnose(cat, k, index, imported):
    exact = [p for p in index if key(p) == k]
    reqs = requesters(cat, k)
    near = near_names(k, index)
    for n in near:
        n["imported_by_c4j"] = sorted(p for p in n["paths"] if p in imported)
    alts = [a for a in (alternates(cat, r) for r in reqs) if a]
    found = bool(exact)
    return {
        "key": k, "catalog": cat.request(k), "requested_by": reqs, "installed_exact": exact, "near_names": near,
        "other_table_alternates": alts,
        "loader_action": "load-candidate" if found else "skip-with-reason",
        "catalog_gap": found and not cat.request(k)["candidates"],  # exact file installed, absent from C6i's index
        "reason": "installed under the exact key but outside C6i's audited index; mount admission per C4j not re-derived"
        if found and not cat.request(k)["candidates"] else None if found else (
            "no file under the exact mounted key in the installed game, its FPK entry tables or the mods; "
            "C4j: a near name or another table's row is not a substitute and no file is created (missing declaration)"),
        "owner_question": None if found else _question(k, near, alts),
    }


def _question(k, near, alts):
    if any(n["same_tokens_permuted"] for n in near):
        n = next(n for n in near if n["same_tokens_permuted"])
        return f"a file with the same name tokens in another order exists ({n['key']}); an alias needs an explicit owner/analyst decision"
    if alts:
        return f"the other material table resolves this slot ({alts[0]['value']}); which table the loader admits is UNKNOWN (C6i)"
    return "declared by the authored FXSXML but shipped nowhere; the declaration is dead unless a capture shows otherwise"


def g02(cat, index, imported):
    return [diagnose(cat, k, index, imported) for k in G02_FILES]


# ---------- G03 ----------

def db_tables(path):
    import sqlite3
    con = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return ({r["ID"]: dict(r) for r in con.execute("select ID, Type, ArtDefineTag from Improvements")},
                {r["ID"]: dict(r) for r in con.execute("select ID, Type from Routes")})
    finally:
        con.close()


def improvement_rows(db, tag, cat_keys):
    """DB landmark rows with ImprovementType == tag; duplicate rows map one-to-one onto catalog ids."""
    free, out = {}, []
    for r in db["landmarks"]:
        if r["ImprovementType"] == tag:
            ids = free.setdefault(assets._lm_key(r), list(cat_keys.get(assets._lm_key(r), [])))
            out.append({"catalog_row_id": ids.pop(0) if ids else None, **r})
    return out


def g03(know, db, improvements, routes, cat, resource_tags):
    """Visible plots only: current improvement (typed) and the revealed route of a visible plot."""
    cat_keys = {}
    for r in cat.landmarks:
        cat_keys.setdefault(assets._lm_key(r), []).append(r["catalog_row_id"])
    imps, rts, errors = {}, {}, []
    for p in know["plots"]:
        c = p["current"]
        if c is None:
            continue
        xy = [p["x"], p["y"]]
        ref = c["improvement"]
        if ref["id"] != -1:
            row = improvements.get(ref["id"])
            if row is None or row["Type"] != ref["type"]:
                errors.append({"plot": xy, "table": "Improvements", "observed": ref})
            else:
                e = imps.setdefault(row["Type"], {"type": row["Type"], "id": row["ID"], "art_tag": row["ArtDefineTag"],
                                                  "plots": [], "pillaged": 0, "plot_resource_tags": set()})
                e["plots"].append(xy)
                e["pillaged"] += c["improvement_pillaged"]
                if c["resource"]["type"]:
                    e["plot_resource_tags"].update(t for t in resource_tags[c["resource"]["type"]] if t)
        rid = p["remembered"]["route"]
        if rid != -1:
            row = routes.get(rid)
            if row is None:
                errors.append({"plot": xy, "table": "Routes", "observed": rid})
            else:
                e = rts.setdefault(row["Type"], {"type": row["Type"], "id": rid, "plots": [], "pillaged": 0,
                                                 "plots_with_river_edge": 0})
                e["plots"].append(xy)
                e["pillaged"] += c["route_pillaged"]
                e["plots_with_river_edge"] += any(c["river_edges"].values())
    models = {}
    for e in imps.values():
        rows = improvement_rows(db, e["art_tag"], cat_keys)
        tags = e["plot_resource_tags"]
        for r in rows:
            # annotation, not a selection (C6-FEATURE3D-02/10): which ResourceType predicate the row carries
            rt = r["ResourceType"]
            r["resource_relation"] = ("plot-resource" if rt in tags else "all" if rt == "ART_DEF_RESOURCE_ALL"
                                      else "none" if rt == "ART_DEF_RESOURCE_NONE" else "other-resource")
            if r["Model"]:
                models.setdefault(r["Model"], set()).add(e["type"])
        e["landmark_rows"] = rows
        e["plot_resource_tags"] = sorted(tags)
        e["chosen_row"] = None
    route_models = [m for m in cat_models() if key(m["path"]) in ROUTE_MODELS]
    for e in rts.values():
        prefix = ROUTE_PARTS.get(e["type"])
        e["model_candidates"] = [{
            "model": m["path"], **cat.request(key(m["path"])),
            "parts": [n for n in m["models"] if key(m["path"]) != "roadsandrails_new.gr2" or (prefix and n.startswith(prefix))],
            "part_rule": ("source part-name prefix " + repr(prefix) + "; native part choice UNKNOWN (C6-RIVERROAD3D-06)")
            if key(m["path"]) == "roadsandrails_new.gr2" else "bridge parts; crossing predicate and era UNKNOWN",
            "textures": [dict(usage=x["usage"], **cat.request(x["file"])) for mm in m["material_maps"] for x in mm["maps"]],
        } for m in route_models]
        e["decals"] = cat.request("decal_filenames.xml")
        e["chosen_part"] = None
    closures = [dict(cat.close_fxsxml(m), used_by=sorted(s)) for m, s in sorted(models.items())]
    return {"improvements": sorted(imps.values(), key=lambda e: e["type"]),
            "routes": sorted(rts.values(), key=lambda e: e["type"]), "fxsxml_closures": closures, "id_errors": errors}


def cat_models():
    return json.loads((SPEC / "3d" / "c6i-models.json").read_text(encoding="utf-8"))["models"]


def closure_summary(closures, extra_requests=()):
    refs = [r for c in closures for cl in c["closure"] for r in (cl["references"] or [])] + list(extra_requests)
    bad = sorted({(r.get("file") or r["key"], r["status"]) for r in refs if r["status"] != "resolved"})
    top = [c["model"] for c in closures if c["status"] != "resolved"]
    return {"fxsxml_models": len(closures), "fxsxml_candidates": sum(len(c["candidates"]) for c in closures),
            "fxsxml_unresolved": len(top), "references": len(refs), "unresolved_distinct": len(bad),
            "unresolved_files": [f"{f} ({s})" for f, s in bad] + [f"{m} (top-level)" for m in top]}


def g03_summary(g):
    route_reqs = [x for e in g["routes"] for m in e["model_candidates"] for x in [m, *m["textures"]]]
    route_reqs += [e["decals"] for e in g["routes"]]
    s = closure_summary(g["fxsxml_closures"], [dict(q, file=q["key"]) for q in route_reqs])
    route_cands = {c for q in route_reqs for c in q["candidates"]}
    s.update(improvement_types=len(g["improvements"]), route_types=len(g["routes"]),
             improvement_plots=sum(len(e["plots"]) for e in g["improvements"]),
             route_plots=sum(len(e["plots"]) for e in g["routes"]),
             landmark_rows=sum(len(e["landmark_rows"]) for e in g["improvements"]),
             route_candidates=len(route_cands), candidates_total=s["fxsxml_candidates"] + len(route_cands),
             unresolved_total=s["fxsxml_unresolved"] + s["unresolved_distinct"], id_errors=len(g["id_errors"]))
    return s


# ---------- G04 rules ----------

def check_generation(doc):
    """G04-GEN: a knowledge file names the observation generation it came from. Returns problems ([] = PASS)."""
    ident = doc.get("identity") or {}
    obs = ident.get("observation") or {}
    gen = obs.get("generation")
    if not isinstance(gen, dict):
        return ["identity.observation.generation missing"]
    p = [f"generation.{f} missing" for f in GENERATION_FIELDS if gen.get(f) in (None, "")]
    if gen.get("turn") is not None and gen.get("turn") != ident.get("turn"):
        p.append(f"generation.turn {gen.get('turn')} != identity.turn {ident.get('turn')}")
    if not (isinstance(obs.get("sha256"), str) and len(obs["sha256"]) == 64):
        p.append("identity.observation.sha256 missing")
    for f in ("viewer", "map", "save_sha256"):
        if ident.get(f) is None:
            p.append(f"identity.{f} missing")
    return p


def same_generation(a, b):
    """G04-GEN: two knowledge files may be combined/compared plot-by-plot only within one generation;
    a different point is a new file, never a patch."""
    ia, ib = a["identity"], b["identity"]
    return (ia["observation"]["sha256"] == ib["observation"]["sha256"]
            and ia["observation"]["generation"] == ib["observation"]["generation"]
            and ia["viewer"] == ib["viewer"] and ia["save_sha256"] == ib["save_sha256"])


def check_wrap(header, save_wrap):
    """G04-WRAP: map-header X wrap is flags & 1; the header has no Y-wrap bit, so other bits (2, 4, …)
    never set a wrap. The save record decides the owner profile; a disagreement is reported, not repaired."""
    wx = bool(header["flags"] & 1)
    p = []
    if header.get("wrap_x") is not None and header["wrap_x"] != wx:
        p.append(f"header wrap_x {header['wrap_x']} != flags&1 {wx}")
    if wx != bool(save_wrap[0]):
        p.append(f"map header wrap_x {wx} != save wrap_x {save_wrap[0]} (save decides)")
    return {"header_wrap_x": wx, "save_wrap": list(save_wrap), "profile_wrap": list(save_wrap), "problems": p}


# ---------- A07 ----------

def a07(cat, db, index):
    rows = assets.compare_tables(db, cat)["landmarks"]["db_rows_not_in_c6i"]
    out = []
    for r in rows:
        c = cat.close_fxsxml(r["Model"]) if r["Model"] else None
        closed = bool(c) and c["status"] == "resolved" and all(cl["declared"] for cl in c["closure"])
        out.append({"row": r, "closure": c, "closed_by_c6i_catalogs": closed,
                    "installed_exact": [] if closed or not r["Model"] else [p for p in index if key(p) == key(r["Model"])],
                    "status": "closed" if closed else "outside C6i catalogs (needs a catalog extension or a DB choice)"})
    return out


# ---------- driver ----------

def write_names(path, index):
    path.write_text("\n".join(index) + "\n", encoding="utf-8")
    return {"path": str(path), "count": len(index), "sha256": s2a.sha(path)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "out")
    ap.add_argument("--install", default=s2a.GAME)
    ap.add_argument("--mods", default=s2a.MODS)
    ap.add_argument("--evidence", type=Path)
    args = ap.parse_args()
    out = args.out.resolve()
    inputs = s2a.stage_inputs(out)
    f2, _ = s2a.step2(out, inputs)
    f3, _ = s2a.step3(out, inputs, Path(f2["path"]))
    know = json.loads(Path(f2["path"]).read_text(encoding="utf-8"))
    cat = assets.Catalogs()
    db = assets.db_rows(inputs / "modded.db")
    improvements, routes = db_tables(inputs / "modded.db")
    resource_tags = {r["Type"]: [r[t] for t in assets.TAG_COLUMNS["per_resource"]] for r in db["per_resource"].values()}
    index = installed_index({"game": args.install, "mods": args.mods})
    names = write_names(out / "installed-names.txt", index)
    imported = {r["path"] for r in json.loads((SPEC / "vfs-winners.json").read_text(encoding="utf-8"))["import_rows"]
                if r["exists"]}

    d02 = g02(cat, index, imported)
    d03 = g03(know, db, improvements, routes, cat, resource_tags)
    s03 = g03_summary(d03)
    hdr = world.map_header(Path(args.mods, "Gedemon's YnAEMP v25/EuroGiant.Civ5Map").read_bytes())
    d04 = {"generation": {"rule": check_generation.__doc__.strip(), "file": f2["path"], "problems": check_generation(know)},
           "wrap": {"rule": check_wrap.__doc__.strip(), **check_wrap(hdr, know["identity"]["wrap"])}}
    d07 = a07(cat, db, index)
    extra = sorted({k for c in d03["fxsxml_closures"] + [r["closure"] for r in d07 if r["closure"]]
                    for cl in c["closure"] for r in (cl["references"] or []) if r["status"] != "resolved"
                    for k in [key(r["file"])]} - set(G02_FILES))
    d03x = [diagnose(cat, k, index, imported) for k in extra]
    doc = {"schema": "S2b-1", "inputs": {"knowledge": f2, "assets": f3, "installed_names": names,
                                        "database": assets.db_identity(inputs / "modded.db")},
           "g02": d02, "g03": d03, "g03_summary": s03, "g03_unresolved_diagnostics": d03x, "g04": d04, "a07": d07,
           "boundary": "candidates and diagnostics, not a draw list; no winner, alias, row, part or slot chosen"}
    f = s2a.write(out / "s2b-t128-p0.json", doc)
    summary = {
        "g02": [{"key": d["key"], "installed_exact": len(d["installed_exact"]), "loader_action": d["loader_action"],
                 "near_names": [n["key"] for n in d["near_names"]][:5], "requested_by": len(d["requested_by"]),
                 "owner_question": d["owner_question"]} for d in d02],
        "g03": s03,
        "g03_unresolved_diagnostics": [{"key": d["key"], "installed_exact": d["installed_exact"], "catalog_gap": d["catalog_gap"],
                                        "loader_action": d["loader_action"], "near_names": [n["key"] for n in d["near_names"]][:3]}
                                       for d in d03x],
        "g04": {"generation_problems": d04["generation"]["problems"], "wrap": {k: v for k, v in d04["wrap"].items() if k != "rule"}},
        "a07": {"rows": len(d07), "closed": sum(r["closed_by_c6i_catalogs"] for r in d07),
                "outside_catalog_with_installed_candidate": sum(bool(r["installed_exact"]) for r in d07),
                "closure_unresolved": closure_summary([r["closure"] for r in d07 if r["closed_by_c6i_catalogs"]])["unresolved_files"]},
    }
    ev = {"schema": "S2b-evidence-1", "role": "IMPLEMENTER under 14a: client/spec contracts/catalogs and installed names only",
          "inputs": {n: {"source": str(s), "sha256": h} for n, (s, h) in s2a.INPUTS.items()},
          "outputs": {"knowledge": f2, "assets": f3, "s2b": f, "installed_names": names}, "summary": summary,
          "native": "NOT RUN: no game, engine, native core or renderer started"}
    print(json.dumps(summary, indent=1))
    if args.evidence:
        args.evidence.write_text(json.dumps(ev, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 1 if d04["generation"]["problems"] or d04["wrap"]["problems"] or s03["id_errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
