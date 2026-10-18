"""CL15 R129 through the installed original Lua: the Rome production notification (NotificationPanel
GenericLeftClick -> UI.ActivateNotification), CityView's CHOOSEPRODUCTION popup handler
(UI.DoSelectCityAtPlot), CityView's refresh (the installed file, every native read traced), the Library
item (handleBuildOrder -> doCityPushOrder -> Game.CityPushOrder) inside civ5core_lua_pending_response,
the resume, then at idle T129 the installed UnitPanel/ActionInfoPanel bodies for Fortify x3 and End Turn.
Raw pairs around every admitted window operation; refusals are recorded, never hidden."""
import ctypes as c
import json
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


def prepare(core,report):
    """At idle after load (the client creates its contexts at startup): harness, GameInfo, CityView."""
    setup=dict(harness=cl3.info(Path(__file__).with_name('harness.lua')),cityview_source=cl3.info(CITYVIEW))
    core.cl15_bridge=Bridge(core);core.execute(Path(__file__).with_name('harness.lua').read_text())
    includes_map=includes();setup['include_resolution_count']=len(includes_map)
    core.execute('CL15Includes={'+','.join(f'[{json.dumps(k)}]={json.dumps(v)}' for k,v in includes_map.items())+'}')
    setup['cityview_load']=core.execute('''CL15CityEnv=CL15Environment('CityView');CL15CityEnv.L=Locale.ConvertTextKey
        local ok,err=pcall(CL15LoadFile,'''+json.dumps(str(CITYVIEW))+''',CL15CityEnv)
        -- EUI defers the CityView body to SequenceGameInitComplete (fired once at startup).
        local ok2,err2=pcall(Events.SequenceGameInitComplete)
        return {ok=ok,err=tostring(err),init_ok=ok2,init_err=tostring(err2)}''',1)[0]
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
        ('notification_can_dismiss',c.c_int,[c.c_uint64,c.c_int]),('lua_push_notification',c.c_int,[c.c_uint64,c.c_void_p,c.c_int])]:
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
            Option1=info.get('bOption1'),Option2=info.get('bOption2'),Text=info.get('szText'))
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
        fire('cityview_enter_city_screen','local ok,err=pcall(Events.SerialEventEnterCityScreen);return {ok=ok,err=tostring(err)}')
        # SerialEventCityScreenDirty marks the view dirty; the context update tick runs UpdateCityViewNow.
        tick='local ok0,err0=pcall(Events.SerialEventCityScreenDirty);local u=rawget(CL15CityEnv.ContextPtr,"__update");local ok,err=pcall(u or error);'
        fire('cityview_refresh',tick+'return {ok=ok,err=tostring(err),dirty_ok=ok0,dirty_err=tostring(err0),ticked=u~=nil}')
        # Census pass: a refused read returns nil so every later read is reached (names only, not behaviour).
        census=fire('cityview_refresh_census','CL15Enumerate=true;'+tick+'CL15Enumerate=false;return {ok=ok,err=tostring(err),ticked=u~=nil}')
        tail['cityview_refused_names']=sorted({t['name'] for t in census['refused']})
        tail['missing_globals']=core.execute('return CL15MissingGlobals',1)[0];tail['missing_includes']=core.execute('return CL15MissingIncludes',1)[0]
        # 4. Library: the installed selection handler inside pending_response.
        library=core.execute("return GameInfo.Buildings.BUILDING_LIBRARY.ID",1)[0];tail['library_id']=library
        handlers=body(CITYVIEW,'local function doCityPushOrder(','local function HighlightHoveredBuildingBonuses')
        tail['library_source']=handlers
        core.execute('setfenv(1,CL15CityEnv)\ng_activePlayerID=0;g_activePlayer=Players[0]\n'+handlers
            +f'\nfunction CL15Library() local city=UI.GetHeadSelectedCity() or Players[0]:GetCityByID(1174);return handleBuildOrder(city,OrderTypes and OrderTypes.ORDER_CONSTRUCT or 1,{int(library)}) end\n_G.CL15Library=CL15Library')
        mark=core.execute('return #CL15Trace',1)[0]
        reply=respond('CL15Library');reply['natives']=trace_since(int(mark));tail['library_click']=reply
        print('R129 library',{k:reply[k] for k in ('returned','error','submitted')},flush=True)
        assert reply['returned']==1 and len(reply['submitted'])==1 and ' production_push ' in reply['submitted'][0],reply
        # 5. Resume the suspended operation; T129 idle.
        resumed=core.json('end_turn_interactive',90000)
        tail['continuation']={k:resumed.get(k) for k in ('status','turn','phase','decision_kind','blocking_type')}
        assert resumed['status']=='ok' and resumed['turn']==129,tail['continuation']
        tail['status']='CHOICE PASS'
        # 6. Goodbye on the leftover leader panel (LeaderHeadRoot OnClose) at idle T129: commands and bytes.
        close=body(LEADERROOT,'function OnClose()','Controls.BackButton:RegisterCallback')
        tail['goodbye_source']=dict(cl3.info(LEADERROOT),body=close)
        core.execute(close.replace('function OnClose()','function CL15Goodbye()',1))
        before=len(requests.read_text().splitlines())
        goodbye=pair('goodbye_idle',lambda:core.execute('local ok,err=pcall(CL15Goodbye);return {ok=ok,err=tostring(err)}',1)[0])
        goodbye['commands']=len(requests.read_text().splitlines())-before;tail['goodbye']=goodbye
        # 7. Idle T129: the original UnitPanel/ActionInfoPanel predicates (Game.CanHandleAction(MISSION_FORTIFY),
        # Game.CanDoControl(CONTROL_ENDTURN)) and one command per action, as the client maps HandleAction/DoControl.
        fortify=core.execute("for id,a in pairs(GameInfoActions) do if a.Type=='MISSION_FORTIFY' then return id end end",1)[0]
        tail['fortify_action']=fortify;tail['idle']=[]
        cl3.signature(core.dll,'civ5core_ui_select_unit',c.c_int,[c.c_uint64,c.c_int,c.c_int])
        for unit in (1002,1003,1758):
            core.checked(core.dll.civ5core_ui_select_unit(core.handle,0,unit))
            can=core.execute(f'return {{head=UI.GetHeadSelectedUnit():GetID(),can=Game.CanHandleAction({int(fortify)},nil,false)}}',1)[0]
            row=next(r for r in core.json('legal_commands')['commands'] if r['unit']==unit and r['type']=='fortify')
            reply=core.json('submit',row['request'].encode())
            tail['idle'].append(dict(unit=unit,predicate=can,request=row['request'],status=reply['status']))
            assert reply['status']=='ok' and can['can'],tail['idle'][-1]
        control=core.execute('return {id=GameInfoTypes.CONTROL_ENDTURN,can=Game.CanDoControl(GameInfoTypes.CONTROL_ENDTURN)}',1)[0]
        final=core.json('end_turn_interactive',90000)
        tail['end_turn']=dict(predicate=control,turn=final.get('turn'),status=final.get('status'),kind=final.get('decision_kind'),blocking=final.get('blocking_type'))
        tail['h130']=final.get('turn')==130;tail['status']='PASS' if tail['h130'] else 'FAIL'
    except Exception as error:
        tail.update(status='FAIL',error=str(error)[:1500])
    cl3.write(out/'r129.json',tail);print('R129',tail['status'],tail.get('error','')[:400],flush=True)
    return tail
