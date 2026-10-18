"""Original choice call sites on explicitly marked owner copies; serialized native slot."""
import argparse
import ctypes as c
import json
import os
import sqlite3
import time
from pathlib import Path
from common import ROOT, WORK, BUNDLE, cl3, configure, memory_gate
from host.cl8_probe.pending import Client as PendingClient
from host.cl5_probe.interactive import envelope

GAME=Path("Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V")
MODS=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS"


def source_call(expression, suffix=None, occurrence=0):
    corpus=cl3.read(ROOT/'client/spec/c7c-calls-choice.json')['calls']
    rows=[r for r in corpus if r['expression']==expression and (not suffix or r['source'].endswith(suffix))]
    row=rows[occurrence]
    source=(MODS/row['source'][5:]) if row['source'].startswith('mods/') else GAME/row['source'][5:]
    raw=source.read_bytes().replace(b'\r\r\n',b'\n').replace(b'\r\n',b'\n').replace(b'\r',b'\n')
    text=raw.decode('utf-8-sig');tail='\n'.join(text.splitlines()[row['line']-1:])
    start=tail.index(expression);pos=tail.index('(',start);depth=1;end=pos+1
    while depth:
        depth+=(tail[end]=='(')-(tail[end]==')');end+=1
    call=tail[start:end]
    return call,dict(source=cl3.info(source),line=row['line'],call=call)


def full_answer_handler(action,setup,proof,db,case):
    """Execute the retained original body with an explicit recording client UI boundary."""
    raw=Path(proof['source']['path']).read_bytes().replace(b'\r\r\n',b'\n').replace(b'\r\n',b'\n').replace(b'\r',b'\n')
    text=raw.decode('utf-8-sig');kind=action['type'];body=None;invoke='';extra=''
    def part(start,stop):
        at=text.index(start);return text[at:text.index(stop,at)]
    # These controls are client-owned state, not native providers. Unknown methods fail.
    ui='''CL9AnswerUI={audio={},dirty={},hidden={}}
      local function control(name) return {SetHide=function(self,v)
        assert(type(v)=='boolean'); CL9AnswerUI.hidden[name]=v end} end
      Controls={PolicyConfirm=control('PolicyConfirm'),BGBlock=control('BGBlock'),
        TenetConfirm=control('TenetConfirm'),ChooseTenet=control('ChooseTenet'),ChooseConfirm=control('ChooseConfirm')}
      Events={AudioPlay2DSound=function(name) assert(type(name)=='string');table.insert(CL9AnswerUI.audio,name) end,
        SpecificCityInfoDirty=function(p,c,k) table.insert(CL9AnswerUI.dirty,{p,c,k}) end}
      Hide=function(control) control:SetHide(true) end
      Close=function() CL9AnswerUI.closed=(CL9AnswerUI.closed or 0)+1 end
      OnClose=Close;CloseTechTree=Close
    '''
    if kind=='research_choice':
        body=part('local function TechSelected(', 'local function TechPedia(')
        extra='GameInfo=GameInfo or {};GameInfo.Technologies={[techID]={ID=techID}};'
        extra+='g_stealingTechTargetPlayer=g_stealingTechTargetPlayerID>=0 and Players[g_stealingTechTargetPlayerID] or nil;'
        extra+='g_EspionageViewMode=false;g_isAutoClose=true;g_popupInfoType=ButtonPopupTypes.BUTTONPOPUP_CHOOSETECH;'
        extra+='UIManager={GetShift=function() return shift end};'
        invoke='TechSelected(techID)'
    elif kind in ('policy','policy_branch'):
        name='OnTenetConfirmYes' if case=='tenet' else 'OnYes'
        stop='Controls.TenetConfirmYes:RegisterCallback' if case=='tenet' else 'Controls.Yes:RegisterCallback'
        body=part('function '+name+'(',stop);invoke=name+'()'
    elif kind=='ideology_choice':
        body=part('function OnConfirmYes(', 'Controls.ConfirmYes:RegisterCallback');invoke='OnConfirmYes()'
    elif kind in ('pantheon','reformation','religion_found','religion_enhance'):
        start='Controls.Yes:RegisterCallback(Mouse.eLClick, function ()'
        at=text.index(start);end=text.index('\nend);',at)+len('\nend);')
        body=text[at:end];extra='Mouse={eLClick=1};Controls.Yes={RegisterCallback=function(self,k,f) assert(k==1);CL9Confirm=f end};'
        invoke='CL9Confirm()'
        if kind in ('religion_found','religion_enhance'):
            desc=db.execute('SELECT Description FROM Religions WHERE ID=?',(action['unit'],)).fetchone()[0]
            extra+='GameInfo=GameInfo or {};GameInfo.Religions={['+str(action['unit'])+']={Description='+json.dumps(desc)+'}};'
            extra+='L=Locale.ConvertTextKey;g_strCurrentReligionName=L('+json.dumps(desc)+');g_bFoundingReligion='+str(kind=='religion_found').lower()+';'
    elif kind in ('event_choice','city_event_choice'):
        key='EventChoices' if kind=='event_choice' else 'CityEventChoices'
        body=part('CommitItems["'+key+'"] = function(', 'function DisplayPopup(')
        row=db.execute('SELECT Type,EventChoiceAudio FROM '+key+' WHERE ID=?',(action['y'],)).fetchone()
        extra='CommitItems={};GameInfo=GameInfo or {};GameInfo.'+key+'={['+json.dumps(row[0])+']={ID='+str(action['y'])
        if row[1] is not None:extra+=',EventChoiceAudio='+json.dumps(row[1])
        extra+='}};'
        invoke='CommitItems["'+key+'"]({{'+json.dumps(row[0])+'}},0'+(','+str(action['unit']) if kind=='city_event_choice' else '')+')'
    elif kind=='production_push':
        body=part('local function doCityPushOrder(', 'local function canCityFulfillOrder(')
        extra='cityOwnerID=0;';invoke='doCityPushOrder(city,orderID,itemID,bAlt,bShift,bCtrl)'
    if body is None:return None
    proof['handler_body']=body
    proof['scope']='Original complete answer handler body; selected registry rows are from the shared DB. Client controls/audio/close are recorded; popup population and rendering are not claimed.'
    return ui+setup+extra+body+'\n'+invoke,proof


