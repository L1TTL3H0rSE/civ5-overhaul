"""Compare loaded ICvPreGame1 JSON with opt-in root Lua, preserving absence and zero."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core, turn


def inspect(core):
    native = core.json('pregame')
    lua = core.execute('local rows={}; for i=0,63 do rows[#rows+1]={player=i,claim=PreGame.GetSlotClaim(i),'
        'status=PreGame.GetSlotStatus(i),nickname_displayed=PreGame.GetNickName(i),civilization=PreGame.GetCivilization(i),'
        'leader=PreGame.GetLeaderType(i),team=PreGame.GetTeam(i)} end; return rows',1)[0]
    assert len(lua) == len(native['slots']) == 64
    for a,b in zip(lua,native['slots']):
        assert all(a[key] == b[key] for key in a), (a,b)
    absent = core.execute('return select("#",PreGame.GetGameOption("CL6_MISSING_OPTION")), '
        'select("#",PreGame.GetMapOption("CL6_MISSING_OPTION")), '
        'pcall(PreGame.GetSlotClaim,-1), pcall(PreGame.GetSlotStatus,64)', 4)
    assert absent == [0,0,False,False], absent
    for map_option,rows in ((False,native['game_options']),(True,native['map_options'])):
        method = 'GetMapOption' if map_option else 'GetGameOption'
        for row in rows:
            args = json.dumps(row['name'])
            value = core.execute('return select("#",PreGame.'+method+'('+args+')), PreGame.'+method+'('+args+')',2)
            assert value == [1,row['value']], (row,value)
    runtime = core.execute('return PreGame.GetMapSeed(),PreGame.GetSyncSeed(),PreGame.IsMultiplayerGame(),'
        'PreGame.IsHotSeatGame(),PreGame.GetTurnTimer(),PreGame.GetEndTurnTimerLength(),'
        'select("#",PreGame.GetPitbossTurnTime()),PreGame.GetPitbossTurnTime()',8)
    assert runtime[:6] == [native[k] for k in ('map_seed','sync_seed','multiplayer','hotseat','turn_timer','end_turn_timer_length')]
    assert runtime[6:] == ([1,native['pitboss_turn_time']] if native['extension_available'] else [0,None])
    return dict(native=native, lua_slots=lua, missing_option_result_counts=absent[:2], invalid_slot_refusals=absent[2:], runtime=runtime)


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl6')
    args=parser.parse_args(); out=args.out.resolve()
    assert (ROOT/'host/work/cl6').resolve() in out.parents and not out.exists()
    out.mkdir(); os.environ.update(cl3.ENVIRONMENT,CIV5_CL6_ROOT='D:/civ5-cl6-20261011',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save=(cl3.WORK/cl3.SAVE).resolve(); mods=out/'mods.json'; cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),core=dict(commands=[],pending_dialogs=[]))
    cl3.write(out/'run.json',report)
    core=Core(args.bundle.resolve(),out)
    cl3.signature(core.dll,'civ5core_pregame',c.c_char_p,[c.c_uint64])
    cl3.signature(core.dll,'civ5core_lua_install_pregame',c.c_int,[c.c_uint64,c.c_void_p])
    try:
        report['load']=core.open(out/'core',save,mods)
        core.execute('PreGame={CL6Sentinel=17}; CL6OriginalPreGame=PreGame')
        core.checked(core.dll.civ5core_lua_install_pregame(core.handle,core.state))
        assert core.execute('return PreGame==CL6OriginalPreGame,PreGame.CL6Sentinel',2)==[True,17]
        report['t128']=inspect(core); cl3.write(out/'run.json',report)
        turn(core,out,report)
        report['t129']=inspect(core)
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error)); raise
    finally:
        core.close(); report['input_unchanged']=cl3.info(save)==report['input']; cl3.write(out/'run.json',report)
    print('PASS',report['t128']['native']['slots'][0],flush=True)


if __name__=='__main__': main()
