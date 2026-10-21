"""S2b checks: G02 diagnostics, G03 joins, G04 rules, A07 closure — with rejection cases.

python client/s2/test_s2b.py   (stdlib unittest; synthetic indexes, repository catalogs, client DB if staged)
"""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assets  # noqa: E402
import s2b  # noqa: E402

CAT = assets.Catalogs()
OUT = Path(__file__).resolve().parent / "out"
DB = OUT / "inputs" / "modded.db"
KNOW = OUT / "knowledge-t128-p0.json"
INDEX = ["game/Resource/Common/MiscData.fpk::fx_triggers_resource_whale.ftsxml",
         "game/Resource/Common/MiscData.fpk::resource_whale_breach_breach.gr2",
         "mods/(2) Vox Populi/Assets/Models/Resources/Olives/pil_olive_trees_diff.dds",
         "mods/(2) Vox Populi/Assets/Models/Resources/Olives/olive_trees_diff.dds",
         "game/Resource/DX9/TerrainTextures.fpk::generic_gibraltar_d.dds"]


def knowledge_doc():
    gen = {"producer": "CL5 r4", "point": "initial load, before any command", "turn": 128, "file": "core/obs_initial_p0.json"}
    return {"identity": {"viewer": {"player": 0, "team": 0}, "turn": 128, "map": [166, 118], "wrap": [False, False],
                         "save_sha256": "6" * 64, "observation": {"sha256": "1" * 64, "generation": gen}}}


class Keys(unittest.TestCase):
    def test_mounted_key(self):
        self.assertEqual(s2b.key("Assets\\A\\Olive_Trees_DIFF.dds"), "olive_trees_diff.dds")
        self.assertEqual(s2b.key("game/x.fpk::Foo.FXSXML"), "foo.fxsxml")
        self.assertNotEqual(s2b.key("Popup.xml"), s2b.key("Popup.lua"))  # extension stays in the key

    def test_near_names_never_exact_and_same_extension(self):
        hits = s2b.near_names("olive_trees_diff.dds", INDEX + ["mods/x/olive_trees_diff.gr2"])
        self.assertNotIn("olive_trees_diff.dds", [h["key"] for h in hits])
        self.assertTrue(all(h["key"].endswith(".dds") for h in hits))


class G02(unittest.TestCase):
    def test_three_files_skip_with_reason(self):
        d = {x["key"]: x for x in s2b.g02(CAT, INDEX, {INDEX[2], INDEX[3]})}
        self.assertEqual(list(d), s2b.G02_FILES)
        for x in d.values():
            self.assertEqual(x["installed_exact"], [])
            self.assertEqual(x["loader_action"], "skip-with-reason")
            self.assertEqual(x["catalog"]["status"], "no-candidate")
        whale = d["fx_triggers_resource_whale_breach.ftsxml"]
        self.assertEqual(sorted(r["path"].rsplit("::")[-1] for r in whale["requested_by"]),
                         ["resource_whale.fxsxml", "resource_whale_industrial.fxsxml"])
        self.assertEqual({r["kind"] for r in whale["requested_by"]}, {"TimedTrigger"})
        self.assertIn("shipped nowhere", whale["owner_question"])
        olive = d["olive_trees_pil_diff.dds"]
        self.assertEqual(olive["near_names"][0]["key"], "pil_olive_trees_diff.dds")
        self.assertTrue(olive["near_names"][0]["same_tokens_permuted"])
        self.assertEqual(olive["near_names"][0]["imported_by_c4j"], [INDEX[2]])
        gib = d["generic_gibraltar_h.dds"]
        self.assertEqual([(r["by"], r["column"], r["material_id"]) for r in gib["requested_by"]], [("material-table", "heightmap", 54)])
        self.assertEqual([(a["value"], a["status"]) for a in gib["other_table_alternates"]], [("Euro_Mountain_Base_H.dds", "resolved")])

    def test_exact_hit_is_a_candidate(self):
        x = s2b.diagnose(CAT, "olive_trees_pil_diff.dds", INDEX + ["mods/m/Olive_Trees_PIL_DIFF.dds"], set())
        self.assertEqual(x["loader_action"], "load-candidate")
        self.assertTrue(x["catalog_gap"])  # C6i has no candidate, the installed tree does
        y = s2b.diagnose(CAT, "olive_trees_diff.dds", INDEX, set())
        self.assertEqual((y["loader_action"], y["catalog_gap"], y["reason"]), ("load-candidate", False, None))


