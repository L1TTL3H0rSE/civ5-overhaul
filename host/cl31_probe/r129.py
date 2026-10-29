"""CL15 R129 through the installed original Lua: the Rome production notification (NotificationPanel
GenericLeftClick -> UI.ActivateNotification), CityView's CHOOSEPRODUCTION popup handler
(UI.DoSelectCityAtPlot), CityView's refresh (the installed file, every native read traced), the Library
item (handleBuildOrder -> doCityPushOrder -> Game.CityPushOrder) inside civ5core_lua_pending_response,
the resume, then at idle T129 the installed UnitPanel/ActionInfoPanel bodies for Fortify x3 and End Turn.
Raw pairs around every admitted window operation; refusals are recorded, never hidden."""
import ctypes as c
import json
import os
import re
import sqlite3
from pathlib import Path
from common import ROOT,WORK,cl3,disk_wait
from cache import difference

MODS=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS"
GAME=Path("Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V")
EUI=MODS/'(3a) VP - EUI Compatibility Files/LUA'
NOTIFICATION=EUI/'NotificationPanel.lua'
CITYVIEW=EUI/'CityView.lua'
UNITPANEL=EUI/'UnitPanel.lua'
ACTIONINFO=MODS/'(1) Community Patch/Core Files/Overrides/ActionInfoPanel.lua'
LEADERROOT=EUI/'LeaderHeadRoot.lua'
TOPPANEL=EUI.parent/'ImprovedTopPanel/TopPanel.lua'
RANDOMVC=MODS/'(2) Vox Populi/Core Files/New UI/RandomVCPopup.lua'
UNITMEMBER=GAME/'Assets/UI/InGame/UnitMemberOverlay.lua'
TECHTREE=EUI.parent/'ImprovedTechTree/TechTree.lua'
LUA_CFUNCTION=c.CFUNCTYPE(c.c_int,c.c_void_p)


def body(path,start,end):
    text=path.read_bytes().decode('latin-1');i=text.index(start);return text[i:text.index(end,i)]


def includes():
    """include() resolution from the recorded VFS contract: explicit include requests (first matched
    candidate), then every imported .lua by file stem (collision rows use their recorded import winner)."""
    contract=cl3.read(ROOT/'client/spec/vfs-winners.json');result={}
    def absolute(path):return str((MODS if path.startswith('mods/') else GAME)/path.split('/',1)[1])
    stems={}
    for row in contract['import_rows']:
        if row.get('exists') and row['path'].lower().endswith('.lua'):stems[Path(row['path']).stem]=absolute(row['path'])
    for row in contract['collisions']:
        winner=row.get('import_winner') or {}
        if winner.get('path','').lower().endswith('.lua'):stems[Path(winner['path']).stem]=absolute(winner['path'])
    for row in contract['include_requests']:
        candidates=row.get('matched_candidates') or []
        if candidates:
            name=row.get('request') or Path(candidates[0]['path']).stem
            path=candidates[0]['path'];base=MODS if path.startswith('mods/') else GAME
            result.setdefault(name.removesuffix('.lua'),str(base/path.split('/',1)[1]))
    for stem,path in stems.items():result.setdefault(stem,path)
    return result


class Bridge:
    """Read-only SQLite GameInfo provider and inert key-state UI C functions for the probe root."""
    def __init__(self,core):
        self.core=core;lua=core.lua
        for name,result,args in [('lua_pushstring',None,[c.c_void_p,c.c_char_p]),('lua_pushcclosure',None,[c.c_void_p,c.c_void_p,c.c_int]),
            ('lua_setfield',None,[c.c_void_p,c.c_int,c.c_char_p]),('lua_pushnil',None,[c.c_void_p]),
            ('lua_pushinteger',None,[c.c_void_p,c.c_ssize_t]),('lua_pushboolean',None,[c.c_void_p,c.c_int]),
            ('lua_type',c.c_int,[c.c_void_p,c.c_int])]:
            cl3.signature(lua,name,result,args)
        self.db=sqlite3.connect((WORK/'inputs/modded.db').as_uri()+'?mode=ro',uri=True)
        self.columns={};self.types={}
        for (table,) in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            info=self.db.execute(f'PRAGMA table_info("{table}")').fetchall()
            self.columns[table]=[(r[1],(r[2] or '').lower()) for r in info]
            names={r[1] for r in info}
            if {'ID','Type'}<=names:
                for ident,kind in self.db.execute(f'SELECT ID,Type FROM "{table}"'):self.types.setdefault(kind,ident)
        self.keep=[LUA_CFUNCTION(self.rows),LUA_CFUNCTION(self.type_id),LUA_CFUNCTION(self.query)]
        for name,fn in zip((b'CL15GameInfoRows',b'CL15TypeID',b'CL15Query'),self.keep):
            lua.lua_pushcclosure(core.state,c.cast(fn,c.c_void_p),0);lua.lua_setfield(core.state,-10002,name)

    def text(self,L,index):
        """Uses the probe's existing lua_tolstring signature (pointer + size); never redeclare it."""
        size=c.c_size_t();pointer=self.core.lua.lua_tolstring(L,index,c.byref(size))
        return c.string_at(pointer,size.value) if pointer else None

    @staticmethod
    def literal(value):
        if isinstance(value,str):
            return '"'+value.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n').replace('\r','\\r').replace('\0','\\0')+'"'
        return repr(value)

    def rows(self,L):
        lua=self.core.lua
        try:
            table=self.text(L,1).decode();condition=self.text(L,2) if lua.lua_type(L,2)==4 else None
            columns=self.columns.get(table)
            if columns is None:source='return {}'
            else:
                sql=f'SELECT * FROM "{table}"'+(' WHERE '+condition.decode() if condition else '')
                out=[]
                for row in self.db.execute(sql):
                    fields=[]
                    for (name,kind),value in zip(columns,row):
                        if value is None:continue
                        if kind=='boolean':value='true' if value else 'false'
                        else:value=self.literal(value)
                        fields.append(f'[{self.literal(name)}]={value}')
                    out.append('{'+','.join(fields)+'}')
                source='return {'+','.join(out)+'}'
        except Exception as error:source='error('+self.literal('CL15 GameInfo: '+str(error))+')'
        lua.lua_pushstring(L,source.encode('utf-8'));return 1

    def query(self,L):
        lua=self.core.lua
        try:
            cursor=self.db.execute(self.text(L,1).decode());names=[d[0] for d in cursor.description]
            source='return {'+','.join('{'+','.join(f'[{self.literal(n)}]={self.literal(v)}' for n,v in zip(names,row) if v is not None)+'}' for row in cursor)+'}'
        except Exception as error:source='error('+self.literal('CL15 DB.Query: '+str(error))+')'
        lua.lua_pushstring(L,source.encode('utf-8'));return 1

    def type_id(self,L):
        lua=self.core.lua;key=self.text(L,1)
        value=self.types.get(key.decode()) if key else None
        if value is None:lua.lua_pushnil(L)
        else:lua.lua_pushinteger(L,value)
        return 1


