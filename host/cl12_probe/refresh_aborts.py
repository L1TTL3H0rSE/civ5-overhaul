"""Remove the one retained CL10 abort entry now implemented by the CL11 formatter."""
import subprocess
from common import ROOT,WORK,cl3,configure,gate
from host import r1_stubs


def main():
    configure();report=dict(status='RUNNING',bundles=[])
    try:
        for name in ('build-cl12','dev-cl12'):
            bundle=ROOT/'host/out'/name
            path=bundle/'CvGameCore_Expansion2-abort.json'
            rows=cl3.read(path)
            removed=[r for r in rows if 'Localization::String::PushArgument(float)' in r['signature']]
            assert len(removed)==1,removed
            kept=[r for r in rows if r not in removed]
            before=[cl3.info(bundle/('CvGameCore_Expansion2-abort'+ext)) for ext in ('.obj','.s','.json')]
            generated=r1_stubs.generate([r['symbol'] for r in kept],bundle/'CvGameCore_Expansion2-abort.s')
            cl3.write(path,generated)
            recipe=cl3.read(bundle/'build.json')
            command=next(r['argv'] for r in recipe['commands'] if r['name']=='CvGameCore_Expansion2-abort')
            gate('CL12 retained abort object '+name,6144)
            child=subprocess.run(command,capture_output=True)
            (WORK/('refresh-aborts-'+name+'.log')).write_bytes(child.stdout+child.stderr)
            assert child.returncode==0,(child.stdout+child.stderr).decode(errors='replace')
            report['bundles'].append(dict(bundle=name,before=before,removed=removed,
                remaining=len(generated),object=cl3.info(bundle/'CvGameCore_Expansion2-abort.obj')))
        report['status']='PASS'
    finally:cl3.write(WORK/'refresh-aborts.json',report)


if __name__=='__main__':main()
