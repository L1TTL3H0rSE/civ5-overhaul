import json
from pathlib import Path
import tempfile
import unittest

from host.cl0_probe import compare, surface, pins, write
from host.cl0_inventory import virtual_declarations


class EvidenceChecks(unittest.TestCase):
    def test_interface_destructor_does_not_hide_first_method(self):
        declarations=virtual_declarations('virtual ~Args(){}; virtual unsigned Push(bool b) = 0;\nvirtual void PushNULL() = 0;')
        self.assertEqual(declarations,['unsigned Push(bool b)','void PushNULL()'])

    def test_equality_rejects_changed_journal_and_missing_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots=[Path(tmp)/name for name in ('v2','measured')]
            snapshot={}
            for path in pins.PATHS:
                target=snapshot
                pieces=path.split('.')
                for piece in pieces[:-1]:
                    target=target.setdefault(piece,{})
                target[pieces[-1]]=0
            for root in roots:
                root.mkdir()
                write(root/'measurement-manifest.json',dict(exit_code=0,verdict='PASS'))
                write(root/'result.json',dict(status='pass'))
                write(root/'snap_initial.json',snapshot)
                (root/'events.jsonl').write_text('{"event":"turn"}\n')
            self.assertEqual(compare(roots)['status'],'PASS')
            (roots[1]/'events.jsonl').write_text('{"event":"different"}\n')
            self.assertEqual(compare(roots)['status'],'FAIL')
            del snapshot['players']
            write(roots[1]/'snap_initial.json',snapshot)
            with self.assertRaisesRegex(ValueError,'Missing measured PATH'):
                compare(roots)

    def test_surface_refuses_missing_turn_and_shutdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            write(root/'cl0-test-1.json',dict(reason='turn_end',turn_end_sequence=1))
            with self.assertRaisesRegex(ValueError,'Missing/extra turn markers'):
                surface(root,10)
            with self.assertRaisesRegex(ValueError,'shutdown'):
                surface(root,1)


if __name__=='__main__':
    unittest.main()
