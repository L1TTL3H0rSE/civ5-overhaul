"""CL20: as CL19 (state19), with the CL20 engine admissions measured on the M3 path (busy predicate in AI-progress
frames, city_update_citizens at CityView enter, UnitMemberOverlay OnDimEvent, selection-list queries), then M4 to T140 through the
contract controls, the private save at T140 and a fresh-process reload (m4.py). CL19: as CL18 (state18), with the reconciled CL19 resume table (host/CONTRACT.md): the C5p stream enabled at load, the
direct events in stream order, the engine dirty flush per frame and the idle cycle frame. CL18 docstring follows. CL18: as CL17 (state17), then after the Library answer and the resume the interim resume contract delivered to the
installed ActionInfoPanel/UnitPanel/TopPanel and the original controls to T130 (resume19.py). --last-selected: the client's
load-time bridge self-check selection (CL17 Q7). CL15: the T128 answers as CL14 (installed DiscussionDialog/TradeLogic bodies), then R129 through the
installed original Lua (r129.py). CL14 docstring follows. CL14 (on the CL13 probe): the state-4 response clears the scratch deal at the original point;
NotificationPanel UpdateCivListNow's scratch-deal reads (IsPossibleToTradeItem gold/GPT/resources)
run inside it. Raw pairs around refused responses, exact restore of the scratch deal, the original
TradeLogic OnBack accepted, and the exact standalone replay inherited from CL12."""
import argparse
import ctypes as c
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from common import ROOT,WORK,BUNDLE,cl3,configure,gate,disk_wait,loaded_gamecore,copy
CL12=ROOT/'host/cl12_probe'
DISCUSSION=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS/(2) Vox Populi/Core Files/Overrides/DiscussionDialog.lua"
sys.path.insert(0,str(ROOT/'host/cl10_probe'))
from pregame import Probe
from cache import difference
from host.cl8_probe.pending import original_calls, native_refusals
from host.cl5_probe.interactive import envelope

SPIES = '''local rows=Players[0]:GetEspionageSpies();local out={}
for _,row in ipairs(rows) do local keys={};for k in pairs(row) do keys[#keys+1]=k end;table.sort(keys)
local fields={};for _,k in ipairs(keys) do fields[#fields+1]=k..'='..tostring(row[k]) end
out[#out+1]=table.concat(fields,';') end;return table.concat(out,'|')'''
# NotificationPanel.lua UpdateCivListNow 1526/1531/1543/1560: g_deal is UI.GetScratchDeal().
DEALREADS = '''local deal=UI.GetScratchDeal();local out={'items='..tostring(deal:GetNumItems())}
local gold,gpt,res=0,1,3 -- CvDealClasses.h TradeableItems; this probe state has no GameInfo/enum tables
for id=1,63 do local p=Players[id]
if p:IsMajorCiv() and p:IsAlive() and Teams[Players[0]:GetTeam()]:IsHasMet(p:GetTeam()) and not Teams[Players[0]:GetTeam()]:IsAtWar(p:GetTeam()) then
local row={id,tostring(deal:IsPossibleToTradeItem(id,0,gold,1)),tostring(deal:IsPossibleToTradeItem(id,0,gpt,1))}
for r=0,56 do row[#row+1]=(deal:IsPossibleToTradeItem(id,0,res,r,1) and 'T' or 'F')..(deal:IsPossibleToTradeItem(0,id,res,r,1) and 'T' or 'F') end -- Resources 0..56 (sealed modded.db)
out[#out+1]=table.concat(row,':') end end
local bully={};for id=0,63 do local m=Players[id];if m:IsMinorCiv() and m:IsAlive() then bully[#bully+1]=id..'='..tostring(m:CanMajorBullyGold(0)) end end
deal:ResetIterator();out[#out+1]='bully='..table.concat(bully,',');out[#out+1]='next='..tostring((deal:GetNextItem()))
return table.concat(out,'|')'''
DUMP = '''local d=UI.GetScratchDeal();local r={d:GetFromPlayer(),d:GetToPlayer(),d:GetStartTurn(),d:GetDuration(),d:GetEndTurn(),d:GetNumItems(),d:GetSurrenderingPlayer()}
for i=1,#r do r[i]=tostring(r[i]) end;d:ResetIterator()
while true do local t={d:GetNextItem()};if not t[1] then break end;for i=1,#t do t[i]=tostring(t[i]) end;r[#r+1]=table.concat(t,',') end
return table.concat(r,'|')'''
CLEAR = "local deal=UI.GetScratchDeal();local before=deal:GetNumItems();deal:ClearItems();return tostring(before)..':'..tostring(deal:GetNumItems())"


# CL31 item 1: lab copies of astra-cl0 T139 (stand/longgame/README.md, LG1 map): case -> loaded-copy setup environment.
LAB_SAVE=Path('E:/civ5-cl30-20261021/historical/r12/inputs/astra-cl0-20261010.Civ5Save')
LABS={'league_proposal':dict(CIV5_CL9_LAB_CASE='league_proposal'),'league_vote':dict(CIV5_CL9_LAB_CASE='league_vote'),
      'city_puppet':dict(CIV5_CL7_LAB_CASE='city_puppet'),'capture':dict(CIV5_R12_LAB_CASE='capture'),
      'archaeology':dict(CIV5_R12_LAB_CASE='archaeology'),'player_event':dict(CIV5_R12_LAB_CASE='player_event'),
      'espionage_event':dict(CIV5_CL7_LAB_CASE='espionage',CIV5_R12_LAB_CASE='espionage_event')}