class G04(unittest.TestCase):
    def test_generation_rule(self):
        self.assertEqual(s2b.check_generation(knowledge_doc()), [])
        if KNOW.exists():
            self.assertEqual(s2b.check_generation(json.loads(KNOW.read_text(encoding="utf-8"))), [])
        bad = []
        for mutate in (lambda d: d["identity"]["observation"].pop("generation"),
                       lambda d: d["identity"]["observation"]["generation"].pop("point"),
                       lambda d: d["identity"]["observation"]["generation"].__setitem__("turn", 129),
                       lambda d: d["identity"]["observation"].__setitem__("sha256", None),
                       lambda d: d["identity"].pop("save_sha256")):
            d = knowledge_doc()
            mutate(d)
            bad.append(s2b.check_generation(d))
        self.assertTrue(all(bad), bad)

    def test_generations_do_not_mix(self):
        a, b = knowledge_doc(), knowledge_doc()
        self.assertTrue(s2b.same_generation(a, b))
        b["identity"]["observation"]["generation"]["point"] = "after end turn"
        self.assertFalse(s2b.same_generation(a, b))
        c = knowledge_doc()
        c["identity"]["observation"]["sha256"] = "2" * 64
        self.assertFalse(s2b.same_generation(a, c))

    def test_wrap_bit(self):
        cases = [(6, False, False, []), (0, False, False, []), (2, False, False, []), (4, False, False, []),
                 (1, True, True, []), (7, True, True, [])]
        for flags, save, want, problems in cases:
            r = s2b.check_wrap({"flags": flags}, [save, False])
            self.assertEqual((r["header_wrap_x"], r["problems"]), (want, problems), flags)
        self.assertTrue(s2b.check_wrap({"flags": 6}, [True, False])["problems"])   # header/save disagree
        self.assertTrue(s2b.check_wrap({"flags": 7}, [False, False])["problems"])
        self.assertTrue(s2b.check_wrap({"flags": 6, "wrap_x": True}, [False, False])["problems"])  # misread bit
        self.assertEqual(s2b.check_wrap({"flags": 7}, [False, False])["profile_wrap"], [False, False])  # save decides


