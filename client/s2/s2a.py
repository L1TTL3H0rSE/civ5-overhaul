"""S2a: produce world/knowledge/asset data files on E: and the committed evidence.

python client/s2/s2a.py            # all steps, outputs in client/s2/out (junction to E:)
python client/s2/s2a.py --evidence stand/evidence/s2a-summary.json
No game, engine, renderer or native core is started; installed files are read only.
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import assets
import knowledge
import vectors
import world

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GAME = "Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V"
MODS = str(Path.home() / "Documents/My Games/Sid Meier's Civilization 5/MODS")
CL5_RUN = Path("E:/civ5-cl9-20261016/host/work/cl5/r4-final-regressions-cl5-canonical")
CLIENT_DB = Path("E:/civ5-cl11-20261016/client-runtime/client/out/core/modded.db")
INPUTS = {  # source -> pinned sha256; copied once to out/inputs and read from there
    "obs_initial_p0.json": (CL5_RUN / "core/obs_initial_p0.json", "132bc2035addb7f0b7fc2a0fa0a176ce36a710d1e5f6b89dacdc6fd257cdfd59"),
    "cl5-canonical-run.json": (CL5_RUN / "run.json", "8231053f22f33c484a090867bcd403b568c5de60f8e93cc539a9ace7d34fe47c"),
    "modded.db": (CLIENT_DB, "91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4"),
}
OWNER_SAVE_SHA = "613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff"
GENERATION = {"producer": "CL5 r4-final-regressions-cl5-canonical", "point": "initial load, before any command",
              "turn": 128, "file": "core/obs_initial_p0.json"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stage_inputs(out):
    d = out / "inputs"
    d.mkdir(parents=True, exist_ok=True)
    for name, (src, want) in INPUTS.items():
        dst = d / name
        if not dst.exists():
            shutil.copyfile(src, dst)
        if sha(dst) != want:
            raise SystemExit(f"{dst}: sha256 {sha(dst)} != pinned {want}")
    return d


def write(path, doc):
    path.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def step1(out, ctx):
    b = ctx.owner
    anchors = world.named_anchors(ctx.spec)
    hdr = world.map_header(ctx.installed("mods/Gedemon's YnAEMP v25/EuroGiant.Civ5Map"))
    doc = {"schema": "S2a-world-1", "basis": b, "anchors": anchors, "installed_map_header": hdr,
           "axes": {k: v.tolist() for k, v in world.AXES.items()},
           "axis_boundary": "renderer = native @ R (row vectors); same R for normals; pick rays use R^T before world_to_grid",
           "pick_plane_z": world.PICK_PLANE_Z, "anchor_offsets": world.ANCHOR_OFFSET,
           "loaded_ground_z": None, "camera": "NOT IN S2a: C6h camera/viewport qualification follows S1d stack choice"}
    max_err = max(abs(a - s) for p in anchors for a, s in zip(p["world"][:2], p["spec_world"][:2]))
    return write(out / "world-basis.json", doc), {"anchors": len(anchors), "anchor_max_xy_error": max_err,
                                                  "anchors_with_loaded_z": sum(p["loaded_ground_z"] is not None for p in anchors),
                                                  "map_header": hdr}


def step2(out, inputs):
    k = knowledge.build(inputs / "obs_initial_p0.json", inputs / "cl5-canonical-run.json", GENERATION, OWNER_SAVE_SHA)
    if k["problems"]:
        print("knowledge problems:", *k["problems"][:10], sep="\n  ", file=sys.stderr)
    rivers = sum(1 for p in k["plots"] if p["current"] and any(p["current"]["river_edges"].values()))
    return write(out / "knowledge-t128-p0.json", k), {
        "counts": k["counts"], "context": k["context_qualification"], "problems": len(k["problems"]),
        "visible_with_river_edges": rivers, "identity": {kk: k["identity"][kk] for kk in ("viewer", "turn", "map", "save_sha256")},
        "observation_sha256": k["identity"]["observation"]["sha256"]}


def step3(out, inputs, know_path):
    cat = assets.Catalogs()
    know = json.loads(Path(know_path).read_text(encoding="utf-8"))
    db = assets.db_rows(inputs / "modded.db")
    diff = assets.compare_tables(db, cat)
    per_type, closures, id_errors = assets.resolve(know, db, cat)
    mats = assets.materials(cat)
    summary = assets.summarize(per_type, closures, id_errors, mats)
    doc = {"schema": "S2a-assets-1", "database": assets.db_identity(inputs / "modded.db"),
           "c6i_database_sha256": cat.render["profile"]["database"]["sha256"],
           "knowledge": {"path": str(know_path), "sha256": sha(know_path)},
           "art_continent_request": {"requested": "per-plot art continent", "value": None, "available": False,
                                     "reason": "absent from the audited viewer observation (C6-FEATURE3D-11, A6-C6I-ARTCONTINENT)"},
           "table_differences": diff, "id_errors": id_errors, "per_type": per_type,
           "fxsxml_closures": closures, "materials": mats, "summary": summary,
           "boundary": "candidates for loading diagnostics/budgets, not a draw list; no winner, variant, piece or slot chosen"}
    diff_counts = {k: len(v["differences"]) for k, v in diff.items() if k != "landmarks"}
    lm = diff["landmarks"]
    return write(out / "assets-t128-p0.json", doc), {
        **{k: v for k, v in summary.items() if k != "unresolved_files"},
        "unresolved_files": summary["unresolved_files"][:60],
        "db_vs_c6i_differences": diff_counts,
        "landmarks": {k: (len(v) if isinstance(v, list) else v) for k, v in lm.items()},
        "db_join_matches_c6i": {e["type"]: e["db_join_matches_c6i"] for k in ("per_feature", "per_resource") for e in per_type[k]}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "out")
    ap.add_argument("--install", default=GAME)
    ap.add_argument("--mods", default=MODS)
    ap.add_argument("--evidence", type=Path)
    args = ap.parse_args()
    args.out = args.out.resolve()  # junction -> real E: path in the evidence
    inputs = stage_inputs(args.out)
    ctx = vectors.Context(args.install, args.mods)
    vec = vectors.run(ctx)
    f1, s1 = step1(args.out, ctx)
    f2, s2 = step2(args.out, inputs)
    f3, s3 = step3(args.out, inputs, Path(f2["path"]))
    ev = {"schema": "S2a-evidence-1", "role": "IMPLEMENTER under 14a: client/spec contracts and vectors only",
          "inputs": {n: {"source": str(s), "sha256": h} for n, (s, h) in INPUTS.items()},
          "outputs": {"world": f1, "knowledge": f2, "assets": f3},
          "vectors": {k: ({kk: vv for kk, vv in v.items()} if k != "not_in_scope" else {"count": len(v)})
                      for k, v in vec.items()},
          "step1": s1, "step2": s2, "step3": s3,
          "native": "NOT RUN: no game, engine, native core or renderer started"}
    print(json.dumps({k: ev[k] for k in ("vectors", "outputs")}, indent=1))
    print(json.dumps({"step2": s2["counts"], "step3": {k: s3[k] for k in ("candidates_total", "unresolved_total")}}))
    if args.evidence:
        args.evidence.write_text(json.dumps(ev, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    bad = any(vec[s]["FAIL"] or vec[s]["NOT RUN"] for s in ("step1", "step2", "step3"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
