"""CL7 readback lifetime, opening-thread guard and exact suspended-turn replay."""
import argparse
import ctypes as c
import os
from pathlib import Path
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core,turn


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();bundle=args.bundle.resolve()
    cl3.require((ROOT/'host/work/cl7').resolve() in out.parents and not out.exists(),'fresh private CL7 output required')
    out.mkdir(parents=True)
    os.environ.update(cl3.ENVIRONMENT,CIV5_CL7_ROOT='D:/civ5-cl7-20261012',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    for key in ('CIV5_CL7_LAB_CASE','CIV5_CL5_LAB_CASE','CIV5_R12_LAB_SCRIPT','CIV5_R12_LAB_CASE','CIV5_CL6_SELECTION_LAB'):os.environ.pop(key,None)
    save=cl3.WORK/cl3.SAVE;mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),core=dict(commands=[],pending_dialogs=[],query_pending_legal=True,player_states={}))
    started=time.perf_counter();core=None;cl3.write(out/'run.json',report)
    try:
        core=Core(bundle,out);readback=cl3.signature(core.dll,'civ5core_player_state',c.c_char_p,[c.c_uint64])
        report['core']['load']=core.open(out/'core',save,mods)
        state=core.json('player_state');legal=core.json('legal_commands')
        cl3.require(state==core.json('player_state') and legal==core.json('legal_commands'),'readback changed idle state or sequence')
        report['core']['player_states']['initial']=state
        refused={}
        def wrong_thread():
            refused['null']=readback(core.handle) is None
            refused['error']=(core.dll.civ5core_last_error() or b'').decode('utf-8')
        worker=threading.Thread(target=wrong_thread);worker.start();worker.join()
        cl3.require(refused['null'] and 'opening thread' in refused['error'],'foreign-thread readback was not refused')
        cl3.require(state==core.json('player_state'),'foreign-thread refusal changed state');report['thread_guard']=refused
        turn(core,out,report,refusal=True)
        cl3.require(report['core']['pending_dialogs'],'no actual suspended diplomacy measured')
        report['core']['player_states'][report['core']['final_suffix']]=core.json('player_state')
        stale=core.handle;core.close()
        cl3.require(readback(stale) is None,'closed readback handle accepted');report['closed_guard']='PASS'
        report['host']=cl3.replay(bundle/'civ5host64.exe',out,save,mods,report['core'])
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        if core:core.close()
        report['input_unchanged']=cl3.info(save)==report['input'];report['seconds']=time.perf_counter()-started
        if not report['input_unchanged']:report.update(status='FAIL',error='owner input changed')
        cl3.write(out/'run.json',report)
    print(report['status'],len(report['core']['pending_dialogs']),'suspended readback boundaries',flush=True)


if __name__=='__main__':main()
