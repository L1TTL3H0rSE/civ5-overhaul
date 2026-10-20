"""S2a step 2: player knowledge projection from a qualified CL4/CL5 viewer observation.

Only the player_v1 v2 viewer observation is read. No full-world audit, snapshot
or unrestricted core getter fills anything: hidden plots keep current=null and
only the remembered owner/improvement/route; omitted plots are unrevealed only
when the observation context is qualified complete and unrestricted.
"""
import hashlib
import json
from pathlib import Path

UNREVEALED, HIDDEN, VISIBLE, UNKNOWN = "unrevealed", "revealed-hidden", "visible", "UNKNOWN"
STATE_CODE = {UNREVEALED: "U", HIDDEN: "H", VISIBLE: "V", UNKNOWN: "?"}
EDGES = ("east", "southeast", "southwest")  # IsWOfRiver, IsNWOfRiver, IsNEOfRiver presence


def classify(context, present, visible):
    """C6-FOG3D-02: omission means unrevealed only in a qualified context."""
    if present:
        return VISIBLE if visible else HIDDEN
    ok = context.get("complete") and context.get("unrestricted") and context.get("viewer_valid")
    return UNREVEALED if ok else UNKNOWN


def river_coverage(version, visible, current, remembered_route):
    """C6-RIVERROAD3D-05: presence needs v2, a visible plot and three booleans; flow never."""
    edges = (current or {}).get("river_edges") if version >= 2 else None
    topology = bool(visible and isinstance(edges, dict) and all(isinstance(edges.get(k), bool) for k in EDGES))
    return {"river_topology_available": topology, "river_flow_available": False,
            "remembered_route": remembered_route, "pillage_available": bool(visible and current is not None)}


def qualified_resource(team_filtered_value, raw_unrestricted_value=None):
    """C6-FEATURE3D-09: only the team-qualified value; never the unrestricted fallback."""
    return {"render_resource_candidate": team_filtered_value, "use_unrestricted_fallback": False}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_qualification(run_path, observation_sha):
    """Context from the producing run: PASS and byte-equal to the independent host."""
    run = json.loads(Path(run_path).read_text(encoding="utf-8"))
    hits = []

    def walk(node):
        if isinstance(node, dict):
            left = node.get("observation_left")
            if isinstance(left, dict) and left.get("sha256") == observation_sha:
                hits.append(node)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(run)
    equal = [h for h in hits if h.get("observation_bytes_equal") is True and h.get("status") == "PASS"
             and h.get("observation_right", {}).get("sha256") == observation_sha]
    return {"run_status": run.get("status"), "save": run.get("input"), "parity_records": len(equal),
            "independent_host_byte_equal": bool(equal) and run.get("status") == "PASS"}


def project(obs, context):
    """Return (knowledge dict, problems). Problems make the projection unqualified."""
    problems = []
    w, h = obs["map"]["width"], obs["map"]["height"]
    if obs.get("version") != 2:
        problems.append(f"observation version {obs.get('version')} != 2")
    term = obs.get("terminal", {}).get("reason", {})
    if term.get("observer") is not False or obs["viewer"].get("player", -1) < 0:
        problems.append("viewer is not a valid non-observer player")
    by_xy = {}
    for p in obs["plots"]:
        xy = (p["x"], p["y"])
        if not (0 <= xy[0] < w and 0 <= xy[1] < h) or xy in by_xy:
            problems.append(f"plot {xy} out of range or duplicated")
        by_xy[xy] = p
        cur = p["current"]
        if p["visible"] and (cur is None or not river_coverage(2, True, cur, p["route"])["river_topology_available"]):
            problems.append(f"visible plot {xy} lacks current/river coverage")
        if not p["visible"] and cur is not None:
            problems.append(f"hidden plot {xy} exposes current")
    if problems:
        context = dict(context, complete=False)
    state, plots = [], []
    for y in range(h):
        for x in range(w):
            p = by_xy.get((x, y))
            cls = classify(context, p is not None, p and p["visible"])
            state.append(STATE_CODE[cls])
            if p is None:
                continue
            rec = {"x": x, "y": y, "state": cls,
                   # remembered layer: owner/improvement/route only (C6-FOG3D-02)
                   "remembered": {"owner": p["owner"], "improvement": p["improvement"], "route": p["route"]},
                   "remembered_terrain": None, "remembered_feature": None, "remembered_resource": None,
                   "current": None}
            if p["visible"]:
                c = p["current"]
                rec["current"] = {
                    "plot_type": c["plot_type"],
                    "terrain": {"id": c["terrain"], "type": c["symbols"]["terrain"]},
                    "feature": {"id": c["feature"], "type": c["symbols"]["feature"]},
                    "resource": qualified_resource({"id": c["resource"], "type": c["symbols"]["resource"]})["render_resource_candidate"],
                    "improvement": {"id": p["improvement"], "type": c["symbols"]["improvement"]},
                    "improvement_pillaged": c["improvement_pillaged"], "route_pillaged": c["route_pillaged"],
                    "river_edges": {k: c["river_edges"][k] for k in EDGES}, "river_flow": None,
                    "art_continent": None,
                }
            plots.append(rec)
    counts = {cls: state.count(code) for cls, code in STATE_CODE.items()}
    return {"map": [w, h], "state_rows": ["".join(state[y * w:(y + 1) * w]) for y in range(h)],
            "state_legend": STATE_CODE, "counts": counts, "plots": plots}, problems


def build(observation_path, run_path, generation, save_sha):
    obs_bytes = Path(observation_path).read_bytes()
    obs = json.loads(obs_bytes)
    obs_sha = hashlib.sha256(obs_bytes).hexdigest()
    qual = run_qualification(run_path, obs_sha)
    if qual["save"]["sha256"] != save_sha:
        raise SystemExit(f"observation run save {qual['save']['sha256']} != owner save {save_sha}")
    context = {"complete": qual["independent_host_byte_equal"], "unrestricted": True,
               "viewer_valid": obs["terminal"]["reason"].get("observer") is False}
    know, problems = project(obs, context)
    return {
        "schema": "S2a-knowledge-1",
        "identity": {
            "viewer": obs["viewer"], "turn": obs["turn"], "map": know["map"], "wrap": [False, False],
            "save_sha256": save_sha,
            "observation": {"path": str(observation_path), "bytes": len(obs_bytes), "sha256": obs_sha,
                            "version": obs["version"], "generation": generation},
            "producer_run": {"path": str(run_path), "sha256": sha256(run_path), **qual},
        },
        "context_qualification": context, "problems": problems,
        "sources_not_used": ["observation_audit_*", "snapshot", "unrestricted core getters", "save census"],
        "unavailable": {"art_continent": "absent from audited observation interface (A6-C6I-ARTCONTINENT)",
                        "river_flow": "not exposed by v2 projection", "lake": "no qualified lake provider",
                        "hidden_terrain_history": "cold load has no qualified history provider"},
        **know,
    }