def snapshot_pair(core,out,label,call,rows):
    def snap(name):
        disk_wait('CL16 snapshot '+name,out/'disk-gates.jsonl')
        core.checked(core.dll.civ5core_cl10_probe_snapshot(core.handle,name.encode()))
        return out/'core'/('state_cl10_'+name+'.bin')
    mark=core.execute('return #CL15Trace',1)[0]
    before=snap(label+'_before')
    try:value=call();ok=True
    except Exception as error:value=str(error)[:600];ok=False
    after=snap(label+'_after');row=dict(step=label,ok=ok,value=value,**difference(before,after,out/(label+'-diff.json')))
    before.unlink();after.unlink()
    row['natives']=core.execute(f'local r={{}};for i={int(mark)}+1,#CL15Trace do r[#r+1]=CL15Trace[i] end;return r',1)[0] or []
    row['refused']=[t for t in row['natives'] if not t['ok']]
    rows.append(row);print('CL16',label,ok,row['changed_bytes'],len(row['natives']),'natives',len(row['refused']),'refused',str(value)[:300],flush=True)
    return row


def load_active_player(core,report,out):
    """CL16: Events.GameplaySetActivePlayer at load, delivered once to every loaded context (idle)."""
    result=dict(rows=[])
    try:
        cl3.signature(core.dll,'civ5core_load_active_player',c.c_char_p,[c.c_uint64])
        raw=core.dll.civ5core_load_active_player(core.handle);assert raw,core.dll.civ5core_last_error().decode()
        result['abi']=json.loads(raw);args=result['abi']['args']
    except AttributeError:
        result['abi']='NOT EXPORTED (pre-CL16 core): fallback payload (Game.GetActivePlayer(), -1)'
        args=[core.execute('return Game.GetActivePlayer()',1)[0],-1]
    result['args']=args
    result['listeners']=core.execute('return Events.GameplaySetActivePlayer.Count()',1)[0]
    result['hidden_before']=core.execute('return CL16Env_RandomVCPopup.ContextPtr:IsHidden()',1)[0]
    row=snapshot_pair(core,out,'gameplay_set_active_player',lambda:core.execute(
        f'local ok,err=pcall(Events.GameplaySetActivePlayer,{int(args[0])},{int(args[1])});return {{ok=ok,err=tostring(err)}}',1)[0],result['rows'])
    result['hidden_after']=core.execute('return CL16Env_RandomVCPopup.ContextPtr:IsHidden()',1)[0]
    result['listener_errors']=core.execute('local r=CL16ListenerErrors;CL16ListenerErrors={};return r',1)[0]
    return result


