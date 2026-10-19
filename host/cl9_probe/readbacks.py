"""Compare actual getter values idle/pending and exact native v2 payload before/after reads."""
import argparse
import ctypes as c
import json
import os
import sqlite3
import sys
from common import ROOT,WORK,BUNDLE,cl3,configure,gate
from choices import Client,refusal_inventory
from host.cl4_probe.run import Input
sys.path.insert(0,str(ROOT/'host'))
from host.check_r2_save import inspect_save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    parser.add_argument('--case',default='league_vote');parser.add_argument('--cl10',action='store_true')
    args=parser.parse_args();configure();cl3.WORK=WORK/'snapshot-04'
    os.environ['CIV5_CL9_LAB_CASE']=args.case
    out=WORK/args.name;out.mkdir();save=WORK/'inputs/astra-cl0-20261010.Civ5Save'
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),marked=True,case=args.case,
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')])
    db=sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro',uri=True)
    def ident(table,where='1'):return db.execute('SELECT ID FROM '+table+' WHERE '+where+' ORDER BY ID LIMIT 1').fetchone()[0]
    ids=dict(tech=ident('Technologies'),unit=ident('Units'),building=ident('Buildings'),policy=ident('Policies'),
        branch=ident('PolicyBranchTypes'),ideology=ident('PolicyBranchTypes','PurchaseByLevel=1'),
        project=ident('Projects'),belief=ident('Beliefs','Pantheon=1'),event_choice=ident('EventChoices'),city_choice=ident('CityEventChoices'),
        specialist=ident('Specialists'),unitclass=ident('UnitClasses',"Type='UNITCLASS_SCIENTIST'"),
        buildingclass=ident('BuildingClasses',"Type='BUILDINGCLASS_AMPHITHEATER'"))
    db.close();core=Client(BUNDLE,out);core.network_fixture=True
    code=(ROOT/'host/cl9_probe/choice_reads.lua').read_text()
    def checkpoint(name):
        gate('CL9 readback save '+name);path=out/(name+'.c5rt')
        core.checked(core.dll.civ5core_save(core.handle,cl3.encoded(path)))
        data=inspect_save(path.read_bytes());return dict(file=cl3.info(path),raw_sha256=sha(data['raw']),raw_bytes=len(data['raw']))
    try:
        report['load']=core.open(out/'core',save,mods)
        assert core.execute('return Network.CL9Unlisted(),CL9UnlistedCalls',2)==[17,1]
        core.execute('CL9_IDS={'+','.join(k+'='+str(v) for k,v in ids.items())+'}')
        kernel=c.WinDLL('kernel32',use_last_error=True)
        kernel.GetModuleHandleA.argtypes=[c.c_char_p];kernel.GetModuleHandleA.restype=c.c_void_p
        kernel.GetProcAddress.argtypes=[c.c_void_p,c.c_char_p];kernel.GetProcAddress.restype=c.c_void_p
        address=kernel.GetProcAddress(kernel.GetModuleHandleA(b'CvGameCore_Expansion2.dll'),b'Civ5CL9ReadOnlyYieldCache')
        assert address,'Read-cache scope export absent'
        scope=c.CFUNCTYPE(c.c_int,c.c_int)(address)
        assert scope(0)==0,'Read-cache scope leaked before reads'
        report['protected_getter_error']=core.execute("local ok,err=pcall(function() return Players[0]:GetCapitalCity():GetBuildingYieldRateTimes100(-1,0) end);assert(not ok and err:find('Invalid building ID',1,true));return err",1)[0]
        assert scope(0)==0,'Read-cache scope leaked after protected Lua error'
        report['idle_before']=checkpoint('idle-before')
        report['idle_reads']=core.execute(code,1)[0]
        assert scope(0)==0,'Read-cache scope leaked after successful getters'
        report['idle_after']=checkpoint('idle-after')
        assert report['idle_before']['raw_sha256']==report['idle_after']['raw_sha256'],'idle reads changed native v2 payload'
        report['pending']=core.json('begin_mandatory_choice')
        report['pending_before']=checkpoint('pending-before')
        report['pending_reads']=core.execute(code,1)[0]
        assert report['idle_reads']==report['pending_reads'],'pending getter values differ'
        report['operations']=core.json('choice_lua_operations')
        report['refusals']=refusal_inventory(core,report['operations'],args.cl10)
        assert scope(0)==0,'Read-cache scope leaked after pending refusals'
        report['pending_after']=checkpoint('pending-after')
        assert report['pending_before']['raw_sha256']==report['pending_after']['raw_sha256'],'pending reads changed native v2 payload'
        before=core.json('turn_timer')
        report['popup_lifecycle']=core.execute('''local before=UI.IsPopupUp();UI.incTurnTimerSemaphore()
            local up=UI.IsPopupUp();UI.decTurnTimerSemaphore();return {before=before,up=up,after=UI.IsPopupUp()}''',1)[0]
        assert report['popup_lifecycle']==dict(before=False,up=True,after=False)
        assert core.json('turn_timer')==before
        report['ui_refusals']=core.execute('''local allowed={GetHeadSelectedCity=true,DoSelectCityAtPlot=true,
          IsCityScreenUp=true,SetCityScreenUp=true,IsPopupUp=true,incTurnTimerSemaphore=true,decTurnTimerSemaphore=true,
          ActivateNotification=true,RemoveNotification=true,
          -- CL18: the CL15-CL17 choice-window UI admissions (cl9UiNames, CL16 leave/proposal reads).
          AltKeyDown=true,ShiftKeyDown=true,CtrlKeyDown=true,GetUnitPortraitIcon=true,GetHeadSelectedUnit=true,
          ClearSelectedCities=true,GetLastSelectedUnit=true,HasMadeProposal=true,GetLeaderHeadRootUp=true,SetLeaderHeadRootUp=true,
          -- CL19/CL20: GetSelectedUnitID (UnitPanel ribbon), GetInterfaceMode and the selection-list queries (cl9UiNames).
          GetSelectedUnitID=true,GetInterfaceMode=true,CanSelectionListWork=true,CanSelectionListFound=true}
          local names={};for name,f in pairs(UI) do if type(f)=='function' and not allowed[name] then
            local ok,err=pcall(f);assert(not ok and err:find('CL9 UI operation refused',1,true),name..': '..tostring(err))
            names[#names+1]=name end end;table.sort(names);return names''',1)[0]
        report['unwrapped_notification_refusals']=core.execute('''local names={};
          for _,name in ipairs({'ActivateNotification','RemoveNotification'}) do
            local ok,err=pcall(UI[name],-1);assert(not ok and err:find('original handler transaction',1,true),tostring(err));
            names[#names+1]=name end;return names''',1)[0]
        report['unwrapped_network_refusals']=core.execute('''local names={};
          for name,f in pairs(Network) do if type(f)=='function' then
            -- CL20 (CONTRACT row 30): SendUpdateCityCitizens is admitted outside a transaction; without its city ID it refuses before executing.
            local ok,err=pcall(f);local expected=name=='CL9Unlisted' and
              'CL9 Network operation refused' or name=='SendUpdateCityCitizens' and 'requires one city ID' or 'original handler transaction'
            assert(not ok and err:find(expected,1,true),name..': '..tostring(err));
            names[#names+1]=name end end;table.sort(names);return names''',1)[0]
        assert core.execute('return CL9UnlistedCalls',1)==[1]
        report['existing_network_provider_guard']='PASS: caller sentinel works idle and is refused before execution while pending'
        report['abi_refusals']=[]
        for name in ('pregame','unit_combat_infos','art_data','mod_registry','hud_ui'):
            cl3.signature(core.dll,'civ5core_'+name,c.c_char_p,[c.c_uint64])
        for name, result, arguments in (
            ('lua_push_unit_combat_infos',c.c_int,[c.c_uint64,c.c_void_p]),
            ('lua_connect_gameevents',c.c_int,[c.c_uint64,c.c_void_p]),
            ('lua_disconnect_gameevents',c.c_int,[c.c_uint64]),
            ('lua_set_ai_progress',c.c_int,[c.c_uint64,c.c_void_p,c.c_int]),
            ('localize',c.c_char_p,[c.c_uint64,c.c_char_p,c.c_void_p,c.c_uint32,c.c_int]),
            ('performance',c.c_char_p,[c.c_uint64,c.c_int]),
            ('set_tutorial_settings',c.c_int,[c.c_uint64,c.c_char_p])):
            cl3.signature(core.dll,'civ5core_'+name,result,arguments)
        refused=[('lua_attach',(core.state,)),('lua_init_framework',(core.state,)),
            ('lua_push_head_unit',(core.state,)),('lua_push_selection_plot',(core.state,)),
            ('ui_select_unit',(0,1002)),('ui_select_city',(0,1174)),('ui_select_plot',(65,33)),
            ('lua_push_notification',(core.state,321)),('notification_can_dismiss',(321,)),
            ('lua_push_unit_combat_infos',(core.state,)),('lua_connect_gameevents',(core.state,)),
            ('lua_set_ai_progress',(core.state,0)),('load_save',(cl3.encoded(save),)),
            ('localize',(b'TXT_KEY_CIV_ROME_SHORT_DESC',None,0,1)),('close',()),
            ('performance',(0,)),('set_tutorial_settings',(cl3.encoded(WORK/'tutorial-02/UserSettings.ini'),)),
            ('begin_mandatory_choice',()),('lua_dispatch_pending',(core.state,0)),
            ('lua_pending_response',(core.state,0))]
        refused += [(name,()) for name in ('ui_read','ui_notifications','ui_request_minimap',
            'ui_rebroadcast_notifications','ui_update_notifications','pregame','unit_combat_infos',
            'art_data','mod_registry','hud_ui','lua_disconnect_gameevents')]
        refused += [('lua_install_'+name,(core.state,)) for name in
            ('ui','hud_ui','pending','locale','pregame','city_select','choices')]
        # CL18: the returned-choice admissions since CL13 succeed here (CL15: the R129 refresh ABI; CL17: the head unit).
        admitted={'ui_read','hud_ui','ui_notifications','notification_can_dismiss','lua_push_notification',
            'ui_rebroadcast_notifications','ui_update_notifications','lua_push_head_unit'}
        report['abi_window_admissions']=[]
        before=core.json('observe');legal=core.json('legal_commands')
        for name,arguments in [r for r in refused if r[0] in admitted]:
            top=core.lua.lua_gettop(core.state);value=getattr(core.dll,'civ5core_'+name)(core.handle,*arguments)
            core.lua.lua_settop(core.state,top)
            error=core.dll.civ5core_last_error().decode() if value in (None,0,-1) else ''
            # Admitted by the window guard; a lookup that is not a current notification still fails on its argument.
            assert not any(word in error for word in ('refused','reenter','requires')),(name,value,error)
            report['abi_window_admissions'].append(dict(name=name,admitted=True,argument_error=error or None))
        refused=[r for r in refused if r[0] not in admitted]
        for name,arguments in refused:
            value=getattr(core.dll,'civ5core_'+name)(core.handle,*arguments)
            assert value is None or value==(-1 if name in ('notification_can_dismiss','lua_dispatch_pending') else 0),(name,value)
            error=core.dll.civ5core_last_error().decode();assert error,name
            report['abi_refusals'].append(dict(name=name,error=error))
        # CL18: civ5core_ui_set_input is admitted in the returned choice since CL15 (adapter input, not save state).
        state=Input();state.size=c.sizeof(Input);state.mode=1
        assert core.dll.civ5core_ui_set_input(core.handle,c.byref(state)),core.dll.civ5core_last_error()
        report['abi_window_admissions'].append(dict(name='ui_set_input',admitted=True))
        assert core.json('observe')==before and core.json('legal_commands')==legal
        # A client C callback can attempt reentry even if its Lua caller catches
        # the failure. It must invalidate the entire staged original handler.
        nested=[]
        @c.CFUNCTYPE(c.c_int,c.c_void_p)
        def reenter(state):
            value=core.dll.civ5core_lua_choice_response(core.handle,state,0)
            nested.append(dict(refused=value is None,error=core.dll.civ5core_last_error().decode()))
            return 0
        cl3.signature(core.lua,'lua_pushcclosure',None,[c.c_void_p,c.c_void_p,c.c_int])
        cl3.signature(core.lua,'lua_setfield',None,[c.c_void_p,c.c_int,c.c_char_p])
        core.lua.lua_pushcclosure(core.state,c.cast(reenter,c.c_void_p),0)
        core.lua.lua_setfield(core.state,-10002,b'CL9NestedABI')
        reply,error=core.answer('CL9NestedABI(); Network.SendLeagueVoteAbstain(Game.GetActiveLeague():GetID(),0,1)')
        assert reply is None and 'choice response was refused' in error,(reply,error)
        assert nested and nested[0]['refused'] and 'nested choice response' in nested[0]['error'],nested
        assert core.json('observe')==before and core.json('legal_commands')==legal
        report['nested_response_refusal']=nested[0]
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_after']=cl3.info(save)
        assert report['input_after']==report['input']
        cl3.write(out/'run.json',report)


if __name__=='__main__':main()
