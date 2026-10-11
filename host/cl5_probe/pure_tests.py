"""Historical Python checks with all disposable files retained on D:; no native opt-ins."""
import argparse
import json
import os
from pathlib import Path
import sys
import shutil
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'host')]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('suite',choices=('host','stand','cl4','cl5'))
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(); out=args.out.resolve(); base=(ROOT/'host/work/cl5').resolve().parent
    assert base in out.parents and not out.exists()
    out.mkdir(); archive=out/'retained-removals'; archive.mkdir(); records=[]
    os.environ.update(TEMP=str(out),TMP=str(out),CIV5_REAL='0',CIV5_SESSION_REAL='0',CIV5_R1_NATIVE='0')
    tempfile.tempdir=str(out)
    def retain_file(path,*unused,**options):
        source=Path(path).resolve(); target=archive/(str(len(records))+'-'+source.name)
        assert base in source.parents and base in target.parents,'test removal outside private D: workspace'
        if not source.exists(): raise FileNotFoundError(source)
        assert source.is_file(),'only temporary file removal is emulated by a retained rename'
        source.rename(target); records.append(dict(request=str(source),retained=str(target)))
    def retain_directory(self): self._finalizer.detach()
    os.remove=os.unlink=retain_file
    tempfile.TemporaryDirectory.cleanup=retain_directory
    def retain_tree(path,*unused,**options):
        assert base in Path(path).resolve().parents,'cleanup outside private D: workspace'
    shutil.rmtree=retain_tree
    pattern='host/'+args.suite+'_probe' if args.suite in ('cl4','cl5') else args.suite
    names=['.'.join(p.relative_to(ROOT).with_suffix('').parts) for p in sorted((ROOT/pattern).glob('test*.py'))]
    suite=unittest.defaultTestLoader.loadTestsFromNames(names)
    if args.suite=='stand':
        from stand.test_stand import RealEngine,RunnerOnFakeHost
        assert RealEngine.__unittest_skip__,'never run implicit historical x86 fixtures'
        RunnerOnFakeHost.test_timeout_kills_only_its_tree=unittest.skip('NOT RUN: CL5 prohibits terminating even synthetic processes')(RunnerOnFakeHost.test_timeout_kills_only_its_tree)
    result=unittest.TextTestRunner(verbosity=1).run(suite)
    (out/'result.json').write_text(json.dumps(dict(status='PASS' if result.wasSuccessful() else 'FAIL',run=result.testsRun,
        skipped=[(str(t),reason) for t,reason in result.skipped],failures=[(str(t),e) for t,e in result.failures],errors=[(str(t),e) for t,e in result.errors],
        retention='TemporaryDirectory cleanup detached; explicit file removals renamed within private D: workspace',retained=records),indent=2)+'\n')
    return int(not result.wasSuccessful())


if __name__=='__main__': raise SystemExit(main())