def prepare(core,report,out):
    """At idle after load (the client creates its contexts at startup): harness, GameInfo, CityView."""
    setup=dict(harness=cl3.info(Path(__file__).with_name('harness.lua')),cityview_source=cl3.info(CITYVIEW))
    # CL18: the owner's AutoUnitCycle option from the private UserSettings.ini copy (OptionsManager, DoAutoUnitCycle).
    import re as _re
    found=_re.search(r'^AutoUnitCycle\s*=\s*(\d+)',(out/'UserSettings.ini').read_text(errors='replace'),_re.M)
    setup['auto_unit_cycle']=core.auto_unit_cycle=int(found.group(1)) if found else None
    assert core.auto_unit_cycle in (0,1),'AutoUnitCycle absent from the UserSettings copy'
    core.execute('CL18AutoUnitCycle='+('true' if core.auto_unit_cycle else 'false'))
    mods=cl3.read(out/'mods.json')['mods']
    core.execute('CL18ActivatedMods={'+','.join('{ID='+json.dumps(m['id'])+',Version='+str(int(m['version']))+'}' for m in mods)+'}')
    core.cl15_bridge=Bridge(core);core.execute(Path(__file__).with_name('harness.lua').read_text())
    # CL20 (a): the engine's busy predicate replaces the harness's constant false before the contexts capture it
    # (EUI NotificationPanel.lua:64 `local IsGameCoreBusy = IsGameCoreBusy`). --harness-busy keeps CL19's constant.
    if getattr(core,'cl20_core_busy',True):
        cl3.signature(core.dll,'civ5core_lua_install_core_busy',c.c_int,[c.c_uint64,c.c_void_p])
        core.checked(core.dll.civ5core_lua_install_core_busy(core.handle,core.state));setup['cl20_core_busy']='engine (civ5core_lua_install_core_busy)'
    else:setup['cl20_core_busy']='harness constant false (CL19)'
    includes_map=includes();setup['include_resolution_count']=len(includes_map)
    core.execute('CL15Includes={'+','.join(f'[{json.dumps(k)}]={json.dumps(v)}' for k,v in includes_map.items())+'}')
    # CL16: trace before the contexts load, so natives they capture as locals are traced too.
    core.execute('CL15TraceOn()')
    contexts=[('CityView',CITYVIEW),('LeaderHeadRoot',LEADERROOT),('NotificationPanel',NOTIFICATION),
        ('TopPanel',TOPPANEL),('RandomVCPopup',RANDOMVC),('ActionInfoPanel',ACTIONINFO),('UnitPanel',UNITPANEL)]
    chains=[]
    if getattr(core,'cl21_chains',False):
        # CL21 item 4: the contexts of the C5o chains outside the M3 path (C5o Q1), their VFS winners.
        IA=MODS/'InfoAddict (v 22)/Lua'
        chains=[('CityBannerManager',EUI/'CityBannerManager.lua'),('TechPanel',MODS/'(1) Community Patch/Core Files/Overrides/TechPanel.lua'),
            ('CultureOverview',MODS/'(2) Vox Populi/Core Files/Overrides/CultureOverview.lua'),('InfoAddictDataManager',IA/'InfoAddictDataManager.lua'),
            ('InfoAddictHistoricalData',IA/'InfoAddictHistoricalData.lua'),('InfoAddictCivRelations',IA/'InfoAddictCivRelations.lua'),
            ('InfoAddictFactBook',IA/'InfoAddictFactBook.lua')]
        # CL29 (decision 163): the blocking popups of the long game (CL28 window map), loaded as census chains: their
        # SerialEventGameMessagePopup delivery and listeners are counted per context (a refusal is recorded, never fatal).
        if os.environ.get('CIV5_CL29_POPUPS')=='1':
            X2=GAME/'Assets/DLC/Expansion2/UI/InGame/Popups';CP=MODS/'(1) Community Patch/Core Files';VPF=MODS/'(2) Vox Populi/Core Files/Overrides'
            chains+=[('ChooseArchaeology',X2/'ChooseArchaeologyPopup.lua'),('ChooseFaithGreatPerson',X2/'ChooseFaithGreatPerson.lua'),
                ('ChooseFreeItem',X2/'ChooseFreeItem.lua'),('ChooseIdeology',X2/'ChooseIdeologyPopup.lua'),('DiploVotePopup',X2/'DiploVotePopup.lua'),
                ('ChooseMayaBonus',VPF/'ChooseMayaBonus.lua'),('PuppetCityPopup',VPF/'PuppetCityPopup.lua'),('LeagueOverview',VPF/'LeagueOverview.lua'),
                ('ChoosePantheon',CP/'Overrides/ChoosePantheonPopup.lua'),('ChooseReligion',CP/'Overrides/ChooseReligionPopup.lua'),
                ('EventChoicePopup',CP/'New UI/EventChoicePopup.lua'),('EventChoicePopupCity',CP/'New UI/EventChoicePopupCity.lua'),
                ('EspionageChoicePopup',CP/'New UI/EspionageChoicePopup.lua'),('SocialPolicyPopup',EUI/'SocialPolicyPopup.lua')]
        # CL31 (rows 81/83/84): the non-blocking popups' contexts (splashes, city-state greeting, overviews), VFS winners
        # (VP over CP over EUI-less base; Expansion2 over base), delivered when their BUTTONPOPUP record first appears.
        if os.environ.get('CIV5_CL31_SPLASHES')=='1':
            P=GAME/'Assets/UI/InGame/Popups';VPO=MODS/'(2) Vox Populi/Core Files/Overrides';CPO=MODS/'(1) Community Patch/Core Files'
            chains+=[('TechAwardPopup',CPO/'Overrides/TechAwardPopup.lua'),('WhosWinningPopup',VPO/'WhosWinningPopup.lua'),
                ('WonderPopup',CPO/'Overrides/WonderPopup.lua'),('GoldenAgePopup',P/'GoldenAgePopup.lua'),('NewEraPopup',CPO/'Overrides/NewEraPopup.lua'),
                ('NaturalWonderPopup',VPO/'NaturalWonderPopup.lua'),('GreatPersonRewardPopup',P/'GreatPersonRewardPopup.lua'),
                ('CityStateDiploPopup',EUI/'CityStateDiploPopup.lua'),('EventPopup',CPO/'New UI/EventPopup.lua'),
                ('CityEventPopup',CPO/'New UI/CityEventPopup.lua'),('BarbarianCampPopup',P/'BarbarianCampPopup.lua'),
                ('GoodyHutPopup',VPO/'GoodyHutPopup.lua'),('TextPopup',P/'TextPopup.lua'),('NotificationLogPopup',CPO/'Overrides/NotificationLogPopup.lua')]
        # CL24 (C5s Q4): EUI TechTree, the BUTTONPOPUP_CHOOSETECH display the client opens at T134 (its body and
        # TechButtonInclude/TechHelpInclude load on SequenceGameInitComplete, as in the client). Its listeners run as the
        # client's (a refusal fails the handler); CIV5_CL24_TECHTREE_CENSUS=1 runs them as a chain census instead.
        if os.environ.get('CIV5_CL24_TECHTREE_CENSUS')=='1':chains.append(('TechTree',TECHTREE))
        contexts+=chains+[('TechTree',TECHTREE)]*(os.environ.get('CIV5_CL24_TECHTREE_CENSUS')!='1')
        # The client's PopupPriority table (client/spec/c7c-popup-data.json; TechTree.lua:57 PopupPriority.InGameUtmost).
        priorities=cl3.read(ROOT/'client/spec/c7c-popup-data.json')['priorities']
        core.execute('PopupPriority={'+','.join(f'{p["name"]}={int(p["value"])}' for p in priorities)+'}')
    setup['context_sources']={n:cl3.info(f) for n,f in contexts}
    setup['context_load']={}
    for name,path in contexts:
        wrap=f'CL21WrapEvents(CL16Env_{name},{json.dumps(name)});' if (name,path) in chains else ''
        setup['context_load'][name]=core.execute(f'CL16Env_{name}=CL15Environment({json.dumps(name)});CL16Env_{name}.L=Locale.ConvertTextKey;{wrap}'
            f'local ok,err=pcall(CL15LoadFile,{json.dumps(str(path))},CL16Env_{name});return {{ok=ok,err=tostring(err)}}',1)[0]
    # Keep the complete TradeLogic helper bodies and its real hide handler for the state-41 refusal.
    trade = EUI/'TradeLogic.lua'
    setup['context_sources']['TradeLogic'] = cl3.info(trade)
    setup['context_load']['TradeLogic'] = core.execute('CL31Trade=CL15Environment("TradeLogic");'
        f'local ok,err=pcall(CL15LoadFile,{json.dumps(str(trade))},CL31Trade);return {{ok=ok,err=tostring(err)}}',1)[0]
    assert setup['context_load']['TradeLogic']['ok'], setup['context_load']['TradeLogic']
    core.cl31_context_load = setup['context_load']
    core.execute('CL31TrackVisibility(CL31Trade.ContextPtr);local queue=UIManager.QueuePopup;'
        'function UIManager:QueuePopup(ctx,...) if CL31PopupVisibility(ctx,false) then return end;return queue(self,ctx,...) end')
    # EUI defers CityView/TopPanel bodies to SequenceGameInitComplete (fired once at startup).
    setup['cityview_load']=core.execute('''CL15CityEnv=CL16Env_CityView
        local ok2,err2=pcall(Events.SequenceGameInitComplete)
        return {ok=true,init_ok=ok2,init_err=tostring(err2)}''',1)[0]
    setup['init_listener_errors']=core.execute('local r=CL16ListenerErrors;CL16ListenerErrors={};return r',1)[0]
    # CL20 (c): the installed UnitMemberOverlay OnDimEvent (UnitShouldDimFlag listener, UnitMemberOverlay.lua:562-589); its
    # g_MasterList holds one member per unit here, so the full read chain (GetUnitByID, IsDead, GetActivePlayer, GetTeam) runs.
    dim=body(UNITMEMBER,'function OnDimEvent','Events.UnitShouldDimFlag.Add');setup['unitmember_source']=dict(cl3.info(UNITMEMBER),body=dim)
    core.execute('CL20DimMembers=0;g_MasterList=setmetatable({},{__index=function(_,p) return setmetatable({},{__index=function(_,u) '
        'return {{SetDimState=function() CL20DimMembers=CL20DimMembers+1 end}} end}) end})'+chr(10)
        +dim.replace('function OnDimEvent','function CL20OnDimEvent',1)+chr(10)+'Events.UnitShouldDimFlag.Add(CL20OnDimEvent)')
    # CL20 (d): a UnitSelectionCleared listener reading the selection-list queries as CP InGame.lua:1036/1049 does.
    core.execute('CL20SelectionCleared={};Events.UnitSelectionCleared.Add(function() CL20SelectionCleared[#CL20SelectionCleared+1]='
        '{work=UI.CanSelectionListWork(),found=UI.CanSelectionListFound(),turn=Game.GetGameTurn()} end)')
    setup['active_player_event']=load_active_player(core,report,out)
    # CL19: the client opts in to the C5p stream at load and runs its first frames: the dirty flush of the load-time
    # bits (no cycle counter is armed at load), delivered to the loaded contexts.
    cl3.signature(core.dll,'civ5core_ui_enable_c5p_stream',c.c_int,[c.c_uint64]);cl3.signature(core.dll,'civ5core_ui_flush_dirty',c.c_char_p,[c.c_uint64])
    core.checked(core.dll.civ5core_ui_enable_c5p_stream(core.handle))
    flush=json.loads(core.dll.civ5core_ui_flush_dirty(core.handle));mark=core.execute('return #CL15Trace',1)[0]
    delivered=core.execute('local r={};'+''.join(f'do local ok,err=pcall(Events.{e["event"]});r[#r+1]={{event={json.dumps(e["event"])},ok=ok,err=tostring(err)}} end ' for e in flush['events'])+'return r',1)[0]
    refused=core.execute(f'local r={{}};for i={int(mark)}+1,#CL15Trace do local t=CL15Trace[i];if not t.ok then r[#r+1]=t.name..": "..tostring(t.error) end end;return r',1)[0]
    setup['cl19_load_flush']=dict(flush=flush,delivered=delivered,refused=refused,listener_errors=core.execute('local r=CL16ListenerErrors;CL16ListenerErrors={};return r',1)[0])
    print('CL19 load flush',flush,refused,flush=True)
    if getattr(core,'cl18_last_selected',False):
        # CL18 Q7 variant: the client's CL4 bridge self-check at load selects the first unit and clears it
        # (client/src/m2_bridge.cpp checkCoreBridges), so UI.GetLastSelectedUnit is non-nil afterwards.
        cl3.signature(core.dll,'civ5core_ui_select_unit',c.c_int,[c.c_uint64,c.c_int,c.c_int])
        first=core.execute('for u in Players[0]:Units() do return u:GetID() end',1)[0]
        core.checked(core.dll.civ5core_ui_select_unit(core.handle,0,int(first)));core.checked(core.dll.civ5core_ui_select_unit(core.handle,-1,-1))
        setup['last_selected_fixture']=dict(unit=first,last=core.execute('local u=UI.GetLastSelectedUnit();return u and u:GetID() or -1',1)[0])
    setup['enums_present']=core.execute('return CL15Enums',1)[0]
    setup['listeners']=core.execute('''return {popup=Events.SerialEventGameMessagePopup.Count(),dirty=Events.SerialEventCityScreenDirty.Count(),
        enter=Events.SerialEventEnterCityScreen.Count(),own=rawget(CL15CityEnv,'Events')~=nil,same=CL15CityEnv.Events==Events}''',1)[0]
    setup['load_natives']=core.execute('return #CL15Trace',1)[0]
    setup['load_refused']=core.execute('local r={};for _,t in ipairs(CL15Trace) do if not t.ok then r[#r+1]=t end end;return r',1)[0]
    report['r129_setup']=setup;print('R129 setup',setup['cityview_load'],flush=True)


