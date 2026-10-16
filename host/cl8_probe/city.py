"""Original CityView selection call, production prompt and shared-host replay."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl8_probe.pending import Client
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import turn


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl8')
    args=parser.parse_args();out=args.out.resolve()
    assert (ROOT/'host/work/cl8').resolve() in out.parents and not out.exists()
    out.mkdir(); os.environ.update(cl3.ENVIRONMENT,CIV5_CL8_ROOT='D:/civ5-cl8-20261012',
        CIV5_CL6_SELECTION_LAB='1',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save=cl3.WORK/cl3.SAVE; mods=out/'mods.json'; cl3.write(mods,cl3.registry(save)); bundle=args.bundle.resolve()
    report=dict(status='RUNNING',input=cl3.info(save),core=dict(commands=[],pending_dialogs=[]),
                binaries=[cl3.info(bundle/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=Client(bundle,out)
    for name in ('hud_ui','city_select'):
        cl3.signature(core.dll,'civ5core_lua_install_'+name,c.c_int,[c.c_uint64,c.c_void_p])
    cl3.signature(core.dll,'civ5core_ui_select_city_at_plot',c.c_char_p,[c.c_uint64,c.c_int,c.c_int])
    cl3.signature(core.dll,'civ5core_hud_ui',c.c_char_p,[c.c_uint64])
    cl3.signature(core.dll,'civ5core_ui_set_city_screen',c.c_int,[c.c_uint64,c.c_int])
    def install():
        core.checked(core.dll.civ5core_lua_install_pending(core.handle,core.state))
        for name in ('hud_ui','city_select'):
            core.checked(getattr(core.dll,'civ5core_lua_install_'+name)(core.handle,core.state))
    def record():
        row=json.loads((out/'core/core_requests.jsonl').read_text().splitlines()[-1])
        report['core']['commands'].append(dict(kind=row['request'].split()[6],request=row['request'],reply=row['reply']))
        report['core']['final_suffix']='step_'+str(row['reply']['id'])
        return row['reply']
    try:
        report['load']=core.open(out/'core',save,mods); install()
        legal=core.json('legal_commands'); target=next(a for a in legal['commands'] if a['type']=='city_select')
        city=target['unit']; x,y=target['x'],target['y']
        core.execute('CL8City=Players[0]:GetCityByID('+str(city)+'); CL8Plot=CL8City:Plot()')
        source=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS/(3a) VP - EUI Compatibility Files/LUA/CityView.lua"
        line=next(s.strip() for s in source.read_bytes().decode('latin-1').splitlines() if 'return UI.DoSelectCityAtPlot( city:Plot() )' in s)
        core.execute('function CL8OriginalCityView(city) '+line+'\nend')
        report['source']=dict(file=cl3.info(source),call=line,scope='Original CityView native call site; renderer/control lifecycle is outside this engine probe.')
        before=core.json('ui_state'); timer=core.json('turn_timer')['semaphore']
        core.execute('CL8OriginalCityView(CL8City)'); first=record()
        assert first['status']=='ok' and not first['native_result']['production_requested'],first
        assert core.execute('return UI.GetHeadSelectedCity():GetID(),UI.GetSelectedUnitID(),UI.IsCityScreenUp(),UI.GetSelectionPlot():GetX(),UI.GetSelectionPlot():GetY()',5)==[city,-1,True,x,y]
        assert core.json('turn_timer')['semaphore']==timer+1
        report['selected']=core.json('ui_read'); report['hud']=core.json('hud_ui')
        assert core.json('ui_state')['native']['cities']==before['native']['cities']
        core.execute('CL8OriginalCityView(CL8City)'); assert record()['status']=='ok'
        assert core.json('turn_timer')['semaphore']==timer+1
        report['argument_refusals']=[]
        for value in ('nil','{}','Players[0]','1002'):
            ok,error=core.execute('return pcall(UI.DoSelectCityAtPlot,'+value+')',2)
            assert not ok
            report['argument_refusals'].append(dict(value=value,error=error))
        foreign=core.execute('''for p=1,63 do if Players[p]:IsAlive() then for city in Players[p]:Cities() do
          return {player=p,x=city:GetX(),y=city:GetY(),id=city:GetID()} end end end''',1)[0]
        refused=core.json('ui_select_city_at_plot',int(foreign['x']),int(foreign['y'])); record()
        assert refused['status']=='rejected',refused
        report['foreign_refusal']=refused
        assert core.execute('return UI.GetHeadSelectedCity():GetID()',1)==[city]
        assert core.json('turn_timer')['semaphore']==timer+1
        core.close()
        report['host']=cl3.replay(bundle/'civ5host64.exe',out,save,mods,report['core'])
        report['production_load']=core.open(out/'production/core',save,mods); install()
        core.execute('CL8City=Players[0]:GetCityByID('+str(city)+'); function CL8OriginalCityView(city) '+line+'\nend')
        production_report=dict(core=dict(commands=[],pending_dialogs=[]))
        reply=turn(core,out/'production',production_report,mandatory=lambda *_:False)
        assert reply['status']=='pending_decision' and reply['turn']==129 and reply['blocking_type']==2,reply
        assert city in core.json('observe')['mandatory']['production']
        timer=core.json('turn_timer')['semaphore']
        core.execute('CL8OriginalCityView(Players[0]:GetCityByID('+str(city)+'))')
        produced=json.loads((out/'production/core/core_requests.jsonl').read_text().splitlines()[-1])['reply']
        assert produced['status']=='ok' and produced['native_result']['production_requested'],produced
        assert core.execute('return UI.IsCityScreenUp()',1)==[True]
        assert core.json('turn_timer')['semaphore']==timer+1
        report['empty_queue_result']=produced; report['production_state']=core.json('ui_state')
        assert city in core.json('observe')['mandatory']['production']
        legal=core.json('legal_commands'); production=next(a for a in legal['commands'] if a['type']=='production' and a['symbol']=='BUILDING_LIBRARY')
        assert core.json('submit',production['request'].encode())['status']=='ok'
        assert core.json('end_turn_interactive',90000)['status']=='ok'
        assert core.execute('return UI.GetHeadSelectedCity():GetID(),UI.GetSelectedUnitID(),UI.IsCityScreenUp()',3)==[city,-1,True]
        report['production_turn']=production_report
        core.close()
        report['blocked_load']=core.open(out/'blocked',save,mods); install()
        kernel=c.WinDLL('kernel32',use_last_error=True)
        module=cl3.signature(kernel,'GetModuleHandleW',c.c_void_p,[c.c_wchar_p])('CvGameCore_Expansion2.dll')
        address=cl3.signature(kernel,'GetProcAddress',c.c_void_p,[c.c_void_p,c.c_char_p])(module,b'Civ5CL6SelectionLab')
        assert address; lab=c.CFUNCTYPE(c.c_int,c.c_int)(address)
        assert lab(1)==1
        before=core.json('ui_read'); timer=core.json('turn_timer')
        reply=core.json('ui_select_city_at_plot',x,y)
        assert reply['status']=='rejected' and 'blocked' in reply['error'],reply
        after_timer=core.json('turn_timer')
        stable_timer=lambda values:{k:v for k,v in values.items() if k not in ('current_turn_seconds','since_turn_start_seconds')}
        assert core.json('ui_read')==before and stable_timer(after_timer)==stable_timer(timer)
        report['blocked_timer']=dict(before=timer,after=after_timer,scope='Live elapsed clocks advance during snapshot work; all timer control fields and selection remain unchanged.')
        report['blocked_refusal']=reply
        assert lab(0)==1
        core.checked(core.dll.civ5core_ui_select_unit(core.handle,0,1002))
        assert core.json('ui_select_city_at_plot',x,y)['status']=='ok'
        assert core.execute('return UI.GetSelectedUnitID(),UI.GetHeadSelectedCity():GetID()',2)==[-1,city]
        core.checked(core.dll.civ5core_ui_set_city_screen(core.handle,0))
        report['selected_unit_cleared']='PASS'
        core.checked(core.dll.civ5core_ui_select_city(core.handle,0,city))
        assert stable_timer(core.json('turn_timer'))==stable_timer(timer) and core.execute('return UI.IsCityScreenUp()',1)==[False]
        report['legacy_selection_unchanged']='PASS'
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error)); raise
    finally:
        core.close(); report['input_unchanged']=cl3.info(save)==report['input']; cl3.write(out/'run.json',report)
    print(report['status'],flush=True)


if __name__=='__main__': main()