def original_answer(action,db,case=None):
    kind=action['type'];x,y,entity=action['x'],action['y'],action['unit'];symbol=action['symbol']
    def ident(table):return db.execute('SELECT ID FROM '+table+' WHERE Type=?',(symbol,)).fetchone()[0]
    setup='';suffix=None;occurrence=0
    if kind=='research_choice':
        expression='Network_SendResearch';occurrence=0 if y>=0 else 1
        setup=f'Network_SendResearch=Network.SendResearch; techID={ident("Technologies")}; g_stealingTechTargetPlayerID={y}; shift={str(bool(entity)).lower()}; g_activePlayer=Players[0];'
    elif kind in ('policy','policy_branch'):
        expression='Network.SendUpdatePolicies';suffix='SocialPolicyPopup.lua'
        setup=f'm_gPolicyID={ident("Policies" if kind=="policy" else "PolicyBranchTypes")}; m_gAdoptingPolicy={str(kind=="policy").lower()};'
        if case=='tenet':occurrence=1;setup=f'g_SelectedTenet={ident("Policies")};'
    elif kind=='ideology_choice':
        expression='Network.SendIdeologyChoice';setup=f'g_iChoice={ident("PolicyBranchTypes")};'
    elif kind=='ideology_switch':expression='Network.SendChangeIdeology'
    elif kind in ('pantheon','reformation'):
        expression='Network.SendFoundPantheon';setup=f'g_eBelief={ident("Beliefs")};'
    elif kind in ('religion_found','religion_enhance'):
        expression='Network.SendFoundReligion' if kind=='religion_found' else 'Network.SendEnhanceReligion'
        b=symbol.split('@')[0].split(':')
        setup=f'ePlayer=0;pPlayer=Players[0];BeliefTypes=BeliefTypes or {{NO_BELIEF=-1}};g_eCurrentReligion={entity};strCustomName=nil;g_popupInfo={{Data1={x},Data2={y}}};'
        setup+='BeliefSlots={FOUNDER=1,FOLLOWER1=2,PANTHEON=3,BONUS=4,FOLLOWER2=1,ENHANCER=2};g_tSelectedBeliefs={'+','.join(b)+'};'
    elif kind in ('great_person_choice','faith_great_person_choice'):
        expression='Network.SendGreatPersonChoice' if kind=='great_person_choice' else 'Network.SendFaithGreatPersonChoice'
        setup=f'playerID=0;unit={{ID={ident("Units")}}};'
    elif kind=='event_choice':
        expression='activePlayer:DoEventChoice';setup=f'activePlayer=Players[0];eventChoice={{ID={y}}};m_PopupInfo={{Data2={x}}};'
    elif kind=='city_event_choice':
        expression='city:DoCityEventChoice';setup=f'city=Players[0]:GetCityByID({entity});eventChoice={{ID={y}}};'
    elif kind=='production_push':
        expression='Game.CityPushOrder';setup=f'city=Players[0]:GetCityByID({entity});orderID={x};itemID={ident(("Units","Buildings","Projects","Processes")[x])};bAlt={str(bool(y&1)).lower()};bShift={str(bool(y&2)).lower()};bCtrl={str(not bool(y&4)).lower()};'
    elif kind.startswith('league_'):
        setup=f'controller={{LeagueId={entity if entity>=0 else 0},ActivePlayerId=0,VotesAvailable={y}}};entry={{ResolutionId={x}}};votes={y};choice={symbol if symbol!="-" else y};proposal={{Type={x},Id={x}}};'
        expression={'league_enact':'Network.SendLeagueProposeEnact','league_repeal':'Network.SendLeagueProposeRepeal',
            'league_vote_enact':'Network.SendLeagueVoteEnact','league_vote_repeal':'Network.SendLeagueVoteRepeal',
            'league_vote_abstain':'Network.SendLeagueVoteAbstain'}[kind]
    else:raise ValueError('No original answer: '+kind)
    call,proof=source_call(expression,suffix,occurrence)
    if kind in ('great_person_choice','faith_great_person_choice'):
        text=Path(proof['source']['path']).read_text(encoding='utf-8-sig')
        start=text.index('CommitItems["GreatPeople"] = function(')
        body=text[start:text.index('function DisplayPopup(',start)]
        setup='CommitItems={};GameInfo=GameInfo or {};GameInfo.Units={['+json.dumps(symbol)+']={ID='+str(ident('Units'))+'}};'
        proof['handler_body']=body
        proof['client_registry']='Selected unit row from the same gameplay DB; no engine result is simulated.'
        return setup+body+' CommitItems["GreatPeople"]({{'+json.dumps(symbol)+'}},0)',proof
    full=full_answer_handler(action,setup,proof,db,case)
    if full:return full
    return setup+call,proof


