"""Native HUD transitions, callback delivery and copied-session negative selection cases."""
import argparse
import ctypes as c
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host import memory_gate
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core,turn


def drain(core):
    rows=[]
    while True:
        batch=core.json('ui_drain_callbacks')
        if not batch: return rows
        rows.extend(batch)


def city(core,lab):
    before=core.json('turn_timer')['semaphore']; drain(core)
    states=[]
    for up,expected in [(1,before+1),(1,before+1),(0,before),(0,before)]:
        assert core.dll.civ5core_ui_set_city_screen(core.handle,up)==1
        state=core.json('hud_ui');timer=core.json('turn_timer');events=drain(core)
        assert state['city_screen_up']==bool(up) and timer['semaphore']==expected
        assert [e['name'] for e in events].count('ui.updateCityScreen')==1
        states.append(dict(up=up,state=state,timer=timer,events=events))
    assert sum(e['name']=='CL6.CityScreenChanged' for r in states for e in r['events'])==2
    assert lab(1)==1
    assert core.json('hud_ui')['city_screen_blocked']
    assert core.dll.civ5core_ui_set_city_screen(core.handle,1)==2
    blocked=core.json('hud_ui');assert not blocked['city_screen_up'] and not drain(core)
    assert core.json('turn_timer')['semaphore']==before
    assert lab(0)==1
    assert core.dll.civ5core_ui_set_city_screen(core.handle,2)==0
    assert core.execute('return pcall(UI.SetCityScreenUp,1)',2)[0] is False
    core.execute('UI.incTurnTimerSemaphore(); UI.incTurnTimerSemaphore()')
    popup=core.json('hud_ui');assert popup['popup_semaphore']==2 and core.execute('return UI.IsPopupUp()',1)==[True]
    assert core.json('turn_timer')['semaphore']==before+2
    core.execute('UI.decTurnTimerSemaphore(); UI.decTurnTimerSemaphore()')
    assert core.json('turn_timer')['semaphore']==before and core.execute('return UI.IsPopupUp()',1)==[False]
    return dict(transitions=states,blocked_fixture=blocked,popup=popup,restored=core.json('hud_ui'))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl6')
    args=parser.parse_args();out=args.out.resolve(); assert (ROOT/'host/work/cl6').resolve() in out.parents and not out.exists()
    out.mkdir();os.environ.update(cl3.ENVIRONMENT,CIV5_CL6_ROOT='D:/civ5-cl6-20261011',CIV5_CL6_SELECTION_LAB='1',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save=(cl3.WORK/cl3.SAVE).resolve();mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),core=dict(commands=[],pending_dialogs=[]));cl3.write(out/'run.json',report)
    bundle=args.bundle.resolve();core=Core(bundle,out)
    cl3.signature(core.dll,'civ5core_lua_install_hud_ui',c.c_int,[c.c_uint64,c.c_void_p])
    cl3.signature(core.dll,'civ5core_ui_set_city_screen',c.c_int,[c.c_uint64,c.c_int])
    cl3.signature(core.dll,'civ5core_hud_ui',c.c_char_p,[c.c_uint64])
    try:
        report['load']=core.open(out/'core',save,mods)
        assert not core.dll.civ5core_hud_ui(core.handle), 'uninstalled must be unavailable, not false'
        core.execute('CL6OriginalUI=UI; UI.cl6_sentinel=42')
        core.checked(core.dll.civ5core_lua_install_hud_ui(core.handle,core.state))
        assert core.execute('return UI==CL6OriginalUI,UI.cl6_sentinel',2)==[True,42]
        memory_gate.wait('cl6-selection-fixture-library',out/'memory-gates.jsonl')
        kernel=c.WinDLL('kernel32',use_last_error=True)
        module=cl3.signature(kernel,'GetModuleHandleW',c.c_void_p,[c.c_wchar_p])('CvGameCore_Expansion2.dll')
        address=cl3.signature(kernel,'GetProcAddress',c.c_void_p,[c.c_void_p,c.c_char_p])(module,b'Civ5CL6SelectionLab')
        assert address
        lab=c.CFUNCTYPE(c.c_int,c.c_int)(address)
        report['t128']=city(core,lab);cl3.write(out/'run.json',report)
        turn(core,out,report)
        callbacks=drain(core);dirty=[e for e in callbacks if e['name']=='ui.setDirty'];assert dirty
        bits=list(report['t128']['restored']['dirty_bits'])
        for event in callbacks:
            if event['name']=='ui.makeInterfaceDirty': bits=[True]*len(bits)
            if event['name']=='ui.setDirty':
                values={arg['name']:arg['value'] for arg in event['payload']};bits[values['e']]=values['b']
        assert bits==core.json('hud_ui')['dirty_bits']
        assert all(a['seq']+1==b['seq'] for a,b in zip(callbacks,callbacks[1:]))
        report['dirty_delivery']=dict(callback_count=len(callbacks),events=dirty,state=core.json('hud_ui'))
        report['t129']=city(core,lab)
        core.checked(core.dll.civ5core_ui_rebroadcast_notifications(core.handle))
        core.checked(core.dll.civ5core_ui_update_notifications(core.handle));drain(core)
        notifications=core.json('ui_state')['native']['notifications']
        legal=core.json('legal_commands')
        dismiss=next(a for a in legal['commands'] if a['type']=='notification_dismiss')
        reply=core.json('submit',dismiss['request'].encode()); assert reply['status']=='ok'
        events=drain(core);assert any(e['name']=='ui.RemoveNotification' for e in events)
        assert dismiss['x'] not in [n['id'] for n in core.json('ui_notifications')['items']]
        legal=core.json('legal_commands');wire=dismiss['request'].split();wire[1]=str(legal['next_sequence'])
        refused=core.json('submit',' '.join(wire).encode());assert refused['status']=='rejected' and not drain(core)
        report['notification']=dict(before=notifications,request=dismiss,reply=reply,events=events,repeat=refused)
        drain(core);core.checked(core.dll.civ5core_ui_select_unit(core.handle,0,1002))
        report['selection_events']=drain(core)
        core.execute('Players[0]:GetUnitByID(1002):Kill(true,-1)')
        delayed=core.json('ui_read');assert delayed['unit'] is not None and delayed['head_unit'] is None
        assert core.execute('return UI.GetHeadSelectedUnit(),UI.GetSelectedUnitID()',2)==[None,1002]
        assert not core.dll.civ5core_ui_select_unit(core.handle,0,1002)
        report['delayed_death_fixture']=dict(readback=delayed,selection_error=core.dll.civ5core_last_error().decode())
        core.checked(core.dll.civ5core_ui_select_unit(core.handle,-1,-1))
        assert core.execute('return UI.GetHeadSelectedUnit(),UI.GetSelectedUnitID()',2)==[None,-1]
        report['empty_selection']=core.json('ui_read');report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_unchanged']=cl3.info(save)==report['input'];cl3.write(out/'run.json',report)
    print(report['status'],flush=True)


if __name__=='__main__':main()