def run(core,out,report):
    tail=dict(steps=[],status='RUNNING',setup=report.get('r129_setup'));report['r129']=tail
    def snapshot(label):
        disk_wait('CL15 snapshot '+label,out/'disk-gates.jsonl')
        core.checked(core.dll.civ5core_cl10_probe_snapshot(core.handle,label.encode()))
        return out/'core'/('state_cl10_'+label+'.bin')
    def pair(label,call):
        before=snapshot(label+'_before')
        try:value=call();ok=True
        except Exception as error:value=str(error)[:600];ok=False
        after=snapshot(label+'_after');row=dict(step=label,ok=ok,value=value,**difference(before,after,out/(label+'-diff.json')))
        before.unlink();after.unlink();tail['steps'].append(row);cl3.write(out/'r129.json',tail)
        print('R129',label,ok,row['changed_bytes'],str(value)[:200],flush=True);return row
    for name,result,args in [('ui_read',c.c_char_p,[c.c_uint64]),('ui_notifications',c.c_char_p,[c.c_uint64]),
        ('ui_drain_callbacks',c.c_char_p,[c.c_uint64]),('hud_ui',c.c_char_p,[c.c_uint64]),('ui_state',c.c_char_p,[c.c_uint64]),
        ('ui_rebroadcast_notifications',c.c_int,[c.c_uint64]),('ui_update_notifications',c.c_int,[c.c_uint64]),
        ('notification_can_dismiss',c.c_int,[c.c_uint64,c.c_int]),('lua_push_notification',c.c_int,[c.c_uint64,c.c_void_p,c.c_int]),
        ('ui_cycle_frame',c.c_char_p,[c.c_uint64,c.c_int]),('ui_flush_dirty',c.c_char_p,[c.c_uint64])]:
        cl3.signature(core.dll,'civ5core_'+name,result,args)
    def abi(name,*args):
        value=getattr(core.dll,'civ5core_'+name)(core.handle,*args)
        if value in (None,0,-1) and name not in ('notification_can_dismiss',):
            raise RuntimeError(core.dll.civ5core_last_error().decode())
        return json.loads(value) if isinstance(value,bytes) else value
    try:
        legal=core.json('legal_commands');tail['legal_types']=sorted({r['type'] for r in legal['commands']})
        tail['phase']=legal.get('phase');tail['next_sequence']=legal['next_sequence']
        # 1. The client's R129 refresh/checkpoint ABI calls in the returned mandatory choice.
        read=pair('abi_ui_read',lambda:abi('ui_read'))
        pair('abi_hud_ui',lambda:abi('hud_ui'))
        pair('abi_ui_state',lambda:abi('ui_state'))
        notifications=pair('abi_ui_notifications',lambda:abi('ui_notifications'))
        class Input(c.Structure):
            _fields_=[('size',c.c_uint32)]+[(n,c.c_int32) for n in ('mode','value','focused','widget','popup','city','alt','shift','ctrl')]
        cl3.signature(core.dll,'civ5core_ui_set_input',c.c_int,[c.c_uint64,c.POINTER(Input)])
        current=read['value'];value=Input(c.sizeof(Input),current['interface_mode'],current['interface_mode_value'],
            int(current.get('focused',False)),0,int(current['popup_up']),int(current['city_screen_up']),0,0,0)
        pair('abi_ui_set_input',lambda:abi('ui_set_input',c.byref(value)))
        pair('abi_ui_rebroadcast_notifications',lambda:abi('ui_rebroadcast_notifications'))
        pair('abi_ui_update_notifications',lambda:abi('ui_update_notifications'))
        callbacks=pair('abi_ui_drain_callbacks',lambda:abi('ui_drain_callbacks'))
        # CL18: the drain returns at most 4096 records; the rest of the R129 frame (the T129 activation) follows.
        import resume20
        r129_records=list(callbacks['value']) if callbacks['ok'] else []
        while True:
            more=abi('ui_drain_callbacks')
            if not more:break
            r129_records+=more
        tail['cl18_r129_record_count']=len(r129_records)
        tail['callbacks_before_activation']=[r.get('name') for r in callbacks['value']] if callbacks['ok'] else callbacks['value']
        lookup=core.execute('return Players[0]:GetEndTurnBlockingNotificationIndex()',1)[0]
        tail['blocking_notification']=lookup
        items=notifications['value']['items'] if notifications['ok'] else abi('ui_notifications')['items']
        item=next(i for i in items if i['id']==int(lookup));tail['production_notification']=item
        pair('abi_notification_can_dismiss',lambda:abi('notification_can_dismiss',int(lookup)))
        def push():
            top=core.lua.lua_gettop(core.state);count=abi('lua_push_notification',core.state,int(lookup))
            values=[core.value(top+i+1) for i in range(count)];core.lua.lua_settop(core.state,top);return values
        pushed=pair('abi_lua_push_notification',push)
        # 2. The installed NotificationPanel left-click handler inside pending_response.
        core.execute('CL15TraceOn()')
        # CL16 1. The leave at the returned boundary (C5h rule: Events.LeavingLeaderViewMode after the accepted
        # answer): LeaderHeadRoot OnLeavingLeader (SetLeaderHeadRootUp(false), DequeuePopup -> OnShowHide(hide)),
        # NotificationPanel (leave leader mode -> UpdateCivList). DequeuePopup runs the context's hide handler.
        rows=tail.setdefault('cl16',[])
        core.execute('''CL16Dequeued={}
            function UIManager:DequeuePopup(ctx) CL16Dequeued[#CL16Dequeued+1]=ctx:GetID();if CL31PopupVisibility(ctx,true) then return end;local h=rawget(ctx,'__showhide');if h then h(true,false) end end''')
        requests=out/'core/core_requests.jsonl'
        def count():return len(requests.read_text().splitlines()) if requests.exists() else 0
        def cl16(label,lua):
            before=count();row=snapshot_pair(core,out,label,lambda:core.execute(lua,1)[0],rows);row['commands']=count()-before
            cl3.write(out/'r129.json',tail);return row
        cl16('leave_after_answer','local ok,err=pcall(Events.LeavingLeaderViewMode);return {ok=ok,err=tostring(err),dequeued=CL16Dequeued,root=UI.GetLeaderHeadRootUp(),listeners=Events.LeavingLeaderViewMode.Count()}')
        # Goodbye (LeaderHeadRoot OnClose, 357-363) at the returned boundary after the leave: qualification only.
        cl16('goodbye_after_leave','local ok,err=pcall(CL16Env_LeaderHeadRoot.OnClose);return {ok=ok,err=tostring(err),root=UI.GetLeaderHeadRootUp()}')
        # CL18: the rest of the returned frame per the interim contract (TopPanel/ActionInfoPanel/UnitPanel/NotificationPanel).
        resume20.r129_frame(core,out,tail,abi,pair,core.auto_unit_cycle,r129_records)
        # CL16 2. Choice-window reads: NotificationPanel UpdateCivListNow (its context update) and the TopPanel per-frame
        # update after SerialEventGameDataDirty (TopPanel UpdateTopPanel, NotificationPanel UpdateCivList).
        tick=lambda env:f'local u=rawget(CL16Env_{env}.ContextPtr,"__update");local ok,err=pcall(u or error);'
        cl16('game_data_dirty','local ok,err=pcall(Events.SerialEventGameDataDirty);return {ok=ok,err=tostring(err)}')
        cl16('civlist_update',tick('NotificationPanel')+'return {ok=ok,err=tostring(err),ticked=u~=nil}')
        cl16('toppanel_update',tick('TopPanel')+'return {ok=ok,err=tostring(err),ticked=u~=nil}')
        cl16('civlist_census','CL15Enumerate=true;pcall(Events.SerialEventGameDataDirty);'+tick('NotificationPanel')+'CL15Enumerate=false;return {ok=ok,err=tostring(err)}')
        cl16('toppanel_census','CL15Enumerate=true;pcall(Events.SerialEventGameDataDirty);'+tick('TopPanel')+'CL15Enumerate=false;return {ok=ok,err=tostring(err)}')
        # CL17 3. TopPanel at T129 after its update in the returned choice: the displayed turn and the End Turn blocking state
        # (ActionInfoPanel's End Turn text follows Player:GetEndTurnBlockingType; CP ActionInfoPanel.lua OnEndTurnDirty).
        tail['cl17_toppanel']=core.execute('local c=CL16Env_TopPanel.Controls;return {current_turn=rawget(c.CurrentTurn,"__text"),'
            'game_turn=Game.GetGameTurn(),turn_string=Game.GetTurnString(),blocking_type=Players[0]:GetEndTurnBlockingType(),'
            'blocking_notification=Players[0]:GetEndTurnBlockingNotificationIndex()}',1)[0]
        print('CL17 TopPanel',tail['cl17_toppanel'],flush=True)
        tail['cl16_refused_names']=sorted({t['name']+': '+(t.get('error') or '')[:120] for r in rows for t in r['refused']})
        tail['cl16_read_names']=sorted({t['name'] for r in rows if r['step'] in ('civlist_census','toppanel_census') for t in r['natives']})
        tail['cl16_listener_errors']=core.execute('local r=CL16ListenerErrors;CL16ListenerErrors={};return r',1)[0]
        print('CL16 refused',tail['cl16_refused_names'],tail['cl16_listener_errors'],flush=True)
        click=body(NOTIFICATION,'local function GenericLeftClick( Id )','local function GenericRightClick')
        tail['notification_source']=dict(cl3.info(NOTIFICATION),body=click)
        data=pushed['value']
        core.execute('Map_GetPlot=Map.GetPlot;g_mouseExit=true;g_ActiveNotifications={['+str(int(lookup))+']=1}\n'
            'g_NotificationButtons={[1]={Sequence=1,{'+','.join(json.dumps(v) for v in data)+'}}}\n'
            +click.replace('local function GenericLeftClick( Id )','function CL15GenericLeftClick()\nlocal Id='+str(int(lookup)),1))
        requests=out/'core/core_requests.jsonl'
        def respond(function):
            before=len(requests.read_text().splitlines()) if requests.exists() else 0
            ok,error=core.respond(function)
            lines=requests.read_text().splitlines() if requests.exists() else []
            submitted=[json.loads(l)['request'] for l in lines[before:]]
            return dict(returned=ok,error=error,submitted=submitted)
        reply=respond('CL15GenericLeftClick');tail['notification_click']=reply;print('R129 notification',reply,flush=True)
        assert reply['returned']==1 and len(reply['submitted'])==1 and ' notification_activate ' in reply['submitted'][0],reply
        # 3. The native activation queues BUTTONPOPUP_CHOOSEPRODUCTION; CityView's installed handler opens the city.
        popups=abi('ui_drain_callbacks');tail['callbacks_after_activation']=popups
        popup=next((r for r in popups if 'Popup' in r.get('name','')),None);tail['popup']=popup
        def fields(record):
            return {f['name']:f['value'] for f in (record or {}).get('payload',[])}
        info=fields(popup).get('kPopup',{})  # ui.AddPopup copies the native CvPopupInfo
        args=dict(Type=info.get('eButtonPopupType'),Data1=info.get('iData1'),Data2=info.get('iData2'),Data3=info.get('iData3'),
            Option1=info.get('bOption1'),Option2=info.get('bOption2'),Text=info.get('szText'),
            Data4=info.get('iFlags'),Data5=0,Priority=10000)  # CL19 (C5P-POPUP-01): Data4 = iFlags, Data5 = 0, Priority 10000; Choice1..3 absent
        tail['popup_info']=args
        def trace_since(mark):
            return core.execute(f'local r={{}};for i={mark}+1,#CL15Trace do r[#r+1]=CL15Trace[i] end;return r',1)[0] or []
        def fire(label,lua):
            mark=core.execute('return #CL15Trace',1)[0]
            row=pair(label,lambda:core.execute(lua,1)[0])
            row['natives']=trace_since(int(mark));row['refused']=[t for t in row['natives'] if not t['ok']]
            cl3.write(out/'r129.json',tail);return row
        popupinfo='{'+','.join(f'{k}={json.dumps(v) if not isinstance(v,bool) else str(v).lower()}' for k,v in args.items() if v is not None)+'}'
        fire('cityview_choose_production_popup','local ok,err=pcall(Events.SerialEventGameMessagePopup,'+popupinfo+');return {ok=ok,err=tostring(err),up=UI.IsCityScreenUp(),listeners=Events.SerialEventGameMessagePopup.Count(),choose=ButtonPopupTypes.BUTTONPOPUP_CHOOSEPRODUCTION}')
        # CL20 (b): CityView's enter listener sends Network.SendUpdateCityCitizens (CityView.lua:2733-2736) -> city_update_citizens.
        before_requests=len(requests.read_text().splitlines()) if requests.exists() else 0
        enter=fire('cityview_enter_city_screen','local ok,err=pcall(Events.SerialEventEnterCityScreen);return {ok=ok,err=tostring(err),up=UI.IsCityScreenUp()}')
        lines=requests.read_text().splitlines() if requests.exists() else []
        tail['cl20_citizens']=dict(submitted=[json.loads(l)['request'] for l in lines[before_requests:]],changed_bytes=enter['changed_bytes'],
            enter_ok=enter['value'],refused=[t['name']+': '+str(t.get('error'))[:160] for t in enter['refused']],
            order='after CityView CHOOSEPRODUCTION popup -> UI.DoSelectCityAtPlot (CL6.CityScreenChanged up) -> SerialEventEnterCityScreen; before the Library response')
        print('CL20 citizens',tail['cl20_citizens'],flush=True)
        # CL17 1. The engine's requests queued by DoSelectCityAtPlot (CL6 HUD), delivered as the installed Lua subscribes:
        # CL6.CityScreenChanged(up) -> SerialEventEnterCityScreen (client mapping), ui.updateCityScreen -> SerialEventCityScreenDirty
        # (CityView.lua:2722 UpdateCityView, which schedules UpdateStuffNow on the context update), then one update tick.
        selection=abi('ui_drain_callbacks');tail['callbacks_after_city_select']=selection
        tail['city_requests']=[r.get('name') for r in selection]
        tick='local u=rawget(CL15CityEnv.ContextPtr,"__update");local ok,err=xpcall(u or error,debug.traceback);'
        stacks=('local n,lib=0,nil;for _,c in ipairs(CL15Controls) do if tostring(c.__name):find("/SelectionInstance.Button",1,true) then '
            'if c.__voids[1]~=nil then n=n+1 end;if c.__voids[1]==1 and c.__voids[2]==CL17Library then lib=c end end end '
            'CL17LibraryButton=lib;return n,lib~=nil')
        core.execute('CL17Library=GameInfo.Buildings.BUILDING_LIBRARY.ID;function CL17Stacks() '+stacks+' end')
        # CL19 (C5P-CITY-01): ui.updateCityScreen has no direct event; its bits reach the next flush (CityScreenDirty via 21).
        # The returned choice: the direct events of the selection records, then the flush, then CityView's update.
        import resume20
        city_calls,city_retained,_=resume20.Resume(core,out,tail,abi,pair,None,core.auto_unit_cycle).plan(selection)
        city_flush=abi('ui_flush_dirty');city_calls+=[('Events.'+e['event'],[]) for e in city_flush['events']]
        tail['cl19_city_select']=dict(delivered=[e for e,_ in city_calls],flush=city_flush,retained=city_retained)
        print('CL19 city select',tail['cl19_city_select']['delivered'],city_flush,flush=True)
        city_lua=''.join(f'pcall({e}{"," if a else ""}{",".join(resume20.lua_value(x) for x in a)});' for e,a in city_calls)
        fire('cityview_screen_dirty',city_lua+tick
            +'local n,lib=CL17Stacks();return {ok=ok,err=tostring(err),ticked=u~=nil,buttons=n,library=lib}')
        census=fire('cityview_screen_dirty_census','CL15Enumerate=true;pcall(Events.SerialEventCityScreenDirty);'+tick
            +'CL15Enumerate=false;local n,lib=CL17Stacks();return {ok=ok,err=tostring(err),buttons=n,library=lib}')
        tail['cityview_refused_names']=sorted({t['name']+': '+(t.get('error') or '')[:120] for t in census['refused']})
        tail['cityview_reached_names']=sorted({t['name'] for t in census['natives'] if t['ok']})
        tail['cl17_listener_errors']=core.execute('local r=CL16ListenerErrors;CL16ListenerErrors={};return r',1)[0]
        tail['missing_globals']=core.execute('return CL15MissingGlobals',1)[0];tail['missing_includes']=core.execute('return CL15MissingIncludes',1)[0]
        print('CL17 list',tail['steps'][-2]['value'],tail['cityview_refused_names'],flush=True)
        # 4. Library: the original Button's registered Mouse.eLClick (g_SelectionListCallBacks, CityView.lua:1178)
        # with its voids, inside the choice response (handleBuildOrder -> doCityPushOrder -> Game.CityPushOrder).
        library=core.execute("return CL17Library",1)[0];tail['library_id']=library
        core.execute('function CL15Library() local b=assert(CL17LibraryButton,"no Library button in the selection list");'
            'local f=assert(b.__callbacks[Mouse.eLClick],"Library button has no left-click callback");return f(b.__voids[1],b.__voids[2],b) end')
        mark=core.execute('return #CL15Trace',1)[0]
        reply=respond('CL15Library');reply['natives']=trace_since(int(mark));tail['library_click']=reply
        print('R129 library',{k:reply[k] for k in ('returned','error','submitted')},flush=True)
        assert reply['returned']==1 and len(reply['submitted'])==1 and ' production_push ' in reply['submitted'][0],reply
        # CL19: the exe closes its city screen on the Lua-fired SerialEventExitCityScreen (ExitCityScreen in the Library
        # response); the client's CL6 transition is civ5core_ui_set_city_screen(0) after the accepted answer (CL17 'NOT measured').
        cl3.signature(core.dll,'civ5core_ui_set_city_screen',c.c_int,[c.c_uint64,c.c_int])
        closed=pair('cl19_city_screen_down',lambda:abi('ui_set_city_screen',0));tail['cl19_city_screen_down']=closed['value']
        # 5. Resume the suspended operation; T129 idle.
        resumed=core.json('end_turn_interactive',90000)
        tail['continuation']={k:resumed.get(k) for k in ('status','turn','phase','decision_kind','blocking_type')}
        assert resumed['status']=='ok' and resumed['turn']==129,tail['continuation']
        tail['status']='CHOICE PASS'
        # CL18: the callbacks of the Library response's tail and of the resume, drained once (one native frame).
        tail['cl18_resume_records']=abi('ui_drain_callbacks')
        tail['library_exit']=core.execute('return {last=(function() local u=UI.GetLastSelectedUnit();return u and u:GetID() or -1 end)(),'
            'head=(function() local u=UI.GetHeadSelectedUnit();return u and u:GetID() or -1 end)(),camera=CL18Camera}',1)[0]
        # 6. Goodbye on the leftover leader panel (LeaderHeadRoot OnClose) at idle T129: commands and bytes.
        close=body(LEADERROOT,'function OnClose()','Controls.BackButton:RegisterCallback')
        tail['goodbye_source']=dict(cl3.info(LEADERROOT),body=close)
        core.execute(close.replace('function OnClose()','function CL15Goodbye()',1))
        before=len(requests.read_text().splitlines())
        goodbye=pair('goodbye_idle',lambda:core.execute('local ok,err=pcall(CL15Goodbye);return {ok=ok,err=tostring(err)}',1)[0])
        goodbye['commands']=len(requests.read_text().splitlines())-before;tail['goodbye']=goodbye
        # CL18: the interim resume contract delivered to the installed contexts, then the original controls to T130.
        import resume20
        cl18=resume20.run(core,out,tail,abi,pair,core.auto_unit_cycle)
        if getattr(core,'cl21_chains',False):tail['cl21_chains_r129']=core.execute('return CL21Chains',1)[0]
        tail['cl20_selection_cleared']=core.execute('return CL20SelectionCleared',1)[0];tail['cl20_dim_members']=core.execute('return CL20DimMembers',1)[0]
        tail['h130']=cl18['h130'];tail['status']='PASS' if tail['h130'] else 'FAIL'
    except Exception as error:
        tail.update(status='FAIL',error=str(error)[:1500])
    cl3.write(out/'r129.json',tail);print('R129',tail['status'],tail.get('error','')[:400],flush=True)
    return tail