def action_for(case,legal,observation=None):
    kind={'research':'research_choice','research_free':'research_choice','research_steal':'research_choice',
        'tenet':'policy','ideology':'ideology_choice','great_person':'great_person_choice','faith_great_person':'faith_great_person_choice',
        'production':'production_push','league_proposal':'league_enact','league_proposal_repeal':'league_repeal',
        'league_vote':'league_vote_enact','league_repeal':'league_vote_repeal','league_abstain':'league_vote_abstain'}.get(case,case)
    candidates=[a for a in legal['commands'] if a['type']==kind]
    if case.startswith('research'):
        candidates=[a for a in candidates if a['unit']==0 and a['symbol']!='NO_TECH' and
            (a['x']>0 if case=='research_free' else a['y']>=0 if case=='research_steal' else a['x']==0 and a['y']==-1)]
    if case=='tenet':
        db=sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro',uri=True)
        try:tenets={r[0] for r in db.execute('SELECT Type FROM Policies WHERE Level>0')}
        finally:db.close()
        candidates=[a for a in candidates if a['symbol'] in tenets]
    if case=='production':candidates=[a for a in candidates if a['y']==4 and (observation is None or a['unit'] in observation['mandatory']['production'])]
    return candidates[0] if candidates else None


def refusal_inventory(client,operations,cl10=False):
    # CL18: the CL16/CL17 returned-choice window reads (civ5core_choice_lua_operations window_reads, additive).
    allowed={name:True for name in operations['reads']+operations['answers']+operations.get('window_reads',[])}
    if cl10:
        from host.cl8_probe.pending import cl10_cache_reads
        allowed.update({name:True for name in cl10_cache_reads(client.json('pending_lua_operations'))})
    code='local allowed={'+','.join('['+json.dumps(k)+']=true' for k in allowed)+'};'
    code+='''local refused={};local inventory={};
      local function scan(ns,t) for name,f in pairs(t) do
        if type(f)=='function' and name:sub(1,2)~='__' then
          local key=ns..'.'..name;inventory[key]=true
          if not allowed[key] then local ok,err=pcall(f)
            assert(not ok and err:find('operation refused during a mandatory human choice',1,true),key..': '..tostring(err))
            refused[#refused+1]=key end end end end
      for _,ns in ipairs({'Game','Map','Fractal'}) do scan(ns,_G[ns] or {}) end
      for ns,t in pairs(LuaTypes) do scan(ns,t) end
      local absent={};for key in pairs(allowed) do if not inventory[key] and not key:find('Network.',1,true) and not key:find('UI.',1,true) then absent[#absent+1]=key end end
      table.sort(refused);table.sort(absent);return refused,absent'''
    refused,absent=client.execute(code,2)
    assert len(refused)>1000
    return dict(status='PASS',count=len(refused),names=refused,unregistered_allowlist_entries=absent)