class G03(unittest.TestCase):
    def setUp(self):
        self.db = {"landmarks": [
            dict(Era="Any", State="Constructed", Scale=1.0, ImprovementType="ART_DEF_IMPROVEMENT_FARM", LayoutHandler="SNAPSHOT",
                 ResourceType=rt, Model=m, TerrainContour=1, Tech=None)
            for rt, m in (("ART_DEF_RESOURCE_WHEAT", "Assets/Buildings/Resources/Resource_Whale.fxsxml"),
                          ("ART_DEF_RESOURCE_NONE", "Medieval_Farm1.fxsxml"), ("ART_DEF_RESOURCE_RICE", None))]}
        plot = {"x": 1, "y": 2, "remembered": {"improvement": 3, "owner": 0, "route": 0},
                "current": {"improvement": {"id": 3, "type": "IMPROVEMENT_FARM"}, "improvement_pillaged": True,
                            "resource": {"id": 1, "type": "RESOURCE_WHEAT"}, "route_pillaged": False,
                            "river_edges": {"east": True, "southeast": False, "southwest": False}}}
        hidden = {"x": 9, "y": 9, "current": None, "remembered": {"improvement": 3, "owner": 0, "route": 1}}
        self.know = {"plots": [plot, hidden]}
        self.imps = {3: {"ID": 3, "Type": "IMPROVEMENT_FARM", "ArtDefineTag": "ART_DEF_IMPROVEMENT_FARM"}}
        self.routes = {0: {"ID": 0, "Type": "ROUTE_ROAD"}, 1: {"ID": 1, "Type": "ROUTE_RAILROAD"}}
        self.tags = {"RESOURCE_WHEAT": ["ART_DEF_RESOURCE_WHEAT", None]}

    def test_visible_only_join(self):
        g = s2b.g03(self.know, self.db, self.imps, self.routes, CAT, self.tags)
        self.assertEqual(g["id_errors"], [])
        (farm,) = g["improvements"]
        self.assertEqual((farm["plots"], farm["pillaged"], farm["chosen_row"]), ([[1, 2]], 1, None))
        self.assertEqual([r["resource_relation"] for r in farm["landmark_rows"]], ["plot-resource", "none", "other-resource"])
        self.assertEqual([r["type"] for r in g["routes"]], ["ROUTE_ROAD"])  # hidden plot's railroad is not read
        road = g["routes"][0]
        self.assertEqual(road["plots_with_river_edge"], 1)
        rr = next(m for m in road["model_candidates"] if m["model"].endswith("RoadsandRails_new.gr2"))
        self.assertTrue(rr["parts"] and all(p.startswith("Road_") for p in rr["parts"]))
        self.assertEqual(rr["status"], "resolved")
        models = {c["model"]: c["status"] for c in g["fxsxml_closures"]}
        self.assertEqual(models, {"Assets/Buildings/Resources/Resource_Whale.fxsxml": "resolved",
                                  "Medieval_Farm1.fxsxml": "resolved"})
        farm1 = next(c for c in g["fxsxml_closures"] if c["model"] == "Medieval_Farm1.fxsxml")
        self.assertEqual([(c["candidate"], c["declared"]) for c in farm1["closure"]],
                         [("game/Resource/Common/ImprovementModels.fpk::medieval_farm1.fxsxml", True)])
        s = s2b.g03_summary(g)
        self.assertIn("FX_Triggers_Resource_Whale_Breach.ftsxml (no-candidate)", s["unresolved_files"])
        self.assertNotIn("Medieval_Farm1.fxsxml (top-level)", s["unresolved_files"])

    def test_id_mismatch_is_an_error(self):
        know = copy.deepcopy(self.know)
        know["plots"][0]["current"]["improvement"]["type"] = "IMPROVEMENT_MINE"
        know["plots"][0]["remembered"]["route"] = 7
        g = s2b.g03(know, self.db, self.imps, self.routes, CAT, self.tags)
        self.assertEqual([e["table"] for e in g["id_errors"]], ["Improvements", "Routes"])


@unittest.skipUnless(DB.exists(), "client DB not staged (run s2b.py once)")
class A07(unittest.TestCase):
    def test_db_rows_outside_c6i(self):
        db = assets.db_rows(DB)
        index = ["game/Resource/Common/X.fpk::medieval_farm1.fxsxml"]
        rows = s2b.a07(CAT, db, index)
        self.assertEqual(len(rows), 36)
        closed = [r for r in rows if r["closed_by_c6i_catalogs"]]
        self.assertEqual(len(closed), 23)
        self.assertEqual(len(rows) - len(closed), 13)
        self.assertEqual({r["row"]["ResourceType"] for r in closed}, {"ART_DEF_RESOURCE_LAKE_FISH", "ART_DEF_FEATURE_VICTORIA_FALLS",
                         "ART_DEF_RESOURCE_NONE", "ART_DEF_RESOURCE_SUGAR"})
        farm1 = next(r for r in rows if (r["row"]["Model"] or "").endswith("Medieval_Farm1.fxsxml"))
        self.assertEqual((farm1["status"].split()[0], farm1["installed_exact"]), ("closed", []))


if __name__ == "__main__":
    unittest.main(verbosity=2)
