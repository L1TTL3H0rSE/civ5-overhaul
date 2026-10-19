"""CL16 quick harness check at idle after load (no T128): context load, init listeners, update ticks."""
import argparse,os
from common import WORK,BUNDLE,cl3,configure
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'host/cl10_probe'))
from pregame import Probe
import r129


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--name',required=True);args=parser.parse_args();configure()
    os.environ.update(CIV5_CL10_READ_LAB='1',CIV5_CL12_READ_LAB='1',CIV5_STATE_DUMP='1')
    out=(WORK/args.name).resolve();out.mkdir();cl3.WORK=WORK/'inputs'
    save=(WORK/'inputs'/cl3.SAVE).resolve();mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    core=Probe(BUNDLE.resolve(),out);core.mandatory=True;report=dict()
    import ctypes as c
    cl3.signature(core.dll,'civ5core_cl10_probe_snapshot',c.c_int,[c.c_uint64,c.c_char_p])
    try:
        report['load']=core.open(out/'core',save,mods)
        r129.prepare(core,report,out)
        s=report['r129_setup'];print('INIT',s['cityview_load'],s['init_listener_errors'],flush=True)
        print('ACTIVE',{k:v for k,v in s['active_player_event'].items() if k!='rows'},flush=True)
        for env in ('NotificationPanel','TopPanel'):
            print('UPDATE',env,core.execute(f'pcall(Events.SerialEventGameDataDirty);local u=rawget(CL16Env_{env}.ContextPtr,"__update");local ok,err=xpcall(u or error,debug.traceback);return {{ok=ok,err=tostring(err),ticked=u~=nil,errors=CL16ListenerErrors}}',1)[0],flush=True)
    finally:
        core.close();cl3.write(out/'run.json',report)


if __name__=='__main__':main()
