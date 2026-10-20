"""S2a step 3: symbolic tables and candidate assets for the observed plots.

IDs resolve through the actual client database (read-only copy). Repository
catalogs are metadata: asset bytes stay in the owner's installation and nothing
here picks a native winner, variant, piece or art continent.
"""
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path

from world import f32

SPEC = Path(__file__).resolve().parents[1] / "spec" / "3d"
TAG_COLUMNS = {"per_terrain": ["ArtDefineTag"], "per_feature": ["ArtDefineTag"],
               "per_resource": ["ArtDefineTag", "AltArtDefineTag", "ArtDefineTagHeavy", "AltArtDefineTagHeavy"]}
TABLES = {"per_terrain": "Terrains", "per_feature": "Features", "per_resource": "Resources"}
LANDMARK_FIELDS = ["Era", "State", "Scale", "ImprovementType", "LayoutHandler", "ResourceType", "Model", "TerrainContour", "Tech"]
FOREST_KINDS = {"FEATURE_FOREST": "forest", "FEATURE_JUNGLE": "jungle"}


def _load(name):
    return json.loads((SPEC / name).read_text(encoding="utf-8"))


class Catalogs:
    def __init__(self):
        self.render = _load("c6i-map-render.json")
        cat = self.render["catalogs"]
        self.landmarks = [r for f in cat["landmarks"] for r in _load(f)["rows"]]
        self.requests = {}
        for f in cat["asset_requests"]:
            for r in _load(f)["requests"]:
                self.requests.setdefault(r["key"], []).append(r)
        self.deps = {d["path"]: d["dependencies"] for f in cat["fxsxml_dependencies"] for d in _load(f)["fxsxml"]}
        self.pieces = _load("c6i-piece-library.json")
        self.piece_files = {p["path"]: p for f in cat["terrain_pieces"] for p in _load(f)["pieces"]}
        self.materials = _load("c6i-materials.json")
        self.forest_art = self.render["parameters"]["forest_art"]

    def request(self, name):
        """All catalog request entries for a logical basename (case-insensitive)."""
        key = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
        entries = self.requests.get(key)
        if not entries:
            return {"key": key, "status": "not-cataloged", "candidates": [], "winner": None}
        cands = sorted({c for e in entries for c in e["candidates"]})
        winners = {e["winner"] for e in entries}
        return {"key": key, "status": "resolved" if cands else "no-candidate", "candidates": cands,
                "winner": winners.pop() if len(winners) == 1 else None,
                "qualification": sorted({e["qualification"] for e in entries})}

    def close_fxsxml(self, model):
        """Declared references of every candidate FXSXML, each through the request map."""
        req = self.request(model)
        out = {"model": model, **req, "closure": []}
        for cand in req["candidates"]:
            deps = self.deps.get(cand)
            refs = None if deps is None else [
                {"kind": d["kind"], "file": d["file"], **self.request(d["file"])} for d in deps if d.get("file")]
            out["closure"].append({"candidate": cand, "declared": deps is not None, "references": refs})
        return out

    def landmark_join(self, tag):
        """C6-FEATURE3D-02 exact-tag candidate rows (never a draw list)."""
        return [r["catalog_row_id"] for r in self.landmarks if r["ResourceType"] == tag]

    def forest_slots(self, kind):
        fa = self.forest_art
        return [{"slot": i, "continent": c,
                 "model": fa["model_template"].format(kind=kind, continent=c),
                 "texture": fa["texture_template"].format(kind=kind, continent=c),
                 "overlay": fa["overlay_template"].format(kind=kind, continent=c)} for i, c in enumerate(fa["slots"])]

    def piece_candidates(self, folders):
        names = self.pieces["category_names"]
        cats = [names.index(f) for f in folders if f in names]
        return [e for e in self.pieces["entries"] if e["category"] in cats]


