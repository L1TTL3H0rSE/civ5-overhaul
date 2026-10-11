import unittest
from host.cl5_probe.run import choose_mandatory


class MandatoryProduction(unittest.TestCase):
    def test_prefers_buildings_and_keeps_native_flags_for_unit_fallback(self):
        def action(kind,symbol,order=0):
            return dict(type=kind,symbol=symbol,unit=7,x=order,y=4)
        building=action('production_push','BUILDING_Z',1)
        unit=action('production_push','UNIT_A')
        old_unit=action('train','UNIT_A')
        observation=dict(mandatory=dict(production=[7]))
        self.assertEqual(choose_mandatory(dict(commands=[unit,old_unit,building]),observation),building)
        self.assertEqual(choose_mandatory(dict(commands=[old_unit,unit]),observation),unit)
