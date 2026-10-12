"""Isolate the four original Squads option writes at the C5b pending boundary."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl8_probe.pending import Client
from host.cl3_probe import run as cl3


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--squads',action='store_true')
    parser.add_argument('--notifications',action='store_true')
    parser.add_argument('--military',action='store_true')
    args=parser.parse_args(); out=args.out.resolve()
    assert (ROOT/'host/work/cl8').resolve() in out.parents and not out.exists()
    out.mkdir()
    os.environ.update(cl3.ENVIRONMENT,CIV5_CL8_ROOT='D:/civ5-cl8-20261012',
                      CIV5_STATE_DUMP='1',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save=cl3.WORK/cl3.SAVE; mods=out/'mods.json'; cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),squads=args.squads,notifications=args.notifications)
    core=Client((ROOT/'host/out/cl8').resolve(),out)
    try:
        report['load']=core.open(out/'core',save,mods)
        getter='''local rows={}; for u in Players[Game.GetActivePlayer()]:Units() do
          rows[#rows+1]={id=u:GetID()} end; return rows'''
        report['units_before']=core.execute(getter,1)[0]
        if args.squads:
            source=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS/(4a) Squads for VP/UI/Squads.lua"
            text=source.read_bytes().decode('latin-1')
            start=text.index('function SquadsOptionChanged(')
            stop=text.index('LuaEvents.SQUADS_OPTIONS_CHANGED.Add',start)
            report['source']=cl3.info(source); report['original_handler']=text[start:stop]
            core.execute(text[start:stop]+"\nSquadsOptionChanged('SquadsEndMovementType',0)")
        report['units_after']=core.execute(getter,1)[0]
        if args.military:
            source=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS/(2) Vox Populi/Core Files/Overrides/Demographics.lua"
            text=source.read_bytes().decode('latin-1'); start=text.index('function GetArmyValue(')
            handler=text[start:text.index('\nend',start)+4]
            report['military_source']=cl3.info(source); report['military_handler']=handler
            report['military']=core.execute(handler+'''\nlocal rows={}; for p=0,43 do
              rows[#rows+1]={player=p,value=GetArmyValue(p)} end; return rows''',1)[0]
        if args.notifications:
            report['ui_before']=core.json('ui_state')
            core.checked(core.dll.civ5core_ui_rebroadcast_notifications(core.handle))
            core.checked(core.dll.civ5core_ui_update_notifications(core.handle))
            report['ui_after']=core.json('ui_state')
        reply=core.json('end_turn_interactive',90000)
        assert reply['status']=='pending_decision' and reply['legal']['diplomacy']['from']==9
        report['reply']=reply
        report['snapshot']=cl3.read(out/'core/snap_step_1.json')
        report['observation']=cl3.info(out/'core/obs_step_1_p0.json')
        report['state_dump']=cl3.info(out/'core/state_step_1.bin')
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error)); raise
    finally:
        core.close(); report['input_unchanged']=cl3.info(save)==report['input']
        cl3.write(out/'run.json',report)
    print(report['status'],report['snapshot']['volatile'],flush=True)


if __name__=='__main__': main()
