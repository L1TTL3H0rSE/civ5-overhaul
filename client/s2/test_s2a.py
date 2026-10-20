"""S2a checks: C6h/C6i vectors through the implementation, plus rejection cases.

python client/s2/test_s2a.py   (stdlib unittest; installed files read only)
"""
import copy
import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assets  # noqa: E402
import knowledge  # noqa: E402
import s2a  # noqa: E402
import vectors  # noqa: E402
import world  # noqa: E402

INSTALLED = Path(s2a.GAME).is_dir() and Path(s2a.MODS).is_dir()
CTX = vectors.Context(s2a.GAME if INSTALLED else None, s2a.MODS if INSTALLED else None)


def vec(family, vid):
    return next(v for v in json.loads(vectors.FILES[family].read_text(encoding="utf-8"))["vectors"] if v["id"] == vid)


class Vectors(unittest.TestCase):
    def test_in_scope_vectors_pass(self):
        r = vectors.run(CTX)
        for step in ("step1", "step2", "step3"):
            self.assertEqual(r[step]["FAIL"], [], step)
            if INSTALLED:
                self.assertEqual(r[step]["NOT RUN"], [], step)
        self.assertEqual(r["step1"]["total"], 111)

    def test_wrong_expectations_fail(self):
        cases = [
            ("c6h-world", "C6-WORLD.xy-23", lambda e: e["world_xy"].__setitem__(0, e["world_xy"][0] + .01), vectors.world_vector),
            ("c6h-world", "C6-WORLD.grid-6", lambda e: e.__setitem__("cube", [48, 33, -81]), vectors.world_vector),
            ("c6h-world", "C6-WORLD.dimensions-10-8-True", lambda e: e.__setitem__("mode", 0), vectors.world_vector),
            ("c6h-world", "C6-WORLD.raster--6401-1-True", lambda e: e.__setitem__("in_raster", True), vectors.world_vector),
            ("c6h-world", "C6-WORLD.height-80836", lambda e: e.__setitem__("z", 12.01), vectors.world_vector),
            ("c6h-world", "C6-WORLD.anchor-airbase", lambda e: e.__setitem__("anchor_world", [100, 200, 47]), vectors.world_vector),
            ("c6h-pick3d", "C6-PICK3D.world-grid-6", lambda e: e.__setitem__("grid", [165, 117]), vectors.pick_vector),
            ("c6h-pick3d", "C6-PICK3D.cube-round-0", lambda e: e.__setitem__("rounded", [1, 0, -1]), vectors.pick_vector),
            ("c6h-pick3d", "C6-PICK3D.store-narrow", lambda e: e.__setitem__("stored_grid", [40000, 0]), vectors.pick_vector),
            ("c6i-fog3d", "C6-FOG3D.omitted-incomplete", lambda e: e.__setitem__("classification", "unrevealed"), vectors.c6i_vector),
            ("c6i-riverroad3d", "C6-RIVERROAD3D.v2-incomplete", lambda e: e.__setitem__("river_topology_available", True), vectors.c6i_vector),
            ("c6i-feature3d", "C6-FEATURE3D.resource-suppressed", lambda e: e.__setitem__("render_resource_candidate", "RESOURCE_IRON"), vectors.c6i_vector),
            ("c6i-feature3d", "C6-FEATURE3D.join-art_def_resource_iron", lambda e: e["catalog_row_ids"].pop(), vectors.c6i_vector),
            ("c6i-material3d", "C6-MATERIAL3D.vfs-case-2", lambda e: e.__setitem__("winner", e["candidates"][0]), vectors.c6i_vector),
        ]
        if INSTALLED:
            cases.append(("c6h-world", "C6-WORLD.source-mountain", lambda e: e.__setitem__("red_max", 62964), vectors.world_vector))
        for fam, vid, mutate, fn in cases:
            v = copy.deepcopy(vec(fam, vid))
            self.assertIs(fn(CTX, v), True, vid)
            mutate(v["expected"])
            self.assertIs(fn(CTX, v), False, vid)


