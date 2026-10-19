"""CL20: fresh-process reload of the private M4 save (civ5core_load_private before Lua attachment, as C7d's fresh load);
writes the loaded state hash and observation for m4.py's equality check. Never writes outside its own run directory."""
import argparse
import ctypes as c
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from common import ROOT,WORK,BUNDLE,cl3,configure,STATIC_YIELDS
sys.path.insert(0,str(ROOT/'host/cl10_probe'))
from pregame import Probe


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);parser.add_argument('--source',type=Path,required=True);parser.add_argument('--save',type=Path,required=True)
    args=parser.parse_args();configure()
    os.environ.update(CIV5_CL10_READ_LAB='1',CIV5_CL12_READ_LAB='1',CIV5_STATE_DUMP='1');os.environ.pop('CIV5_CL7_LAB_CASE',None)
    out=(WORK/args.name).resolve();out.mkdir();cl3.WORK=WORK/'inputs'
    report=dict(status='RUNNING',save=cl3.info(args.save),started=time.time(),binaries=[cl3.info(BUNDLE/n) for n in ('civ5core64.dll','CvGameCore_Expansion2.dll')])
    core=Probe(BUNDLE.resolve(),out)
    for name,result,argtypes in (('load_private',c.c_int,[c.c_uint64,c.c_char_p,c.c_char_p]),('set_tutorial_settings',c.c_int,[c.c_uint64,c.c_char_p]),
                                 ('cl10_probe_snapshot',c.c_int,[c.c_uint64,c.c_char_p])):
        cl3.signature(core.dll,'civ5core_'+name,result,argtypes)
    def load(handle,path):
        core.checked(core.dll.civ5core_set_tutorial_settings(handle,cl3.encoded(args.source/'UserSettings.ini')))
        return core.dll.civ5core_load_private(handle,cl3.encoded(args.save.parent),path)
    core.dll.civ5core_load_save=load
    try:
        report['load']=core.open(out/'core',args.save,args.source/'mods.json')
        observation=core.json('observe')
        report['static_yields']=core.execute(STATIC_YIELDS,1)[0]
        core.checked(core.dll.civ5core_cl10_probe_snapshot(core.handle,b'reload'))
        path=out/'core'/'state_cl10_reload.bin';data=path.read_bytes()  # kept for m4.py's byte diff, deleted there
        report.update(state=dict(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data)),observation=observation,
            observation_sha256=hashlib.sha256(json.dumps(observation,sort_keys=True).encode()).hexdigest(),status='PASS')
    except Exception as error:
        report.update(status='FAIL',error=str(error)[:1500]);raise
    finally:
        core.close();report['finished']=time.time();cl3.write(out/'run.json',report)
    print(report['status'],args.name)


if __name__=='__main__':main()
