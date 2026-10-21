"""An attached client root answers both unmodified Post T128 decisions via original Lua calls."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core, envelope


class Client(Core):
    def __init__(self, bundle, out):
        super().__init__(bundle, out)
        cl3.signature(self.dll, 'civ5core_lua_install_pending', c.c_int, [c.c_uint64, c.c_void_p])
        cl3.signature(self.dll, 'civ5core_lua_dispatch_pending', c.c_int, [c.c_uint64, c.c_void_p, c.c_int])
        cl3.signature(self.dll, 'civ5core_lua_pending_response', c.c_int, [c.c_uint64, c.c_void_p, c.c_int])
        cl3.signature(self.dll, 'civ5core_pending_lua_operations', c.c_char_p, [c.c_uint64])
        cl3.signature(self.lua, 'lua_getfield', None, [c.c_void_p, c.c_int, c.c_char_p])

    def dispatch(self):
        top = self.lua.lua_gettop(self.state)
        self.lua.lua_getfield(self.state, -10002, b'CL8Receive')
        try:
            result = self.dll.civ5core_lua_dispatch_pending(self.handle, self.state, -1)
            self.checked(result >= 0)
            assert self.lua.lua_gettop(self.state) == top+1
            return result
        finally:
            self.lua.lua_settop(self.state, top)

    def respond(self, function):
        top=self.lua.lua_gettop(self.state)
        self.lua.lua_getfield(self.state,-10002,function.encode())
        try:
            result=self.dll.civ5core_lua_pending_response(self.handle,self.state,-1)
            error=self.dll.civ5core_last_error().decode()
            assert self.lua.lua_gettop(self.state)==top+1
            return result,error
        finally:
            self.lua.lua_settop(self.state,top)


def cl10_cache_reads(operations):
    expected={'Player.GetTotalValueToMe','Player.GetTotalValueToMeNormal','Player.IsTradeItemValuedImpossible',
              'Deal.GetRenewDealMessage','Player.GetUnhappinessForecast','Game.SetAdvisorRecommenderCity',
              'Player.CanMajorBullyGold','Player.GetMajorBullyValue','Player.CanMajorStartProtection','Player.CountAggressiveMilitaryScore','Player.GetFriendshipChangePerTurnTimes100'}
    assert set(operations['cache_reads'])==expected,operations['cache_reads']
    return expected


def native_refusals(core, operations, cl10=False, cl11=False, cl12=False):
    allowed = set(operations['reads']+operations['answers'])
    # CL25 (additive): the core's declared snapshot reads in the leader window (absent before CL25); unlisted calls stay refused.
    allowed.update(operations.get('decision_snapshot_reads', []))
    # CL29 (additive): the leader window's argument-checked branch reads (row 78); called here without arguments only the
    # no-argument Game getters among them are admitted.
    allowed.update(operations.get('cl29_leader_reads', []))
    if cl10:allowed.update(cl10_cache_reads(operations))
    if cl11:
        expected=['Player.GetOpinionTable']
        if cl12:expected+=['Player.GetEspionageSpies','UI.IsAIRequestingConcessions',
            'Game.GetTutorialLevel','Game.IsStaticTutorialActive','Game.IsPaused']+cl3.read(ROOT/'host/cl12_probe/civ-list-reads.json')
        assert cl10 and set(operations['callback_reads'])==set(expected)
        allowed.update(operations['callback_reads'])
    if cl12:
        assert cl11 and operations['callback_effects']==[
            {'operation':'Deal.ClearItems','state':12,'receiver':'UI scratch'},
            {'operation':'Deal.SetFromPlayer','state':4,'receiver':'UI scratch','argument':'recipient'},
            {'operation':'Deal.SetToPlayer','state':4,'receiver':'UI scratch','argument':'speaker'}]
        if core.json('legal_commands')['diplomacy']['state']==12:allowed.add('Deal.ClearItems')
        else:allowed.update(('Deal.SetFromPlayer','Deal.SetToPlayer'))
    source = '''local rows={}; for _,ns in ipairs({'Game','Map','Fractal'}) do
        for name,f in pairs(_G[ns] or {}) do if type(f)=='function' and name:sub(1,2)~='__' then
        rows[#rows+1]={name=ns..'.'..name,expression=ns..'['..string.format('%q',name)..']'} end end end
      for ns,t in pairs(LuaTypes) do for name,f in pairs(t) do
        if type(f)=='function' and name:sub(1,2)~='__' then rows[#rows+1]={name=ns..'.'..name,
          expression='LuaTypes['..string.format('%q',ns)..']['..string.format('%q',name)..']'} end end end
      return rows'''
    inventory = core.execute(source, 1)[0]
    refused = []
    for row in inventory:
        if row['name'] in allowed:
            continue
        ok, error = core.execute('return pcall('+row['expression']+')', 2)
        assert ok is False and 'CL8 operation refused while pending' in error, row
        refused.append(row['name'])
    assert len(refused) > 1000, len(refused)
    return dict(status='PASS', count=len(refused), names=sorted(refused))


def abi_refusals(core, out):
    result = []
    for name, args in (
        ('lua_attach', (core.state,)), ('lua_install_ui', (core.state,)),
        ('lua_install_pending', (core.state,)), ('lua_init_framework', (core.state,)),
        ('lua_push_head_unit', (core.state,)), ('lua_push_head_city', (core.state,)),
        ('lua_push_selection_plot', (core.state,)),
        ('ui_select_unit', (0,1002)), ('ui_select_city', (0,1174)), ('ui_select_plot', (65,33)),
        ('ui_read', ()), ('ui_notifications', ()), ('ui_request_minimap', ()),
        ('ui_rebroadcast_notifications', ()), ('ui_update_notifications', ()),
        ('notification_can_dismiss', (321,)), ('lua_push_notification', (core.state,321)),
        ('save', (cl3.encoded(out/'must-not-exist.c5rt'),)),
    ):
        value = getattr(core.dll, 'civ5core_'+name)(core.handle, *args)
        assert value == (-1 if name == 'notification_can_dismiss' else 0) or value is None, (name,value)
        error = core.dll.civ5core_last_error().decode()
        assert error and not (out/'must-not-exist.c5rt').exists()
        result.append(dict(name=name, error=error))
    return result


def original_calls(core, full=False):
    source_root = Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS/(3a) VP - EUI Compatibility Files/LUA"
    leader = source_root/'LeaderHeadRoot.lua'
    trade = source_root/'TradeLogic.lua'
    text = leader.read_bytes().decode('latin-1')
    start = text.index('function OnClose()')
    stop = text.index('Controls.BackButton:RegisterCallback', start)
    close = text[start:stop]
    core.execute('''InStrategicView=function() return false end; ContextPtr={}
      UIManager={closed=0}; function UIManager:DequeuePopup(context)
        assert(self.current==context); self.current=nil; self.closed=self.closed+1 end
      local civ5_mode=true
    '''+close)
    line = next(line.strip() for line in trade.read_bytes().decode('latin-1').splitlines()
                if 'Players[g_iThem]:DoTradeScreenClosed(g_bAIMakingOffer);' in line)
    core.execute('function CL8TradeRefuse(g_iThem,g_bAIMakingOffer) '+line+' end')
    if full:
        text=trade.read_bytes().decode('latin-1')
        start=text.index('function OnBack( iType )')
        line=text[start:text.index('Controls.CancelButton:RegisterCallback',start)]
        core.execute(line)
    return dict(leader=cl3.info(leader), trade=cl3.info(trade), leader_source=close, trade_source=line,
                scope=('Original LeaderHeadRoot.OnClose and full TradeLogic.OnBack bodies, actual state-4 branch, in an atomic answer call. Client popup queue is probe-owned; full rendered contexts are NOT RUN.' if full else
                    'Original LeaderHeadRoot.OnClose body and the TradeLogic refusal call site; no rendered client or full TradeLogic handler is claimed.'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--bundle', type=Path, default=ROOT/'host/out/cl8')
    parser.add_argument('--ai-progress', action='store_true')
    parser.add_argument('--full-handlers', action='store_true')
    parser.add_argument('--cl10',action='store_true',help='explicit audited CL10 cache-read profile; historical default unchanged')
    parser.add_argument('--cl11',action='store_true',help='explicit audited pending opinion callback read; requires --cl10')
    parser.add_argument('--cl12',action='store_true',help='explicit scratch-clear and espionage callback qualification; requires --cl11')
    args = parser.parse_args()
    out = args.out.resolve()
    assert (ROOT/'host/work/cl8').resolve() in out.parents and not out.exists()
    out.mkdir()
    os.environ.update(cl3.ENVIRONMENT, CIV5_CL8_ROOT='D:/civ5-cl8-20261012',
                      CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    bundle = args.bundle.resolve()
    save = cl3.WORK/cl3.SAVE
    mods = out/'mods.json'
    cl3.write(mods, cl3.registry(save))
    report = dict(status='RUNNING', input=cl3.info(save), core=dict(commands=[], pending_dialogs=[]),
                  binaries=[cl3.info(bundle/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')])
    cl3.write(out/'run.json', report)
    core = Client(bundle,out)
    try:
        report['load'] = core.open(out/'core',save,mods)
        core.checked(core.dll.civ5core_lua_install_pending(core.handle,core.state))
        report['operations'] = core.json('pending_lua_operations')
        report['sources'] = original_calls(core,args.full_handlers)
        if args.ai_progress:
            cl3.signature(core.dll,'civ5core_lua_set_ai_progress',c.c_int,[c.c_uint64,c.c_void_p,c.c_int])
            core.execute('''CL8Progress={}; CL8BudgetExercise=true
              function CL8ProgressUI(json)
                if CL8BudgetExercise then CL8BudgetExercise=false; while true do end end
                local turn=Game.GetGameTurn(); local active=Game.GetNumGameTurnActive()
                local name=Players[Game.GetActivePlayer()]:GetName()
                for _,f in ipairs({function() Players[0]:ChangeGold(1) end,
                    function() Game.DoControl(0) end, function() UI.RebroadcastNotifications() end}) do
                  local ok,err=pcall(f); assert(not ok and type(err)=='string') end
                CL8Progress[#CL8Progress+1]={json=json,turn=turn,active=active,name=name}
              end''')
            core.lua.lua_getfield(core.state,-10002,b'CL8ProgressUI')
            core.checked(core.dll.civ5core_lua_set_ai_progress(core.handle,core.state,-1))
            core.lua.lua_settop(core.state,0)
        core.execute('''CL8Messages={}; function CL8Receive(p,s,text,a,d)
          UIManager.current=ContextPtr
          CL8Messages[#CL8Messages+1]={player=p,state=s,text=text,animation=a,data=d}
          local human=Players[Game.GetActivePlayer()]; local other=Players[p]
          CL8Reads={turn=Game.GetGameTurn(),human=human:GetID(),team=other:GetTeam(),name=other:GetName(),
             leader=other:GetLeaderType(),alive=other:IsAlive(),war=Teams[human:GetTeam()]:IsAtWar(other:GetTeam()),
             approach=human:GetApproachTowardsUsGuess(p),root=UI.GetLeaderHeadRootUp(),items=UI.GetScratchDeal():GetNumItems(),renew=Game.GetRenewDeal(0,p),renew_gpt=Game.GetRenewDealGoldPerTurn(0,p,0),
             renew_resource=Game.GetRenewDealResourceCount(0,p,0,0),resync=Game.IsExeWantForceResyncAvailable(),
             researching=human:IsResearch(),imports=human:IsShowImports(),changed=other:IsCurrentDealOfferChanged(),
             sanctioned=other:IsTradeSanctioned(0)}
          CL8CityReads={}; for city in human:Cities() do
            CL8CityReads[#CL8CityReads+1]={id=city:GetID(),name=city:GetName(),x=city:GetX(),y=city:GetY(),population=city:GetPopulation()} end
        end''')
        action = next(a for a in core.json('legal_commands')['commands'] if a['type']=='end_turn')
        outer = dict(kind='end_turn', request=action['request'], pending=[])
        report['core']['commands'].append(outer)
        began = time.perf_counter()
        reply = core.json('end_turn_interactive',90000)
        for index, (speaker,state) in enumerate(((9,12),(16,4))):
            assert reply['status']=='pending_decision' and reply['decision_kind']=='diplomacy'
            assert (reply['legal']['diplomacy']['from'],reply['legal']['diplomacy']['state']) == (speaker,state)
            observation = core.json('observe')
            legal = core.json('legal_commands')
            pending = dict(index=index, reply=envelope(reply,'pending'), legal=legal,
                           boundary=cl3.preserve_pending(out/'core',f'step_{reply["id"]}',out/'pending'/str(index),observation))
            report['core']['pending_dialogs'].append(pending)
            outer['pending'].append(index)
            if not index:
                if args.ai_progress:
                    count=core.execute('return #CL8Progress',1)[0]
                    assert count>0
                    core.lua.lua_getfield(core.state,-10002,b'CL8ProgressUI')
                    assert not core.dll.civ5core_lua_set_ai_progress(core.handle,core.state,-1)
                    core.lua.lua_settop(core.state,0)
                    report['progress_pending_set_refusal']=core.dll.civ5core_last_error().decode()
                    assert core.execute('return #CL8Progress',1)[0]==count
                report['native_refusals'] = native_refusals(core,report['operations'],args.cl10,args.cl11,args.cl12)
                report['abi_refusals'] = abi_refusals(core,out)
                assert core.json('observe') == observation and core.json('legal_commands') == legal
                ok,error = core.execute('return pcall(Game.DoFromUIDiploEvent,-1,9,0,0)',2)
                assert ok is False and 'not an offered pending answer' in error
                report['invalid_original_answer'] = error
                report['answer_refusals']=[]
                for expression in ('UI.DoProposeDeal()', 'UI.DoEqualizeDealWithHuman()',
                                   'Players[8]:DoTradeScreenClosed(true)', 'CL5Deal:AddGoldTrade(0,1)',
                                   'CL5Deal:ChangeGoldTrade(0,1)', 'CL5Deal:AddGoldPerTurnTrade(0,1,70)',
                                   'CL5Deal:ChangeGoldPerTurnTrade(0,1,70)', 'CL5Deal:AddAllowEmbassy(0)',
                                   'CL5Deal:AddOpenBorders(0,70)', 'CL5Deal:RemoveByType(0,0)',
                                   'UI.SetLeaderHeadRootUp(1)'):
                    ok,error=core.execute('return pcall(function() '+expression+' end)',2)
                    assert ok is False and error, expression
                    report['answer_refusals'].append(dict(call=expression,error=error))
                assert core.json('observe')==observation and core.json('legal_commands')==legal
            assert core.dispatch() == 1 and core.dispatch() == 0
            pending['readback'] = core.execute('return CL8Reads',1)[0]
            pending['city_readback']=core.execute('return CL8CityReads',1)[0]
            assert core.json('observe') == observation and core.json('legal_commands') == legal
            expected = cl3.diplomacy_answer(legal,observation)
            if args.full_handlers:
                if state==4:
                    core.execute('''g_bPVPTrade=false; g_bTradeReview=false; g_Deal=CL5Deal; g_iThem=16; g_iUs=0
                      g_bAIMakingOffer=true; g_iDiploUIState=4; g_iConcessionsPreviousDiploUIState=-1; g_bMessageFromDiploAI=true''')
                    report['atomic_refusals']=[]
                    before=(out/'core/core_requests.jsonl').read_bytes()
                    items=core.execute('return CL5Deal:GetNumItems()',1)
                    for expression in (
                        'CL5Deal:ClearItems()',
                        'CL5Deal:ClearItems(); error("aborted original handler")',
                        'CL5Deal:ClearItems(); pcall(function() Players[0]:ChangeGold(1) end); Players[16]:DoTradeScreenClosed(true)',
                        'CL5Deal:ClearItems(); CL5Deal:GetNumItems()',
                        'CL5Deal:ClearItems(); Players[9]:DoTradeScreenClosed(true)',
                        'CL5Deal:ClearItems(); Players[16]:DoTradeScreenClosed(true); Players[16]:DoTradeScreenClosed(true)',
                        'CL5Deal:ClearItems(); Players[16]:DoTradeScreenClosed(true); UI.SetOfferTradeRepeatCount(1)',
                        'UI.RequestLeaveLeader()',
                    ):
                        core.execute('function CL8InvalidResponse() '+expression+' end')
                        ok,error=core.respond('CL8InvalidResponse'); assert not ok and error,expression
                        assert (out/'core/core_requests.jsonl').read_bytes()==before
                        assert core.json('observe')==observation and core.json('legal_commands')==legal
                        assert core.execute('return CL5Deal:GetNumItems()',1)==items
                        report['atomic_refusals'].append(dict(call=expression,error=error))
                ok,error=core.respond('OnClose' if state==12 else 'OnBack'); assert ok,error
                assert core.execute('return UIManager.closed,UIManager.current==nil',2)==[index+1,True]
            elif state == 12: core.execute('OnClose()')
            else: core.execute('CL8TradeRefuse(16,true)')
            rows = [json.loads(line) for line in (out/'core/core_requests.jsonl').read_text().splitlines()]
            actual = rows[-1]
            assert actual['request'] == expected['request'] and actual['reply']['status']=='ok'
            pending.update(request=actual['request'], answer=actual['reply'])
            cl3.write(out/'run.json',report)
            reply = core.json('end_turn_interactive',90000)
        report['r129_reply']=reply
        assert reply['turn']==129 and (reply['status']=='ok' or
            reply['status']=='pending_decision' and reply['decision_kind']=='mandatory_choice'), reply
        final_request=json.loads((out/'core/core_requests.jsonl').read_text().splitlines()[-1])
        assert final_request['request']==outer['request'] and final_request['reply']['status']=='ok'
        outer.update(reply=final_request['reply'],seconds=time.perf_counter()-began)
        report['core']['final_suffix'] = f'step_{reply["id"]}'
        report['messages'] = core.execute('return CL8Messages',1)[0]
        assert [(m['player'],m['state']) for m in report['messages']] == [(9,12),(16,4)]
        report['private_final_bytes'] = cl3.private_bytes()
        if args.ai_progress:
            progress=core.execute('return CL8Progress',1)[0]
            for row in progress:
                row['native']=json.loads(row.pop('json'))
                assert row['turn']==row['native']['turn']
            assert len(progress)>20 and any(p['native']['active_players']!=[0] for p in progress)
            errors=[]
            while True:
                batch=core.json('drain_events')
                if not batch: break
                errors.extend(r for r in batch if r.get('name')=='CL8.AIProgressError')
            assert len(errors)==1 and '100000 Lua instructions' in str(errors),errors
            report['ai_progress']=dict(status='PASS',callbacks=progress,expected_budget_errors=errors,
                gameplay_mutation_refusals=3*len(progress),human_wait_has_no_callbacks=True)
        core.close()
        report['host'] = cl3.replay(bundle/'civ5host64.exe',out,save,mods,report['core'])
        canonical = Path('D:/civ5-cl5-20261011/work/guarded-canonical/core')
        report['cl5_r129_observation_bytes_equal']=(out/'core/obs_step_3_p0.json').read_bytes()==(canonical/'obs_step_3_p0.json').read_bytes()
        assert report['cl5_r129_observation_bytes_equal']
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error))
        raise
    finally:
        core.close()
        report['input_unchanged'] = cl3.info(save)==report['input']
        cl3.write(out/'run.json',report)
    print(report['status'], '2 of 2 original answers;', report['native_refusals']['count'], 'native refusals', flush=True)


if __name__ == '__main__':
    main()