LAB_STEPS={'capture':('attack_city',None),'archaeology':('build','BUILD_ARCHAEOLOGY_DIG')}


PROGRESS = '''CL20Progress={calls=0,rows={},update_ticks=0,update_refusals=0,busy_true=0}
function CL20ProgressCallback(json)
    local p=CL20Progress;p.calls=p.calls+1
    local mark=#CL15Trace;local routed=false
    if CL20RouteTurnEnd then CL20RouteTurnEnd=false;routed=true;pcall(Events.ActivePlayerTurnEnd) end
    local busy=IsGameCoreBusy()
    local u=rawget(CL16Env_NotificationPanel.ContextPtr,"__update");local ok,err=true,nil
    local m2=#CL15Trace
    if u then ok,err=pcall(u) end
    local n,refused=0,{}
    for i=m2+1,#CL15Trace do n=n+1;local t=CL15Trace[i];if not t.ok then refused[#refused+1]=t.name..": "..tostring(t.error):sub(1,120) end end
    p.update_ticks=p.update_ticks+(u and 1 or 0);p.update_refusals=p.update_refusals+#refused;p.busy_true=p.busy_true+(busy and 1 or 0)
    if routed or #refused>0 or p.calls<=2 then
        p.rows[#p.rows+1]={call=p.calls,busy=busy,update=u~=nil,ok=ok,err=err and tostring(err):sub(1,200),update_natives=n,refused=refused,routed=routed,turn_end_natives=m2-mark}
    end
end'''


def replay(out,save,mods,report):
    directory=out/'host';disk_wait('CL13 standalone inputs',out/'disk-gates.jsonl');cl3.copy_databases(directory)
    command=[str(BUNDLE.resolve()/'civ5host64.exe'),'--mode','load','--out',str(directory),
        '--game',str(BUNDLE.resolve()),'--dll',str(BUNDLE.resolve()/'CvGameCore_Expansion2.dll'),
        '--db',str(directory/'gameplay.db'),'--text',str(directory/'localization.db'),'--save',str(save),
        '--turns','0','--command','none','--diagnostics','full','--observe-players','0',
        '--observation-version','2','--mods',str(mods),'--session','stdio','--profile','owner-game',
        '--tutorial-settings-copy',str(out/'UserSettings.ini')]
    gate('CL13 standalone load');began=time.perf_counter()
    with (directory/'host.log').open('wb') as log:
        child=subprocess.Popen(command,cwd=directory,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log)
        def receive():
            data=child.stdout.readline(32*1024*1024);assert data.endswith(b'\n'),data[-1000:]
            return json.loads(data)
        def send(line):
            disk_wait('CL13 standalone command',out/'disk-gates.jsonl')
            child.stdin.write((line+'\n').encode());child.stdin.flush();return receive()
        seq=0;closed=False
        try:
            assert receive()['status']=='ready'
            if report.get('resume_state'):
                assert send('cl12_resume_state')==report['resume_state']
            if report.get('scratch_fixture'):assert send('cl12_seed_scratch') is True
            if report.get('spy_fixture'):assert send('cl12_seed_spy') is True
            reply=send(report['outer']);seq=reply['id']
            for row in report['decisions']:
                assert reply['status']=='pending' and reply['id']==row['pending']['id'],reply
                for read in row['reads']:
                    actual=send('cl12_probe '+read['operation'])
                    assert actual==dict(ok=True,value=read['value']),actual
                    for suffix in ('before','after'):
                        name=f'state_cl10_cl12_p{row["speaker"]}_{read["operation"]}_{suffix}.bin'
                        assert (out/'core'/name).read_bytes()==(directory/name).read_bytes(),name
                    read['standalone_bytes_equal']=True
                reply=send(row['answer_request']);seq=reply['id']
            assert reply['status']=='ok' and reply['turn']==129,reply
            assert (out/'core'/f'state_step_{seq}.bin').read_bytes()==(directory/f'state_step_{seq}.bin').read_bytes()
            reply=send(f'1 {seq+1} close');closed=True;assert reply['status']=='closed'
        finally:
            if not closed and child.poll() is None:
                child.stdin.write(f'1 {seq+1} close\n'.encode());child.stdin.flush()
            child.stdin.close();status=child.wait();child.stdout.close()
    assert status==0,status
    return dict(status='PASS',pid=child.pid,finished=time.time(),seconds=time.perf_counter()-began,
        command=command,final_raw_bytes_equal=True)


