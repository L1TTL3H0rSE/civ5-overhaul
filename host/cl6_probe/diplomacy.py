"""Two real native introductions in one update, interactive decisions and standalone replay."""
import argparse
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core,turn


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl6')
    args=parser.parse_args();out=args.out.resolve()
    assert (ROOT/'host/work/cl6').resolve() in out.parents and not out.exists()
    out.mkdir();setup=ROOT/'host/cl6_probe/two_introductions.lua'
    os.environ.update(cl3.ENVIRONMENT,CIV5_CL6_ROOT='D:/civ5-cl6-20261011',CIV5_R12_LAB_SCRIPT=str(setup),CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    bundle=args.bundle.resolve();save=(cl3.WORK/cl3.SAVE).resolve();mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),fixture=cl3.info(setup),
        binaries=[cl3.info(bundle/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')],
        core=dict(commands=[],pending_dialogs=[],query_pending_legal=True))
    cl3.write(out/'run.json',report);core=Core(bundle,out)
    try:
        report['core']['load']=core.open(out/'core',save,mods)
        turn(core,out,report,refusal=True)
        rows=[cl3.json.loads(line) for line in (out/'core/simultaneous_diplomacy.jsonl').read_text().splitlines()]
        assert len(rows)==1 and rows[0]['count']==1 and rows[0]['native_update']>0
        accepted=[p for p in report['core']['pending_dialogs'] if p['answer']['status']=='ok']
        speakers=[int(p['request'].split()[7]) for p in accepted[:2]]
        assert speakers==[rows[0]['head'],rows[0]['queued']] and len(set(speakers))==2
        assert all(p['descriptor']['native_message'] and p['descriptor']['message_provenance'] for p in accepted[:2])
        report['same_native_update']=rows;report['ordered_introductions']=speakers
        report['core']['final_ui_state']=core.json('ui_state')
        assert report['core']['final_ui_state']['diplomacy']['speaker']==-1
        core.close();report['host']=cl3.replay(bundle/'civ5host64.exe',out,save,mods,report['core'])
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_unchanged']=cl3.info(save)==report['input'];cl3.write(out/'run.json',report)
    print(report['status'],report['ordered_introductions'],flush=True)


if __name__=='__main__':main()
