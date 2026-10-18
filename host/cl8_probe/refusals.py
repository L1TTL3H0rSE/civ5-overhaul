"""Exhaustive installed UI/PreGame pending refusals, alongside native namespace inventory."""
import argparse
import ctypes as c
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe import run as cl3
from host.cl8_probe.pending import Client,native_refusals,abi_refusals
from host.cl4_probe.run import Input


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl8')
    parser.add_argument('--cl10',action='store_true',help='explicit CL10 audited PreGame/cache-read profile')
    parser.add_argument('--cl11',action='store_true',help='explicit audited pending opinion callback read; requires --cl10')
    parser.add_argument('--cl12',action='store_true',help='explicit scratch-clear and espionage callback qualification; requires --cl11')
    args=parser.parse_args();out=args.out.resolve()
    assert (ROOT/'host/work/cl8').resolve() in out.parents and not out.exists()
    out.mkdir();os.environ.update(cl3.ENVIRONMENT,CIV5_CL8_ROOT='D:/civ5-cl8-20261012',
        CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save=cl3.WORK/cl3.SAVE;mods=out/'mods.json';cl3.write(mods,cl3.registry(save));bundle=args.bundle.resolve()
    report=dict(status='RUNNING',input=cl3.info(save),binaries=[cl3.info(bundle/n) for n in
        ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=Client(bundle,out)
    installers=('pregame','hud_ui','pending','city_select','locale')
    for name in installers:
        cl3.signature(core.dll,'civ5core_lua_install_'+name,c.c_int,[c.c_uint64,c.c_void_p])
    for name in ('pregame','unit_combat_infos','art_data','mod_registry','hud_ui','player_state'):
        cl3.signature(core.dll,'civ5core_'+name,c.c_char_p,[c.c_uint64])
    cl3.signature(core.dll,'civ5core_lua_push_unit_combat_infos',c.c_int,[c.c_uint64,c.c_void_p])
    cl3.signature(core.dll,'civ5core_ui_set_city_screen',c.c_int,[c.c_uint64,c.c_int])
    cl3.signature(core.dll,'civ5core_ui_select_city_at_plot',c.c_char_p,[c.c_uint64,c.c_int,c.c_int])
    cl3.signature(core.dll,'civ5core_lua_connect_gameevents',c.c_int,[c.c_uint64,c.c_void_p])
    cl3.signature(core.dll,'civ5core_lua_disconnect_gameevents',c.c_int,[c.c_uint64])
    cl3.signature(core.dll,'civ5core_lua_set_ai_progress',c.c_int,[c.c_uint64,c.c_void_p,c.c_int])
    cl3.signature(core.dll,'civ5core_localize',c.c_char_p,[c.c_uint64,c.c_char_p,c.c_void_p,c.c_uint32,c.c_int])
    try:
        report['load']=core.open(out/'core',save,mods)
        for name in installers:core.checked(getattr(core.dll,'civ5core_lua_install_'+name)(core.handle,core.state))
        core.execute('CL8Unit=Players[0]:GetUnitByID(1002); CL8Plot=Map.GetPlot(65,33)')
        reply=core.json('end_turn_interactive',90000)
        assert reply['status']=='pending_decision' and reply['legal']['diplomacy']['from']==9
        before=core.json('observe');legal=core.json('legal_commands')
        report['native']=native_refusals(core,core.json('pending_lua_operations'),args.cl10,args.cl11,args.cl12)
        report['abi']=abi_refusals(core,out)
        core.execute('CL10AuditedProfile='+str(args.cl10).lower())
        # CL12/CL13: UI.HasMadeProposal(recipient) is a listed callback read for the pending recipient.
        core.execute('CL12AuditedProfile='+str(args.cl12).lower())
        report['providers']=core.execute('''local allowed={GetScratchDeal=true,GetLeaderHeadRootUp=true,
          SetLeaderHeadRootUp=true,GetOfferTradeRepeatCount=true,RequestLeaveLeader=true,
          DoProposeDeal=true,DoEqualizeDealWithHuman=true,IsVictory=true}
          if CL10AuditedProfile then for _,name in ipairs({'GetCivilization','GetCivilizationColor',
            'GetCivilizationShortDescription','GetGameSpeed','GetLeaderName','IsInternetGame','IsMultiplayerGame'}) do allowed[name]=true end end
          if CL12AuditedProfile then allowed.HasMadeProposal=true end
          local args={SelectUnit={CL8Unit,true,0,0},DoSelectCityAtPlot={CL8Plot},SetCityScreenUp={true},
            SetOfferTradeRepeatCount={0},GetGameOption={0},GetMapOption={'missing'}}
          local rows={}
          for _,namespace in ipairs({'UI','PreGame'}) do
            for name,fn in pairs(_G[namespace]) do if type(fn)=='function' and not allowed[name] then
              local ok,err=pcall(fn,unpack(args[name] or {0}))
              assert(not ok and type(err)=='string',namespace..'.'..name)
              rows[#rows+1]={name=namespace..'.'..name,error=err}
            end end
          end
          return rows''',1)[0]
        assert len(report['providers'])>40
        report['additional_abi']=[]
        for name,args in [(n,()) for n in ('pregame','unit_combat_infos','art_data','mod_registry','hud_ui')]+[
            ('lua_push_unit_combat_infos',(core.state,)),('ui_set_city_screen',(1,)),('ui_select_city_at_plot',(65,33)),
            ('lua_connect_gameevents',(core.state,)),('lua_disconnect_gameevents',()),
            ('lua_set_ai_progress',(core.state,0)),('load_save',(cl3.encoded(save),)),
            ('localize',(b'TXT_KEY_CIV_ROME_SHORT_DESC',None,0,1)),('close',()),
        ]+ [('lua_install_'+name,(core.state,)) for name in installers]:
            value=getattr(core.dll,'civ5core_'+name)(core.handle,*args)
            assert value is None or value==0,(name,value)
            report['additional_abi'].append(dict(name=name,error=core.dll.civ5core_last_error().decode()))
        state=Input();state.size=c.sizeof(Input)
        assert not core.dll.civ5core_ui_set_input(core.handle,c.byref(state))
        report['input_refusal']=core.dll.civ5core_last_error().decode()
        assert core.json('player_state')
        report['legacy_player_state_pending']='PASS: CL7 already allowed this read; its meaning is preserved.'
        assert core.json('observe')==before and core.json('legal_commands')==legal
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_unchanged']=cl3.info(save)==report['input'];cl3.write(out/'run.json',report)
    print('PASS',report['native']['count'],'native;',len(report['providers']),'installed UI/PreGame refusals',flush=True)


if __name__=='__main__':main()
