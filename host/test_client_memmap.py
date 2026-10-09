import ctypes
import unittest

from host import client_memmap as m


class MemoryMapTest(unittest.TestCase):
    def test_windows_x64_layout(self):
        self.assertEqual(ctypes.sizeof(m.MBI), 48)
        self.assertEqual(m.MBI.RegionSize.offset, 24)
        self.assertEqual(ctypes.sizeof(m.PMC), 80)

    def test_disjoint_accounting_and_paths(self):
        def row(size, state, kind=0, path=None):
            return dict(bytes=size, state=state, type=kind, path=path,
                        base='0x10000', allocation_base='0x10000')
        rows = [row(100, m.COMMIT, m.IMAGE, r'C:\game\CivilizationV.exe'),
                row(200, m.COMMIT, m.IMAGE, r'C:\mods\CvGameCore_Expansion2.dll'),
                row(300, m.COMMIT, m.MAPPED, r'C:\game\assets.fpk'),
                row(400, m.COMMIT, m.PRIVATE), row(500, m.RESERVE, m.PRIVATE),
                row(1000, m.FREE), row(2000, m.FREE)]
        got = m.summarize(rows, r'C:\game\CivilizationV.exe', r'C:\Windows')
        self.assertEqual(sum(got['bytes'].values()), 4500)
        self.assertEqual(got['used_address_bytes'], 1500)
        self.assertEqual(got['image_families'], {'exe': 100, 'gamecore': 200})
        self.assertEqual(got['largest_free_block']['bytes'], 2000)
        self.assertTrue(got['mapped_files'][0]['asset_pack'])
        self.assertEqual(m.image_family(r'C:\Windows\System32\nvwgf2um.dll', '', r'C:\Windows'), 'd3d_driver')
        self.assertEqual(m.image_family(r'C:\Windows\System32\ntdll.dll', '', r'C:\Windows'), 'system')


if __name__ == '__main__':
    unittest.main()
