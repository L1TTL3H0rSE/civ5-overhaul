"""Fresh-process H140 reload and separately labelled H141 continuation, each producer's own v2."""
import argparse
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl5_probe.interactive import Core,turn
from host.cl5_probe.run import choose_mandatory,submit
from host.cl3_probe import run as cl3


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(); out=args.out.resolve(); source=args.source.resolve(); bundle=args.bundle.resolve()
    cl3.require((ROOT/'host/work/cl5').resolve() in out.parents and not out.exists(),'new private reload output required')
    previous=cl3.read(source/'run.json'); cl3.require(previous['status']=='PASS' and previous['m4_turns']==10,'qualified H140 source required')
    out.mkdir(); os.environ.update(cl3.ENVIRONMENT); os.environ['CIV5_CL4_DISK_GATE_LOG']=str(out/'disk-gates.jsonl')
    report=dict(status='RUNNING',source=cl3.info(source/'run.json'),scope='fresh process reload; separately labelled H141 continuation',
        binaries=[cl3.info(bundle/name) for name in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')],
        core=dict(commands=[],pending_dialogs=[],ui_states={}))
    core=Core(bundle,out); start=time.perf_counter()
    try:
        report['core']['load']=core.open(out/'core',source/'checkpoint.c5rt',source/'mods.json')
        core.json('observe')
        report['fresh_reload']=cl3.compare_boundaries(source/'core',out/'core',previous['core']['final_suffix'],'initial')
        expected=cl3.read(source/'before-save-ui.json'); actual=core.json('ui_state')
        cl3.require(actual==expected,'fresh-process native UI persistence differs')
        report['fresh_ui_state']='PASS'; report['core']['ui_states']['initial']=actual
        for step in range(256):
            legal=core.json('legal_commands'); observation=core.json('observe'); action=choose_mandatory(legal,observation)
            if action is None:
                for unit in sorted(legal['units'],key=lambda u:u['id']):
                    types=('continue_mission',) if unit['can_continue_mission'] else ('fortify','sleep','skip') if unit['needs_order'] else ()
                    for kind in types:
                        action=next((a for a in legal['commands'] if a['type']==kind and a['unit']==unit['id']),None)
                        if action: break
                    if action: break
            if action: submit(core,out,report,action)
            else: break
        else: raise ValueError('H141 exceeded 256 commands')
        turn(core,out,report,mandatory=lambda *args:False)
        cl3.require(core.json('observe')['turn']==141,'continuation did not reach H141')
        report['core']['ui_states'][report['core']['final_suffix']]=core.json('ui_state')
        report['continuation']='PASS'; core.close()
        report['host']=cl3.replay(bundle/'civ5host64.exe',out,source/'host/checkpoint.c5rt',source/'mods.json',report['core'])
        report['status']='PASS'
    except Exception as error: report.update(status='FAIL',error=str(error)); print('FAIL',error,flush=True)
    finally:
        core.close(); report['seconds']=time.perf_counter()-start; cl3.write(out/'run.json',report)
    return int(report['status']!='PASS')


if __name__=='__main__': raise SystemExit(main())
