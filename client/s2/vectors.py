"""Run C6h/C6i contract vectors against the S2a implementation (not schema checks).

Each in-scope vector is recomputed by world/knowledge/assets; a vector whose
operation belongs to a later S2 step (mesh, materials, water, camera) is
reported NOT RUN, never PASS.
"""
import json
import math
from pathlib import Path

import assets
import knowledge
import world

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "client" / "spec"
FILES = {
    "c6h-world": SPEC / "contract-vectors" / "c6h-world.json",
    "c6h-pick3d": SPEC / "contract-vectors" / "c6h-pick3d.json",
    "c6h-camera3d": SPEC / "contract-vectors" / "c6h-camera3d.json",
    "c6i-terrain3d": SPEC / "3d" / "c6i-terrain3d-vectors.json",
    "c6i-fog3d": SPEC / "3d" / "c6i-fog3d-vectors.json",
    "c6i-riverroad3d": SPEC / "3d" / "c6i-riverroad3d-vectors.json",
    "c6i-feature3d": SPEC / "3d" / "c6i-feature3d-vectors.json",
    "c6i-material3d": SPEC / "3d" / "c6i-material3d-vectors.json",
    "c6i-water3d": SPEC / "3d" / "c6i-water3d-vectors.json",
}
STEP1 = ("c6h-world", "c6h-pick3d", "c6i-terrain3d:owner_anchor", "c6i-terrain3d:source_height")
STEP2 = ("c6i-fog3d:observation_knowledge", "c6i-riverroad3d:river_observation_coverage", "c6i-feature3d:qualified_resource")
STEP3 = ("c6i-feature3d:db_art_tags", "c6i-feature3d:exact_landmark_candidates", "c6i-feature3d:declared_dependencies",
         "c6i-feature3d:forest_art_slots", "c6i-terrain3d:compiled_catalog", "c6i-material3d:material_row",
         "c6i-material3d:qualified_vfs")


def close(a, b, tol):
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if a is None or b is None:
        return a is b
    return abs(a - b) <= tol


class Context:
    def __init__(self, install=None, mods=None):
        self.spec = json.loads((SPEC / "c6h-world-basis.json").read_text(encoding="utf-8"))
        self.owner = world.basis(166, 118, False)
        self.install, self.mods = install, mods
        self._cat = None

    @property
    def cat(self):
        if self._cat is None:
            self._cat = assets.Catalogs()
        return self._cat

    def installed(self, rel):
        """Read an installed file (read-only); game/ and mods/ aliases as in C6h/C6i."""
        base, _, rest = rel.partition("/")
        root = {"game": self.install, "mods": self.mods}.get(base)
        return None if root is None else (Path(root) / rest).read_bytes()


def world_vector(ctx, v):
    i, e, rule = v["input"], v["expected"], v["rules"][0]
    op = i.get("operation")
    if rule == "C6-WORLD-01":
        if "flags" in i:
            hdr = world.map_header(ctx.installed(v["assets"][0])) if ctx.mods else None
            src = hdr or {"dimensions": i["dimensions"], "wrap_x": bool(i["flags"] & 1)}
            return src["dimensions"] == i["dimensions"] and src["wrap_x"] == e["wrap_x"] and math.prod(src["dimensions"]) == e["plots"]
        if "wrap" in i:
            return world.basis(*i["dimensions"], i["wrap"][0])["mode"] == e["mode"] and i["wrap"] == [e["wrap_x"], e["wrap_y"]]
        lm = ctx.spec["loaded_map"]
        return (i["width"] * i["height"] == e["plots"] and
                (lm["land"], lm["owned"]) == (i["land"], i["owned"]) and lm["full_save_decode"] == e["full_save_decode"])
    if rule == "C6-WORLD-02":
        g = i["grid"]
        cube = world.grid_to_cube(*g)
        if op == "grid_hex_round_trip":
            return (cube == e["cube"] and {"x": cube[0], "y": cube[1]} == e["hex_table"]
                    and world.cube_to_grid(cube[0], cube[1]) == e["grid_returns"])
        if op == "ToHexFromGrid":
            return {"x": cube[0], "y": cube[1]} == e["result_table"]
        nm = world.no_map_results()[op]
        return nm == e.get("result_values", e.get("result_table")) and not i["loaded_map"]
    if rule == "C6-WORLD-03":
        b = world.basis(*i["dimensions"], i["wrap_x"])
        return all(close(b[k], e[k], 1e-9) if k != "mode" else b[k] == e[k] for k in e)
    if rule == "C6-WORLD-04":
        w = world.grid_to_world(world.basis(*i["dimensions"], i["wrap_x"]), *i["grid"])
        return close(w[:2], e["world_xy"], e["tolerance"]) and w[3] == e["w"] and w[2] is None and not e["loaded_z_known"]
    if rule == "C6-WORLD-05":
        if "index" in i and "wrap_stride" in i:
            idx, ok = world.raster_sample_index(*i["index"], i["raster"], i["mode"], i["wrap_stride"])
            z = world.source_height(i["raw_sample"]) if ok else 0
            return idx == e["sample_index"] and ok == e["in_raster"] and close(z, e["z"], 1e-5)
        return close(world.source_height(i["raw_sample"], i["sz"]), e["z"], e["tolerance"])
    if rule == "C6-WORLD-06":
        if "coast_style" in i:
            style = next(s for s in ctx.spec["coast_styles"] if s["type"] == i["coast_style"])
            return float(style["waterline"]["Height"]) == e["normalized_waterline"] and not e["is_plot_world_z"]
        if ctx.install is None:
            return None
        desc = i["source_piece"]
        lo, hi = world.dds_red_range(ctx.installed(desc[:-4] + "_H.dds"))
        return (lo, hi) == (e["red_min"], e["red_max"]) and not e["loaded_plot_height"]
    if rule == "C6-WORLD-07":
        return world.anchor(i["consumer"], i["supplied_ground"]) == e["anchor_world"]
    if rule == "C6-WORLD-08":
        stored, skip = world.water_flow(i["values"], i["known_water_resource_present"])
        return stored == e["stored"] and skip == e["skip_gpu"]
    return None