class Client(PendingClient):
    def __init__(self,bundle,out):
        super().__init__(bundle,out)
        for name in ('choices','hud_ui','locale','pregame','city_select'):
            cl3.signature(self.dll,'civ5core_lua_install_'+name,c.c_int,[c.c_uint64,c.c_void_p])
        for name in ('begin_mandatory_choice','choice_lua_operations'):
            cl3.signature(self.dll,'civ5core_'+name,c.c_char_p,[c.c_uint64])
        cl3.signature(self.dll,'civ5core_lua_choice_response',c.c_char_p,[c.c_uint64,c.c_void_p,c.c_int])

    def open(self,directory,save,mods):
        result=super().open(directory,save,mods)
        if getattr(self,'network_fixture',False):
            self.execute('''Network=Network or {};CL9UnlistedCalls=0
              function Network.CL9Unlisted() CL9UnlistedCalls=CL9UnlistedCalls+1;return 17 end''')
        for name in ('hud_ui','pending','locale','pregame','city_select','choices'):
            self.checked(getattr(self.dll,'civ5core_lua_install_'+name)(self.handle,self.state))
        return result

    def answer(self,source):
        memory_gate.disk_wait('CL9 original answer snapshot writes', self.out/'disk-gates.jsonl')
        self.execute('function CL9Answer() '+source+' end')
        self.lua.lua_getfield(self.state,-10002,b'CL9Answer')
        try:
            value=self.dll.civ5core_lua_choice_response(self.handle,self.state,-1)
            error=self.dll.civ5core_last_error().decode()
            return json.loads(value) if value else None,error
        finally:self.lua.lua_settop(self.state,0)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);parser.add_argument('--case',required=True)
    parser.add_argument('--cl10',action='store_true',help='explicit audited CL10 cache-read profile')
    args=parser.parse_args();configure();cl3.WORK=WORK/'snapshot-04'
    out=WORK/args.name;out.mkdir();save=WORK/'inputs/astra-cl0-20261010.Civ5Save'
    os.environ['CIV5_CL9_LAB_CASE']='league_vote' if args.case in ('league_abstain','league_sequence','league_sequence_refusal') else args.case
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',case=args.case,marked=True,input=cl3.info(save),core=dict(commands=[],pending_dialogs=[]),
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')],
        harness=cl3.info(__file__))
    client=Client(BUNDLE,out)
    try:
        report['load']=client.open(out/'core',save,mods)
        report['observation']=client.json('observe')
        report['legal']=client.json('legal_commands')
        if report['observation']['mandatory']['blocking_type'] in (-1,3,7,8,10):
            report.update(status='NOT RUN',reason='Marked native setup did not produce a mandatory-choice occurrence for '+args.case)
            print('NOT RUN',args.case,report['reason'],flush=True)
            return
        report['pause']=client.json('begin_mandatory_choice')
        assert report['pause']['status']=='pending_decision' and report['pause']['decision_kind']=='mandatory_choice'
        report['operations']=client.json('choice_lua_operations')
        action=action_for('league_vote' if args.case.startswith('league_sequence') else args.case,report['legal'],report['observation']);assert action,'No reachable native answer: '+args.case
        action=dict(action)
        if args.case.startswith('league_sequence'):
            action['y']=3 if args.case=='league_sequence_refusal' else 1
            fields=action['request'].split();fields[8]=str(action['y']);action['request']=' '.join(fields)
        before=client.json('observe')
        if args.case=='tenet':
            report['free_tenets_before']=client.execute('return Players[0]:GetNumFreeTenets()',1)[0]
            assert report['free_tenets_before']>0
        if args.case=='research_free':report['refusals']=refusal_inventory(client,report['operations'],args.cl10)
        db=sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro',uri=True)
        try:source,report['source']=original_answer(action,db,args.case)
        finally:db.close()
        report['answer_refusals']=[]
        for invalid in ('Players[0]:ChangeGold(1)',source+';error("abort original handler")',
                        'pcall(function() Players[0]:ChangeGold(1) end);'+source):
            reply,error=client.answer(invalid);assert reply is None and error,(reply,error)
            assert client.json('observe')==before
            report['answer_refusals'].append(dict(source=invalid,error=error))
        assert client.json('legal_commands')==report['legal']
        if args.case.startswith('league_sequence'):source='for _=1,'+('3' if args.case=='league_sequence_refusal' else '2')+' do '+source+' end'
        reply,error=client.answer(source);assert reply and reply['status']==('rejected' if args.case=='league_sequence_refusal' else 'ok'),error or reply
        requests=[json.loads(line) for line in (out/'core/core_requests.jsonl').read_text().splitlines()]
        assert len(requests)==(2 if args.case.startswith('league_sequence') else 1) and requests[0]['request']==action['request'],requests
        assert reply.get('unsubmitted',0)==(1 if args.case=='league_sequence_refusal' else 0),reply
        for request in requests:report['core']['commands'].append(dict(kind=action['type'],**request))
        report['response']=reply
        if args.case=='tenet':
            report['free_tenets_after']=client.execute('return Players[0]:GetNumFreeTenets()',1)[0]
            assert report['free_tenets_after']==report['free_tenets_before']-1
        report['core']['final_suffix']=f'step_{reply["id"]}'
        report['after']=client.json('observe');cl3.boundary(out/'core',report['core']['final_suffix'],report['after'])
        client.close()
        report['host']=cl3.replay(BUNDLE/'civ5host64.exe',out,save,mods,report['core'])
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        client.close();report['input_after']=cl3.info(save);cl3.write(out/'run.json',report)
    print(report['status'],report['observation']['mandatory'],flush=True)


if __name__=='__main__':main()