def db_identity(path):
    b = Path(path).read_bytes()
    return {"path": str(path), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def db_rows(path):
    con = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = {k: {r["ID"]: dict(r) for r in con.execute(f"select * from {t}")} for k, t in TABLES.items()}
        rows["landmarks"] = [dict(r) for r in con.execute(f"select {','.join(LANDMARK_FIELDS)} from ArtDefine_Landmarks")]
    finally:
        con.close()
    return rows


def _lm_key(r):
    return tuple(f32(r[f]) if f == "Scale" and r[f] is not None else r[f] for f in LANDMARK_FIELDS)


def compare_tables(db, cat):
    """Differences between the client DB and C6i's per-type tables / landmark catalog."""
    diff = {}
    for k in TABLES:
        c6i = {r["ID"]: r for r in cat.render[k]}
        cols = ["Type"] + TAG_COLUMNS[k]
        d = [{"ID": i, "column": col, "db": (db[k].get(i) or {}).get(col), "c6i": (c6i.get(i) or {}).get(col)}
             for i in sorted(set(db[k]) | set(c6i)) for col in cols
             if (db[k].get(i) or {}).get(col) != (c6i.get(i) or {}).get(col)]
        diff[k] = {"db_rows": len(db[k]), "c6i_rows": len(c6i), "differences": d}
    cat_keys = Counter(_lm_key(r) for r in cat.landmarks)
    db_keys = Counter(_lm_key(r) for r in db["landmarks"])
    diff["landmarks"] = {"db_rows": sum(db_keys.values()), "c6i_rows": sum(cat_keys.values()),
                         "c6i_distinct_rows": len(cat_keys), "db_rows_in_c6i": sum((db_keys & cat_keys).values()),
                         "db_rows_not_in_c6i": [dict(zip(LANDMARK_FIELDS, k)) for k in (db_keys - cat_keys).elements()],
                         "c6i_rows_not_in_db": [dict(zip(LANDMARK_FIELDS, k)) for k in (cat_keys - db_keys).elements()]}
    return diff


def db_landmarks(db, tag, cat_keys):
    """DB rows for one exact tag; identical duplicate rows map one-to-one onto catalog ids."""
    free = {}
    out = []
    for r in db["landmarks"]:
        if r["ResourceType"] == tag:
            k = _lm_key(r)
            ids = free.setdefault(k, list(cat_keys.get(k, [])))
            out.append({"catalog_row_id": ids.pop(0) if ids else None, **r})
    return out


def resolve(knowledge, db, cat):
    """Per-type candidates for every symbol present in the visible plots."""
    cat_keys = {}
    for r in cat.landmarks:
        cat_keys.setdefault(_lm_key(r), []).append(r["catalog_row_id"])
    used = {"per_terrain": {}, "per_feature": {}, "per_resource": {}}
    id_errors = []
    for p in knowledge["plots"]:
        c = p["current"]
        if c is None:
            continue
        for k, field in (("per_terrain", "terrain"), ("per_feature", "feature"), ("per_resource", "resource")):
            ref = c[field]
            if ref["id"] == -1 and ref["type"] is None:
                continue
            row = db[k].get(ref["id"])
            if row is None or row["Type"] != ref["type"]:
                id_errors.append({"plot": [p["x"], p["y"]], "table": k, "observed": ref,
                                  "db_type": row and row["Type"]})
                continue
            used[k].setdefault(ref["type"], []).append([p["x"], p["y"]])
    models = {}
    out = {}
    for k, symbols in used.items():
        c6i = {r["Type"]: r for r in cat.render[k]}
        entries = []
        for sym, plots in sorted(symbols.items()):
            row = next(r for r in db[k].values() if r["Type"] == sym)
            e = {"type": sym, "id": row["ID"], "plots": len(plots),
                 "tags": {t: row.get(t) for t in TAG_COLUMNS[k]}, "chosen_variant": None}
            if k == "per_terrain":
                folders = (c6i.get(sym) or {}).get("catalog_folders", [])
                e["piece_folders"] = folders
                e["piece_candidates"] = [x["name"] for x in cat.piece_candidates(folders)]
                e["piece_selection"] = "UNKNOWN (C6-TERRAIN3D-08); art continent UNKNOWN, all continents kept"
            else:
                joins = {}
                for t in filter(None, e["tags"].values()):
                    rows = db_landmarks(db, t, cat_keys)
                    joins[t] = rows
                    for r in rows:
                        if r["Model"]:  # a row without Model stays in landmark_rows, nothing to close
                            models.setdefault(r["Model"], set()).add(sym)
                e["landmark_rows"] = joins
                e["c6i_art_rows"] = (c6i.get(sym) or {}).get("art_rows")
                e["db_join_matches_c6i"] = sorted(r["catalog_row_id"] for rs in joins.values() for r in rs
                                                  if r["catalog_row_id"] is not None) == sorted(e["c6i_art_rows"] or [])
                if sym in FOREST_KINDS:
                    e["forest_art"] = [dict(s, **{n: cat.request(s[n]) for n in ("model", "texture", "overlay")})
                                       for s in cat.forest_slots(FOREST_KINDS[sym])]
                    e["forest_slot"] = None
            entries.append(e)
        out[k] = entries
    closures = [dict(cat.close_fxsxml(m), used_by=sorted(s)) for m, s in sorted(models.items())]
    return out, closures, id_errors


def materials(cat):
    """Both TerrainDef tables, each texture input resolved; terrain binding stays UNKNOWN."""
    tables = []
    for t in cat.materials["tables"]:
        rows = []
        for r in t["rows"]:
            rows.append(dict(r, requests={c: cat.request(r[c]) for c in ("diffuse", "heightmap", "specmap") if r[c]}))
        tables.append({"path": t["path"], "rows": rows})
    return {"tables": tables, "terrain_to_material": "UNKNOWN (no qualified binding; C6-MATERIAL3D-05)",
            "art_continent": None}


def summarize(per_type, closures, id_errors, mats):
    refs = [r for c in closures for cl in c["closure"] for r in (cl["references"] or [])]
    unresolved_refs = sorted({(r["file"], r["status"]) for r in refs if r["status"] != "resolved"})
    top_unresolved = [c["model"] for c in closures if c["status"] != "resolved"]
    undeclared = [cl["candidate"] for c in closures for cl in c["closure"] if not cl["declared"]]
    forest = [s[n] for e in per_type["per_feature"] for s in e.get("forest_art", []) for n in ("model", "texture", "overlay")]
    mat_reqs = [q for t in mats["tables"] for r in t["rows"] for q in r["requests"].values()]
    pieces = {n for e in per_type["per_terrain"] for n in e["piece_candidates"]}
    mat_bad = sorted({q["key"] for q in mat_reqs if q["status"] != "resolved"})
    return {
        "terrain_types": len(per_type["per_terrain"]), "feature_types": len(per_type["per_feature"]),
        "resource_types": len(per_type["per_resource"]), "id_resolution_errors": len(id_errors),
        "fxsxml_models": len(closures),
        "fxsxml_candidates": sum(len(c["candidates"]) for c in closures),
        "fxsxml_unresolved": len(top_unresolved),
        "fxsxml_candidates_without_declarations": len(undeclared),
        "closure_references": len(refs),
        "closure_unresolved_distinct": len(unresolved_refs),
        "forest_art_requests": len(forest),
        "forest_art_unresolved": sum(q["status"] != "resolved" for q in forest),
        "piece_candidates": len(pieces),
        "material_texture_requests": len(mat_reqs),
        "material_texture_unresolved": sum(q["status"] != "resolved" for q in mat_reqs),
        "candidates_total": sum(len(c["candidates"]) for c in closures) + len({q["key"] for q in forest}) + len(pieces),
        "unresolved_total": len(top_unresolved) + len(unresolved_refs) + len(mat_bad)
        + sum(q["status"] != "resolved" for q in forest),
        "unresolved_files": [f"{f} ({s})" for f, s in unresolved_refs] + top_unresolved
        + [f"{k} (material table, no-candidate)" for k in mat_bad],
    }