class World(unittest.TestCase):
    def test_axis_boundary_round_trip_and_handedness(self):
        p = np.array([[-1120.07, -1440.93, 12.0], [0, 0, 1]])
        for name, r in world.AXES.items():
            self.assertAlmostEqual(np.linalg.det(r), 1.0)
            np.testing.assert_allclose(world.from_renderer(world.to_renderer(p, name), name), p)
        np.testing.assert_allclose(world.to_renderer([0, 0, 1], "y-up-rh"), [0, 1, 0])   # native up -> +Y
        np.testing.assert_allclose(world.to_renderer([0, 1, 0], "y-up-rh"), [0, 0, -1])  # north -> -Z

    def test_every_owner_plot_picks_back_to_itself(self):
        b = world.basis(166, 118, False)
        for y in range(118):
            for x in range(166):
                w = world.grid_to_world(b, x, y)
                self.assertIsNone(w[2])
                self.assertEqual(world.world_to_grid(b, w[0], w[1])[0], [x, y])

    def test_anchor_z_unknown(self):
        a = world.named_anchors(CTX.spec)
        self.assertEqual(len(a), 7)
        self.assertTrue(all(p["loaded_ground_z"] is None and p["world"][2] is None for p in a))


def obs(plots, w=3, h=2, observer=False):
    return {"version": 2, "turn": 1, "viewer": {"player": 0, "team": 0}, "map": {"width": w, "height": h},
            "terminal": {"reason": {"observer": observer}}, "plots": plots}


EDGES = {"east": True, "southeast": False, "southwest": False}
CUR = {"plot_type": 2, "terrain": 1, "feature": -1, "resource": -1, "improvement_pillaged": False, "route_pillaged": False,
       "symbols": {"terrain": "TERRAIN_PLAINS", "feature": None, "resource": None, "improvement": None}, "river_edges": EDGES}
VIS = {"x": 0, "y": 0, "visible": True, "owner": 0, "improvement": -1, "route": 0, "current": CUR}
HID = {"x": 1, "y": 0, "visible": False, "owner": 3, "improvement": 5, "route": -1, "current": None}
OK = {"complete": True, "unrestricted": True, "viewer_valid": True}


class Knowledge(unittest.TestCase):
    def test_states_and_remembered_layers(self):
        k, problems = knowledge.project(obs([VIS, HID]), OK)
        self.assertEqual(problems, [])
        self.assertEqual(k["counts"], {"visible": 1, "revealed-hidden": 1, "unrevealed": 4, "UNKNOWN": 0})
        self.assertEqual(k["state_rows"], ["VHU", "UUU"])
        hidden = k["plots"][1]
        self.assertIsNone(hidden["current"])
        self.assertEqual(hidden["remembered"], {"owner": 3, "improvement": 5, "route": -1})
        self.assertIsNone(hidden["remembered_terrain"])
        self.assertIsNone(k["plots"][0]["current"]["river_flow"])
        self.assertIsNone(k["plots"][0]["current"]["art_continent"])

    def test_unqualified_context_never_claims_unrevealed(self):
        k, _ = knowledge.project(obs([VIS, HID]), dict(OK, complete=False))
        self.assertEqual(k["counts"]["UNKNOWN"], 4)
        self.assertEqual(k["counts"]["unrevealed"], 0)

    def test_malformed_observations_are_refused(self):
        bad_hidden = dict(HID, current=CUR)
        bad_edges = dict(VIS, current=dict(CUR, river_edges={"east": None, "southeast": False, "southwest": False}))
        for plots, extra in (([bad_hidden], {}), ([bad_edges], {}), ([VIS, VIS], {}), ([VIS], {"observer": True})):
            k, problems = knowledge.project(obs(plots, **extra), OK)
            self.assertTrue(problems)
            self.assertEqual(k["counts"]["unrevealed"], 0)


class Assets(unittest.TestCase):
    def test_duplicate_landmark_rows_map_one_to_one(self):
        row = dict(zip(assets.LANDMARK_FIELDS, ["Any", "Any", 1.0, "I", "SNAPSHOT", "T", "m.fxsxml", 1, None]))
        key = assets._lm_key(row)
        got = assets.db_landmarks({"landmarks": [row, dict(row), dict(row)]}, "T", {key: [7, 9]})
        self.assertEqual([r["catalog_row_id"] for r in got], [7, 9, None])

    def test_request_is_case_insensitive_and_reports_missing(self):
        cat = CTX.cat
        self.assertEqual(cat.request("Assets/X/Feature_Marsh.FXSXML")["status"], "resolved")
        self.assertEqual(cat.request("no_such_file.dds")["status"], "not-cataloged")


if __name__ == "__main__":
    unittest.main(verbosity=1)