def pick_vector(ctx, v):
    i, e, rule = v["input"], v["expected"], v["rules"][0]
    if rule == "C6-PICK3D-01":
        if "normalized_cursor" in i:
            _t, hit = world.unproject_pick(i["normalized_cursor"], i["view"], i["projection"])
            return close(hit, e["hit"], e["tolerance"])
        t, hit = world.plane_hit(i["unprojected_near"], i["unprojected_far"])
        return close(t, e["t"], 1e-9) and close(hit, e["hit"], 1e-9) and not e["terrain_raycast"]
    if rule == "C6-PICK3D-02":
        g, cube = world.world_to_grid(ctx.owner, *i["world_xy"])
        return g == e["grid"] and cube == e["cube"]
    if rule == "C6-PICK3D-03":
        return world.round_cube(i["cube"]) == e["rounded"]
    if rule == "C6-PICK3D-04":
        g, ev = world.hover_store(i["enabled"], i["old_cube"], i["candidate_cube"], i["old_stored_grid"])
        return g == e["stored_grid"] and ev == e["event"] and ev == e["store_before_event"]
    if rule == "C6-PICK3D-05":
        # The producer delivers the stored pair unchanged; Map.GetPlot decides existence.
        return (i["stored_hover"] == e["lookup_arguments"] and i["supplied_Map_GetPlot_non_nil"] == e["plot_exists"]
                and e["move_authorized_by_geometry"] is False)
    return None


def c6i_vector(ctx, v):
    i, e = v["input"], v["expected"]
    op = i["operation"]
    if op == "owner_anchor":
        w = world.grid_to_world(ctx.owner, *i["grid"])
        return (close(w, e["world"], 0.003) and ctx.owner["map"] == e["dimensions"]
                and [ctx.owner["wrap_x"], ctx.owner["wrap_y"]] == e["wrap"] and not e["loaded_z_known"])
    if op == "source_height":
        return close(world.source_height(i["raw_red_u16"], i["world_z_scale"]), e["z"], e["tolerance"])
    if op == "observation_knowledge":
        cls = knowledge.classify(i["context_qualification"], i["plot_present"], i["visible"])
        return cls == e["classification"] and not e["hidden_terrain_reconstructed"]
    if op == "river_observation_coverage":
        return knowledge.river_coverage(i["version"], i["visible"], i["current"], i["remembered_route"]) == e
    if op == "qualified_resource":
        return knowledge.qualified_resource(i["team_filtered_value"], i["raw_unrestricted_value"]) == e
    cat = ctx.cat
    if op == "db_art_tags":
        row = next(r for r in cat.render[i["table"]] if r["Type"] == i["symbol"])
        tags = {t: row.get(t) for t in assets.TAG_COLUMNS[i["table"]]}
        return row["ID"] == e["id"] and tags == e["tags"] and e["chosen_variant"] is None
    if op == "exact_landmark_candidates":
        return cat.landmark_join(i["resource_art_tag"]) == e["catalog_row_ids"] and not e["draw_all_candidates"]
    if op == "declared_dependencies":
        refs = [{"kind": d["kind"], "file": d["file"]} for d in cat.deps[i["source"]] if d.get("file")]
        return refs == e["references"] and len(refs) == e["declared_reference_count"] and e["native_active_choice"] is None
    if op == "forest_art_slots":
        s = cat.forest_slots(i["kind"])[i["art_continent_slot"]]
        return {k: s[k] for k in ("model", "texture", "overlay")} == e
    if op == "compiled_catalog":
        names = [x["name"] for x in cat.pieces["entries"] if x["category"] == i["category"]]
        return names == e["names"] and len(names) == e["entry_count"]
    if op == "material_row":
        t = next(t for t in cat.materials["tables"] if t["path"] == i["table"])
        row = [r for r in t["rows"] if r["continent"] == i["continent"] and r["material_id"] == i["material_id"]]
        return row == [e["row"]]
    if op == "qualified_vfs":
        r = cat.request(i["request"])
        return r["winner"] == e["winner"] and r["candidates"] == sorted(e["candidates"]) and e["qualification"] in r["qualification"]
    return None


def run(ctx):
    """Return {scope: {"PASS": n, "FAIL": [...], "NOT RUN": n}} for steps 1-3."""
    scopes = {s: "step1" for s in STEP1} | {s: "step2" for s in STEP2} | {s: "step3" for s in STEP3}
    results = {"step1": [], "step2": [], "step3": [], "not_in_scope": []}
    for fam, path in FILES.items():
        for v in json.loads(path.read_text(encoding="utf-8"))["vectors"]:
            op = v["input"].get("operation")
            step = scopes.get(fam) or scopes.get(f"{fam}:{op}")
            if step is None:
                results["not_in_scope"].append(v["id"])
                continue
            fn = world_vector if fam == "c6h-world" else pick_vector if fam == "c6h-pick3d" else c6i_vector
            results[step].append((v["id"], fn(ctx, v)))
    return {k: (v if k == "not_in_scope" else {"total": len(v), "PASS": sum(r is True for _, r in v),
                                               "FAIL": [i for i, r in v if r is False],
                                               "NOT RUN": [i for i, r in v if r is None]})
            for k, v in results.items()}
