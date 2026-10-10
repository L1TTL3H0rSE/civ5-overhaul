import copy
import unittest

from host.cl1_memory import allocation_rates, memory_row
from host.test_cl1_surface import pair


class MemoryTests(unittest.TestCase):
    def test_negative_live_is_not_used_as_footprint(self):
        reports,_=pair()
        for r,allocated,requested,live in zip(reports,(100,350),(90,330),(-1000,-99999)):
            r['allocations']=[dict(family='global_new_delete', allocated_bytes=allocated,
                requested_bytes=requested, allocation_count=10, live_bytes=live)]
        result=allocation_rates(reports)
        rate=result['manual_window']['families']['global_new_delete']
        self.assertEqual(rate['allocated_bytes'],250)
        self.assertEqual(rate['requested_bytes'],240)
        self.assertEqual(rate['allocated_bytes_per_turn'],250)
        self.assertEqual(rate['allocated_bytes_per_second'],125)
        self.assertEqual(rate['requested_bytes_per_second'],120)
        self.assertEqual(len(result['negative_live_counter_snapshots']),2)
        self.assertTrue(result['live_gamecore_heap'].startswith('NOT MEASURABLE'))
        reports[-1]['allocations'][0]['allocated_bytes']=99
        with self.assertRaises(ValueError): allocation_rates(reports)

    def test_memory_keeps_private_and_image_accounting_separate(self):
        data=dict(status='PASS',errors=[],utc='2026-10-10T00:00:00+00:00',pid=1,target_bits=32,
            process_created_filetime=42,range=dict(bytes=100),
            bytes=dict(private_committed=30,image_committed=20,free=50),image_families=dict(exe=12,gamecore=8),
            largest_free_block=dict(bytes=50),unresolved_path_bytes=0,
            process_memory=dict(PrivateUsage=35,WorkingSetSize=25,PeakWorkingSetSize=40),
            regions=[dict(state=0x10000,base=hex(2**31-20),bytes=50)])
        row=memory_row(data)
        self.assertEqual(row['private_usage_bytes'],35)
        self.assertEqual(row['bytes']['private_committed'],30)
        self.assertEqual(row['below_2GiB_largest_free_block_bytes'],20)
        self.assertEqual(row['image_families']['d3d_driver'],0)
        for field in ('status','range','image_families'):
            changed=copy.deepcopy(data)
            changed[field]={'status':'INCOMPLETE','range':dict(bytes=99),'image_families':dict(gamecore=21)}[field]
            with self.subTest(field=field),self.assertRaises(ValueError): memory_row(changed)


if __name__ == '__main__':
    unittest.main()
