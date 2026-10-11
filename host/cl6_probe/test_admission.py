import json
from types import SimpleNamespace
import unittest
from unittest.mock import mock_open,patch

from host import disk_gate


class Admission(unittest.TestCase):
    def check_wait(self,samples,files):
        output=mock_open()
        with patch.dict('os.environ',CIV5_CL6_ROOT='D:/civ5-cl6-20261011'), \
             patch.object(disk_gate.subprocess,'run',side_effect=[SimpleNamespace(stdout=str(n)) for n in samples]), \
             patch.object(disk_gate.Path,'rglob',side_effect=files), \
             patch.object(disk_gate.Path,'mkdir'),patch.object(disk_gate.Path,'open',output), \
             patch.object(disk_gate.time,'sleep') as sleep:
            result=disk_gate.wait('test','admission.jsonl')
            sleep.assert_called_once_with(60)
        records=[json.loads(call.args[0]) for call in output().write.call_args_list]
        self.assertEqual([r['wait_seconds'] for r in records],[60,0])
        self.assertEqual(result['wait_seconds'],0)

    def test_c_and_d_admission_are_both_required(self):
        self.check_wait([9.9,100,10,60],[[],[]])
        self.check_wait([100,59.9,100,60],[[],[]])

    def test_task_usage_cannot_reach_sixty_gib(self):
        large=SimpleNamespace(is_file=lambda:True,stat=lambda:SimpleNamespace(st_size=60*1024**3))
        self.check_wait([100,100,100,100],[[large],[]])


if __name__=='__main__':unittest.main()