def r129(core,out):
    """Native M3 tail after the T129 mandatory production boundary; refusals are recorded, not hidden."""
    import sqlite3
    tail=dict(steps=[])
    def step(name,call):
        try:
            value=call();tail['steps'].append(dict(step=name,status='PASS',value=value));return value
        except Exception as error:
            tail['steps'].append(dict(step=name,status='FAIL',error=str(error)[:600]));raise
    try:
        legal=core.json('legal_commands');tail['legal_types']=sorted({r['type'] for r in legal['commands']})
        tail['choice_operations']=core.json('choice_lua_operations')
        step('UI.DoSelectCityAtPlot(Rome)',lambda:core.execute('local c=Players[0]:GetCityByID(1174);UI.DoSelectCityAtPlot(c:Plot());return tostring(UI.IsCityScreenUp())',1)[0])
        library=next(r for r in legal['commands'] if r['type']=='production_push' and r['unit']==1174 and r['symbol']=='BUILDING_LIBRARY')
        tail['library_request']=library['request']
        db=sqlite3.connect((WORK/'inputs/modded.db').as_uri()+'?mode=ro',uri=True)
        try:ident=db.execute("SELECT ID FROM Buildings WHERE Type='BUILDING_LIBRARY'").fetchone()[0]
        finally:db.close()
        y=library['y']
        source=(f'Game.CityPushOrder(Players[0]:GetCityByID(1174),{library["x"]},{ident},'
            f'{str(bool(y&1)).lower()},{str(bool(y&2)).lower()},{str(not bool(y&4)).lower()})')
        tail['library_source']=source+'  -- original CityView production_push answer (CL9 recipe)'
        def answer():
            core.execute('function CL14Library() '+source+' end')
            core.lua.lua_getfield(core.state,-10002,b'CL14Library')
            try:
                value=core.dll.civ5core_lua_choice_response(core.handle,core.state,-1)
                error=core.dll.civ5core_last_error().decode()
            finally:core.lua.lua_settop(core.state,0)
            assert value,error
            return json.loads(value)
        reply=step('CityView Library (choice response)',answer)
        assert reply['status']=='ok',reply
        # The answered choice resumes the suspended T128 end-turn operation (client m3ContinueTurn).
        reply=step('continuation after the choice',lambda:core.json('end_turn_interactive',90000))
        tail['continuation']={k:reply.get(k) for k in ('status','turn','phase','decision_kind','blocking_type')}
        for unit in (1002,1003,1758):
            legal=core.json('legal_commands')
            row=next(r for r in legal['commands'] if r['unit']==unit and r['type']=='fortify')
            reply=step(f'fortify {unit}',lambda:core.json('submit',row['request'].encode()))
            assert reply['status']=='ok',reply
        reply=step('End Turn',lambda:core.json('end_turn_interactive',90000))
        tail.update(final_turn=reply.get('turn'),final_status=reply.get('status'),final_kind=reply.get('decision_kind'),
            final_blocking=reply.get('blocking_type'),h130=reply.get('turn')==130)
        tail['status']='PASS' if tail['h130'] else 'FAIL'
    except Exception as error:
        tail.update(status='FAIL',error=str(error)[:1500])
    cl3.write(out/'r129.json',tail);print('R129',tail['status'],tail.get('final_turn'),tail.get('error','')[:300],flush=True)
    return tail


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    parser.add_argument('--spy-fixture',action='store_true')
    parser.add_argument('--scratch-fixture',action='store_true')
    parser.add_argument('--frames-only',action='store_true')
    parser.add_argument('--progress',action='store_true',help='CL16: TopPanel per-frame update inside AI-progress callbacks')
    parser.add_argument('--full',action='store_true',help='also the CL14 per-decision raw pairs/refusal matrix and replay')
    parser.add_argument('--last-selected',action='store_true',help='CL18 Q7: a last-selected unit as in the client session')
    parser.add_argument('--harness-busy',action='store_true',help='CL20 baseline: keep the harness IsGameCoreBusy (constant false)')
    parser.add_argument('--chains',action='store_true',help='CL21 item 4: load the C5o chain contexts outside M3 (census listeners)')
    parser.add_argument('--m4',type=int,default=0,help='CL20: M4 turns after H130 (10 = T130..T140), then save and fresh-process reload')
    parser.add_argument('--resume',type=Path,help='CL31 item 2: a private save (c5rt) loaded as the client does (civ5core_load_private), the client contexts, then M4 for --m4 turns, save and fresh-process reload')
    parser.add_argument('--resume-mods',type=Path,help='the mods.json of the run that wrote the --resume save')
    parser.add_argument('--lab',choices=sorted(LABS),help='CL31 item 1: a lab copy of astra-cl0 T139 (LG1 map), the client contexts, then M4 for --m4 turns (no save)')
    args=parser.parse_args()
    if args.resume and not args.resume_mods:parser.error('--resume requires --resume-mods')
    configure()
    os.environ.update(CIV5_CL10_READ_LAB='1',CIV5_CL12_READ_LAB='1',CIV5_STATE_DUMP='1')
    for key in ('CIV5_CL7_LAB_CASE','CIV5_CL5_LAB_CASE','CIV5_CL9_LAB_CASE','CIV5_R12_LAB_SCRIPT','CIV5_R12_LAB_CASE','CIV5_CL31_LAB'):os.environ.pop(key,None)
    if args.frames_only:os.environ['CIV5_CL12_RESUME_LAB']='1'
    out=(WORK/args.name).resolve();out.mkdir();cl3.WORK=WORK/'inputs'
    save=(WORK/'inputs'/cl3.SAVE).resolve()
    if args.lab:
        save=(WORK/'inputs'/LAB_SAVE.name).resolve()
        if not save.exists():copy(LAB_SAVE,save,[])
        os.environ.update(LABS[args.lab],CIV5_CL31_LAB='1')
        if 'CIV5_R12_LAB_CASE' in LABS[args.lab]:os.environ['CIV5_R12_LAB_SCRIPT']=str(ROOT/'host/fixtures/cl31_popup_labs.lua')
    mods=out/'mods.json'
    if args.resume:
        # CL31: the save, its metadata and journals copied by hash into this run's inputs (the source run stays read only).
        source=args.resume.resolve();target=(WORK/'inputs'/(source.parent.parent.name+'-'+source.stem)).resolve();receipts=[]
        for path in [source,source.with_name(source.name+'.metadata')]+sorted(source.with_name(source.name+'.journals').glob('*')):
            copied=target/path.relative_to(source.parent)
            if copied.exists():
                original,actual=cl3.info(path),cl3.info(copied)
                assert (original['sha256'],original['bytes'])==(actual['sha256'],actual['bytes']),('resume copy differs',path,copied)
                receipts.append(dict(source_before=original,source_after=cl3.info(path),copy=actual,reused=True))
            else:copy(path,copied,receipts)
        save=target/source.name;copy(args.resume_mods,mods,receipts)
    else:cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),started=time.time(),spy_fixture=args.spy_fixture,
        scratch_fixture=args.scratch_fixture,frames_only=args.frames_only,decisions=[],
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5core64.dll','CvGameCore_Expansion2.dll','civ5host64.exe','r1_lua.dll')])
    if args.resume:report['resume_copy_receipts']=receipts
    report['tutorial_settings_copy']=[]
    copy(ROOT/'host/work/historical/r12/tutorial-02/UserSettings.ini',out/'UserSettings.ini',report['tutorial_settings_copy'])
    core=Probe(BUNDLE.resolve(),out);core.mandatory=True;core.cl18_last_selected=args.last_selected;report['last_selected']=args.last_selected
    core.cl20_core_busy=not args.harness_busy;report['cl20_core_busy']=core.cl20_core_busy
    core.cl21_chains=args.chains;report['cl21_chains_enabled']=args.chains
    import r129 as cl15
    keys=cl15.LUA_CFUNCTION(lambda L:(core.lua.lua_pushboolean(L,0),1)[1]);report['key_state']='UI.AltKeyDown/ShiftKeyDown/CtrlKeyDown: C functions reading an unmodified click (false), as the client snapshot'
    # CL24: the exe's portrait read returns the unit's own portrait (Units.PortraitIndex/IconAtlas); CL18's empty atlas made
    # VPUI_core IconHookupOrDefault index a nil atlas once TechButtonInclude builds unit buttons (TechTree init, state24-03).
    import sqlite3
    portraits={i:(n,a.encode()) for i,n,a in sqlite3.connect((WORK/'inputs/modded.db').as_uri()+'?mode=ro',uri=True).execute(
        'SELECT ID,PortraitIndex,IconAtlas FROM Units') if a}
    cl3.signature(core.lua,'lua_tointeger',c.c_ssize_t,[c.c_void_p,c.c_int])
    def portrait_icon(L):
        index,atlas=portraits.get(int(core.lua.lua_tointeger(L,1)),(0,b''))
        core.lua.lua_pushinteger(L,index);core.lua.lua_pushstring(L,atlas);return 2
    portrait=cl15.LUA_CFUNCTION(portrait_icon)
    install_choices=core.dll.civ5core_lua_install_choices
    def keyed_install(handle,state):
        for name,result,args_ in [('lua_pushcclosure',None,[c.c_void_p,c.c_void_p,c.c_int]),('lua_setfield',None,[c.c_void_p,c.c_int,c.c_char_p]),('lua_getfield',None,[c.c_void_p,c.c_int,c.c_char_p]),('lua_pushboolean',None,[c.c_void_p,c.c_int]),('lua_pushinteger',None,[c.c_void_p,c.c_ssize_t]),('lua_pushstring',None,[c.c_void_p,c.c_char_p])]:cl3.signature(core.lua,name,result,args_)
        core.lua.lua_getfield(state,-10002,b'UI')
        for key in (b'AltKeyDown',b'ShiftKeyDown',b'CtrlKeyDown'):core.lua.lua_pushcclosure(state,c.cast(keys,c.c_void_p),0);core.lua.lua_setfield(state,-2,key)
        # Client-provided presentation read (portrait index/atlas); the probe returns an empty portrait.
        core.lua.lua_pushcclosure(state,c.cast(portrait,c.c_void_p),0);core.lua.lua_setfield(state,-2,b'GetUnitPortraitIcon');core.lua.lua_pushcclosure(state,c.cast(portrait,c.c_void_p),0);core.lua.lua_setfield(state,-2,b'GetUnitFlagIcon')  # CL18: UnitPanel portrait/flag (client presentation)
        core.lua.lua_settop(state,-2);return install_choices(handle,state)
    core.dll.civ5core_lua_install_choices=keyed_install  # the unchanged client installs the CL9 choice surface too
    cl3.signature(core.dll,'civ5core_lua_choice_response',c.c_char_p,[c.c_uint64,c.c_void_p,c.c_int])
    cl3.signature(core.dll,'civ5core_set_tutorial_settings',c.c_int,[c.c_uint64,c.c_char_p])
    original_load=core.dll.civ5core_load_save
    if args.resume:cl3.signature(core.dll,'civ5core_load_private',c.c_int,[c.c_uint64,c.c_char_p,c.c_char_p])
    def configured_load(handle,path):
        core.checked(core.dll.civ5core_set_tutorial_settings(handle,cl3.encoded(out/'UserSettings.ini')))
        if args.resume:return core.dll.civ5core_load_private(handle,cl3.encoded(save.parent),path)  # the C7d fresh load (reload20)
        return original_load(handle,path)
    core.dll.civ5core_load_save=configured_load
    cl3.signature(core.dll,'civ5core_cl10_probe_snapshot',c.c_int,[c.c_uint64,c.c_char_p])
    def snapshot(label):
        disk_wait('CL13 snapshot '+label,out/'disk-gates.jsonl')
        core.checked(core.dll.civ5core_cl10_probe_snapshot(core.handle,label.encode()))
        return out/'core'/('state_cl10_'+label+'.bin')
    try:
        report['load']=core.open(out/'core',save,mods)
        if args.resume:
            # CL31: the loaded state before any client context runs (compare: the bare fresh reload, reload20.py).
            import m4;report['resume_loaded_state']=m4.state_hash(core,out,'cl31_resume_loaded',keep=True);print('CL31 loaded',report['resume_loaded_state'],flush=True)
        native=loaded_gamecore()
        if hasattr(native,'Civ5CL12ResumeRead'):
            cl3.signature(native,'Civ5CL12ResumeRead',c.c_char_p,[])
            report['resume_state']=json.loads(native.Civ5CL12ResumeRead())
        if args.scratch_fixture:
            core.execute('CL5Deal:SetFromPlayer(0);CL5Deal:SetToPlayer(9);CL5Deal:AddGoldTrade(0,1);assert(CL5Deal:GetNumItems()==1)')
        if args.spy_fixture:core.execute('Players[0]:EspionageCreateSpy()')
        report['idle_spies']=core.execute('return Players[0]:GetEspionageSpies()',1)[0]
        report['outer']=next(a['request'] for a in core.json('legal_commands')['commands'] if a['type']=='end_turn')
        report['original_sources']=original_calls(core,True)
        core.execute('function CL8Receive() UIManager.current=ContextPtr end')
        cl15.prepare(core,report,out)
        if args.progress:
            # CL16: the original TopPanel per-frame update (ContextPtr:SetUpdate, TopPanel.lua:3142) runs in every
            # frame, AI turns included. Each progress callback ticks it once; the first three also run a census.
            core.execute('''CL16Progress={calls=0,rows={}}
            function CL16ProgressCallback(json)
                CL16Progress.calls=CL16Progress.calls+1
                if CL16Progress.calls>6 then return end
                local census=CL16Progress.calls>3
                local mark=#CL15Trace
                pcall(Events.SerialEventGameDataDirty)
                CL15Enumerate=census
                local u=rawget(CL16Env_TopPanel.ContextPtr,"__update");local ok,err=pcall(u)
                CL15Enumerate=false
                local refused,names={},{}
                for i=mark+1,#CL15Trace do local t=CL15Trace[i];names[#names+1]=t.name;if not t.ok then refused[#refused+1]=t.name..': '..tostring(t.error) end end
                CL16Progress.rows[#CL16Progress.rows+1]={census=census,ok=ok,err=tostring(err),natives=#names,refused=refused}
            end''')
            cl3.signature(core.dll,'civ5core_lua_set_ai_progress',c.c_int,[c.c_uint64,c.c_void_p,c.c_int])
            core.lua.lua_getfield(core.state,-10002,b'CL16ProgressCallback')
            try:core.checked(core.dll.civ5core_lua_set_ai_progress(core.handle,core.state,-1))
            finally:core.lua.lua_settop(core.state,0)
        # CL20 (a): the client's AI-progress frame (C5o Q4/Q10): the first frame of an end turn routes ActivePlayerTurnEnd
        # (NotificationPanel.lua:1882 arms UpdateCivListNow), every frame ticks NotificationPanel's update, which reads
        # IsGameCoreBusy at 1394. Natives and refusals of the update tick are counted per frame.
        core.execute(PROGRESS)
        cl3.signature(core.dll,'civ5core_lua_set_ai_progress',c.c_int,[c.c_uint64,c.c_void_p,c.c_int])
        core.lua.lua_getfield(core.state,-10002,b'CL20ProgressCallback')
        try:core.checked(core.dll.civ5core_lua_set_ai_progress(core.handle,core.state,-1))
        finally:core.lua.lua_settop(core.state,0)
        def route_turn_end():
            core.execute('CL20RouteTurnEnd=true');core.cl20_skip_turn_end=getattr(core,'cl20_skip_turn_end',0)+1
        core.cl20_route_turn_end=route_turn_end;route_turn_end()
        report['cl20_progress']=[]
        def progress_segment(label):
            value=core.execute('local p=CL20Progress;CL20Progress={calls=0,rows={},update_ticks=0,update_refusals=0,busy_true=0};return p',1)[0]
            value['label']=label;report['cl20_progress'].append(value);print('CL20 progress',label,{k:value.get(k) for k in ('calls','busy_true','update_ticks','update_refusals')},flush=True)
        core.cl20_progress_segment=progress_segment
        if args.resume or args.lab:
            # CL31: as R129 sets it on the T128 path (r129.py CL16): the client's DequeuePopup runs the context's hide handler
            # (the probe's earlier stub asserted a queued context; TechTree's CloseTechTree dequeues one never queued here).
            core.execute('''CL16Dequeued={}
            function UIManager:DequeuePopup(ctx) CL16Dequeued[#CL16Dequeued+1]=ctx:GetID();if CL31PopupVisibility(ctx,true) then return end;local h=rawget(ctx,'__showhide');if h then h(true,false) end end''')
        if args.resume:
            # CL31 item 2: the long game continued from the loaded save (idle at its turn) on the client path.
            import m4
            report['resume']=dict(save=cl3.info(save),source=str(args.resume),turn=core.json('observe').get('turn'))
            core.cl20_last_reply=dict(status='ok',turn=report['resume']['turn'])
            report['m4']=m4.run(core,out,report,args.m4)
            report['status']='PASS' if report['m4'].get('status')=='PASS' else 'FAIL'
            return
        if args.lab:
            # CL31 item 1: the lab's own step (a legal command of the case), then the M4 loop from idle T139 (census from T139).
            import m4
            report['lab']=dict(case=args.lab,environment=LABS[args.lab],fixture=cl3.info(ROOT/'host/fixtures/cl31_popup_labs.lua'),input=cl3.info(save))
            legal=core.json('legal_commands');report['lab']['offered']=sorted({a['type'] for a in legal['commands']})
            step=LAB_STEPS.get(args.lab)
            if step:
                action=next((a for a in legal['commands'] if a['type']==step[0] and (step[1] is None or a.get('symbol')==step[1])),None)
                report['lab']['step']=action and action['request']
                assert action,'lab step %s not offered' % (step,)
                report['lab']['step_reply']=core.json('submit',action['request'].encode())
                report['lab']['after_step']=core.json('observe').get('mandatory')
            core.cl20_last_reply=dict(status='ok',turn=139)
            report['m4']=m4.run(core,out,report,args.m4 or 1)
            report['status']='PASS' if report['m4'].get('status')=='PASS' else 'FAIL'
            return
        reply=core.json('end_turn_interactive',90000)
        for speaker,state in ((9,12),(16,4)):
            assert reply['status']=='pending_decision' and reply['legal']['diplomacy']['from']==speaker,reply
            assert reply['legal']['diplomacy']['state']==state,reply
            row=dict(speaker=speaker,state=state,pending=reply,reads=[]);report['decisions'].append(row)
            row['turn_callbacks']=[]
            while True:
                batch=core.json('drain_events')
                if not batch:break
                row['turn_callbacks'] += [e for e in batch if e.get('name') in
                    ('ui.PublishActivePlayerTurnEnd','ui.PublishActivePlayerTurnStart','ui.PublishEndTurnDirty','ui.PublishPlayerTurnStatus')]
            assert core.dispatch()==1
            ops=core.json('pending_lua_operations');report['operations']=ops
            assert set(ops['callback_reads'])==set(['Player.GetOpinionTable','Player.GetEspionageSpies','UI.IsAIRequestingConcessions',
                'Game.GetTutorialLevel','Game.IsStaticTutorialActive','Game.IsPaused']+cl3.read(CL12/'civ-list-reads.json'))
            allowed=dict(ops,reads=ops['reads']+ops['cache_reads']+ops['callback_reads']+(['Deal.ClearItems'] if state==12 else ['Deal.SetFromPlayer','Deal.SetToPlayer']))
            # The CL9 choice answers (installed like the client does) refuse through their own path here.
            choice=('Game.CityPushOrder','Player.DoEventChoice','City.DoCityEventChoice')
            row['choice_answer_refusals']=core.execute('local r={};for _,e in ipairs({Game.CityPushOrder,LuaTypes.Player.DoEventChoice,LuaTypes.City.DoCityEventChoice}) do local ok,err=pcall(e);assert(not ok);r[#r+1]=err end;return r',1)[0]
            row['unlisted_refusals']=native_refusals(core,dict(allowed,reads=allowed['reads']+list(choice)))
            row['argument_refusals']=core.execute('''local result={};for _,f in ipairs({
                function() return Players[9]:GetEspionageSpies() end,
                function() return Players[0]:GetEspionageSpies(0) end,
                function() return UI.HasMadeProposal(9) end,
                function() return UI.IsAIRequestingConcessions(0) end,
                function() return UI.GetScratchDeal():SetFromPlayer(9) end,
                function() return UI.GetScratchDeal():SetToPlayer(0) end,
                function() return LuaTypes.Deal.ClearItems({}) end}) do
                local ok,err=pcall(f);assert(not ok);result[#result+1]=err end;return result''',1)[0]
            readings=([('clear',CLEAR)] if state==12 else [('parties',
                'local deal=UI.GetScratchDeal();deal:SetFromPlayer(0);deal:SetToPlayer(16);return tostring(deal:GetFromPlayer())..\':\'..tostring(deal:GetToPlayer())')])+[
                ('spies',SPIES),('civlist',(CL12/'civ_list.lua').read_text()),
                ('proposal','return tostring(UI.HasMadeProposal(0))'),
                ('concessions','return tostring(UI.IsAIRequestingConcessions())'),
                ('tutorial',"return tostring(Game.GetTutorialLevel())..':'..tostring(Game.IsStaticTutorialActive())..':'..tostring(Game.IsPaused())")]
            if args.spy_fixture:readings=[('spies',SPIES)]
            for operation,script in (readings if args.full else []):
                label=f'cl12_p{speaker}_{operation}';before=snapshot(label+'_before')
                value=core.execute(script,1)[0];after=snapshot(label+'_after')
                reading=dict(operation=operation,value=value,**difference(before,after,out/(label+'-diff.json')))
                row['reads'].append(reading);assert reading['changed_bytes']==0,reading
                if operation=='clear' and args.scratch_fixture:assert value=='1:0',value
                if operation=='parties':assert value=='0:16',value
            row['spies']=core.execute('return Players[0]:GetEspionageSpies()',1)[0]
            if args.spy_fixture:assert row['spies'],'marked spy fixture did not produce a spy'
            if state==4:
                core.execute('''g_bPVPTrade=false;g_bTradeReview=false;g_Deal=CL5Deal;g_iThem=16;g_iUs=0
                    g_bAIMakingOffer=true;g_iDiploUIState=4;g_iConcessionsPreviousDiploUIState=-1;g_bMessageFromDiploAI=true''')
            # CL13: the reads reached inside the answer transaction (UIManager:DequeuePopup ->
            # LeaderHeadRoot/NotificationPanel UpdateCivListNow, TradeLogic TryDismissTutorial).
            core.execute('CL14DealReads=function() '+DEALREADS+' end;CL14Dump=function() '+DUMP+' end')
            row['scratch_before']=core.execute('return CL14Dump()',1)[0]
            row['deal_reads_uncleared']=core.execute('return CL14DealReads()',1)[0]
            core.execute('CL13Spies=function() '+SPIES+' end;CL13CivList=function() '+(CL12/'civ_list.lua').read_text()+' end;'
                +'''function CL13Chain() CL14DealValues='''+('nil' if state==12 else 'CL14DealReads()')+''';CL13Values={CL13Spies(),CL13CivList(),tostring(UI.HasMadeProposal(0)),
                    tostring(UI.IsAIRequestingConcessions()),tostring(Game.GetTutorialLevel())..':'..tostring(Game.IsStaticTutorialActive())..':'..tostring(Game.IsPaused())} end
                function CL13ReadsOnly() '''+('' if state==12 else 'CL5Deal:ClearItems();Players[16]:DoTradeScreenClosed(true);')+''' CL13Values=nil;CL13Chain()
                    -- A refused mutation invalidates the transaction: measured reads, no submitted answer.
                    pcall(function() Players[0]:ChangeGold(1) end) end''')
            label=f'cl14_p{speaker}_response';before=snapshot(label+'_before') if args.full else None
            ok,error=core.respond('CL13ReadsOnly');after=snapshot(label+'_after') if args.full else None
            values=core.execute('return CL13Values',1)[0]
            deal_values=core.execute('return CL14DealValues',1)[0]
            idle=core.execute('CL13Chain();return CL13Values',1)[0]
            restored=core.execute('return CL14Dump()',1)[0]
            row['response_reads']=dict(response_refused_without_answer=not ok,error=error,values_equal_outside_response=values==idle,
                after_staged_clear=state==4,values=values,deal_reads_cleared=deal_values,scratch_after=restored,
                scratch_restored=restored==row['scratch_before'],**(difference(before,after,out/(label+'-diff.json')) if args.full else dict(changed_bytes=0,pair='NOT RUN (quick)')))
            if before:before.unlink();after.unlink()
            assert not ok and values and values==idle and row['response_reads']['changed_bytes']==0,row['response_reads']
            assert restored==row['scratch_before'],(restored,row['scratch_before'])
            if state==4:
                assert deal_values.startswith('items=0|') and deal_values.endswith('next=nil'),deal_values
                row['response_reads']['deal_reads_equal_uncleared']=deal_values.split('|')[1:-2]==row['deal_reads_uncleared'].split('|')[1:-2]
                row['response_reads']['bully_equal_uncleared']=deal_values.split('|')[-2]==row['deal_reads_uncleared'].split('|')[-2]
            row['atomic_ui_refusals']=[]
            request_log=out/'core/core_requests.jsonl'
            requests=request_log.read_bytes() if request_log.exists() else b''
            items=core.execute('return CL14Dump()',1)
            # CL14: after the eager clear, Deal mutations, a second clear, cache reads, a wrong-speaker
            # or duplicate close stay refused; each is atomic (raw pair, request log, scratch restored).
            for call in () if not args.full else ('UI.HasMadeProposal(9)','UI.IsAIRequestingConcessions(0)','Players[0]:ChangeGold(1)')+(() if state==12 else (
                    'CL5Deal:AddGoldTrade(0,1)','CL5Deal:ClearItems()','Players[0]:GetTotalValueToMe(CL5Deal)',
                    'Players[9]:DoTradeScreenClosed(true)','Players[16]:DoTradeScreenClosed(true)','UI.RequestLeaveLeader();UI.RequestLeaveLeader()')):
                answer='UI.RequestLeaveLeader()' if state==12 else 'Players[16]:DoTradeScreenClosed(true)'
                clear='' if state==12 else 'CL5Deal:ClearItems();'
                core.execute('function CL13InvalidResponse() '+clear+'pcall(function() '+call+' end);'+answer+' end')
                label=f'cl14_p{speaker}_refusal{len(row["atomic_ui_refusals"])}';before=snapshot(label+'_before')
                ok,error=core.respond('CL13InvalidResponse');after=snapshot(label+'_after');assert not ok and error,call
                assert (request_log.read_bytes() if request_log.exists() else b'')==requests
                assert core.execute('return CL14Dump()',1)==items
                pair=difference(before,after,out/(label+'-diff.json'));assert pair['changed_bytes']==0,(call,pair)
                row['atomic_ui_refusals'].append(dict(call=call,error=error,request_unchanged=True,scratch_unchanged=True,**pair))
                before.unlink();after.unlink()
            sequence=core.json('legal_commands')['next_sequence']
            # The client's DequeuePopup synchronously runs the hide/show handlers (CL12 trace).
            core.execute('''if not CL13Dequeue then CL13Dequeue=UIManager.DequeuePopup
                function UIManager:DequeuePopup(context) CL13Dequeue(self,context);CL13Values=nil;CL13Chain() end end''')
            if state==12:
                # C5e: state 12 is answered by VP DiscussionDialog's BackButton (OnBack), installed body.
                text=DISCUSSION.read_bytes().decode('latin-1');start=text.index('function OnBack(bForce)')
                body=text[start:text.index('Controls.BackButton:RegisterCallback',start)]
                row['discussion_source']=dict(cl3.info(DISCUSSION),body=body)
                core.execute('Controls=Controls or {};Controls.LeaderPanel={SetHide=function() end};g_bCanGoBack=true\n'
                    +body.replace('function OnBack(bForce)','function CL13DiscussionBack(bForce)',1))
            ok,error=core.respond('CL13DiscussionBack' if state==12 else 'OnBack')
            assert ok,error
            row['answer_chain_values']=core.execute('return CL13Values',1)[0]
            assert row['answer_chain_values'],'nested chain did not run inside the answer'
            row['answer_deal_reads']=core.execute('return CL14DealValues',1)[0]
            if state==4:assert row['answer_deal_reads']==row['response_reads']['deal_reads_cleared'],row['answer_deal_reads']
            row['answer_request']=json.loads((out/'core/core_requests.jsonl').read_text().splitlines()[-1])['request']
            assert row['answer_request']==f'1 {sequence} 128 diplomacy 0 -1 diplomacy_choice {speaker} 0 -'
            reply=core.json('end_turn_interactive',90000)
        report['final']=reply
        if args.progress:report['cl16_progress']=core.execute('return CL16Progress',1)[0];print('CL16 progress',json.dumps(report['cl16_progress'])[:3000],flush=True)
        assert reply['turn']==129 and reply['status']=='pending_decision' and reply['decision_kind']=='mandatory_choice',envelope(reply)
        progress_segment('T128->T129')
        import r129 as cl15
        cl15.run(core,out,report)
        progress_segment('T129->T130')
        if args.m4 and report['r129'].get('h130'):
            import m4
            report['m4']=m4.run(core,out,report,args.m4)
        if args.chains:report['cl21_chains']=core.execute('return CL21Chains',1)[0]
        if args.full:core.close();report['replay']=replay(out,save,mods,report)
        report['status']='PASS' if report['r129']['status'].endswith('PASS') and (not args.m4 or report['m4'].get('status')=='PASS') else 'FAIL'
    except Exception as error:
        report.update(status='FAIL',error=str(error)[:2000]);raise
    finally:
        core.close()
        if (report.get('m4') or {}).get('status') == 'SAVED':
            import m4
            m4.finish_save(out, report['m4'])
            report['status'] = report['m4']['status']
        assert cl3.info(save)==report['input'];report['finished']=time.time();cl3.write(out/'run.json',report)
    print(report['status'],args.name)


if __name__=='__main__':main()
