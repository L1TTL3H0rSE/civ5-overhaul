"""Lightweight source-boundary checks; native geometry assertions run remotely with --play3d-self-test."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Play3DBoundaryTests(unittest.TestCase):
    def text(self, path):
        return (ROOT / path).read_text(encoding="utf-8")

    def test_game_surface_does_not_consume_measured_snapshot(self):
        source = self.text("src/play3d.cpp")
        for forbidden in ("c6Measured", "c6k-height", "surface-u16le", "613bc25e", "host/work/analysis"):
            self.assertNotIn(forbidden, source)
        self.assertIn('"--c6-surface-snapshot"', source)

    def test_measured_surface_still_refuses_play(self):
        source = self.text("src/c6_surface.cpp")
        self.assertIn('"--m3","--m4","--m4-generation","--play"', source)
        self.assertIn('legal["turn"].num(-1)==129', source)
        self.assertIn('legal["next_sequence"].num(-1)==4', source)

    def test_own_provider_is_explicit_and_precedes_measured_fallback(self):
        for name in ("m2_providers.cpp", "m2_renderapi.cpp", "m2_handles.cpp"):
            source = self.text("src/" + name)
            self.assertLess(source.index("play3dWorldTuple("), source.index("c6MeasuredWorldTuple("))
            self.assertIn('["play3d"].boolean())', source)

    def test_authoritative_snapshot_retains_visibility_guards(self):
        query = self.text("src/sv_snapshot.lua")
        self.assertLess(query.index("if p.visible then"), query.index("p.plot_type=plot:GetPlotType()"))
        self.assertIn("not u:IsInvisible(team,false,1)", query)
        self.assertIn("plot:GetResourceType(team)", query)

    def test_targeted_test_is_cpu_only_entry(self):
        main = self.text("src/main.cpp")
        entry = main.index('if(args.count("--play3d-self-test"))')
        self.assertLess(entry, main.index("assetSelfTest();"))
        self.assertIn('play3dSelfTest();puts("PASS Play3D CPU self-test");return 0;', main[entry:])


if __name__ == "__main__":
    unittest.main()
