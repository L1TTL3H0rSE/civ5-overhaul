"""Full native pending opinion composition, accumulators, optional callbacks and raw effects."""
import argparse
import ctypes as c
import json
import os
import sqlite3
import sys
import time
from common import ROOT,WORK,BUNDLE,cl3,configure,copy,disk_wait
sys.path.insert(0,str(ROOT/'host/cl10_probe'))
from pregame import Probe
from cache import difference
from host.cl8_probe.pending import native_refusals,original_calls


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);parser.add_argument('--optional',action='store_true')
    args=parser.parse_args();configure()
    os.environ.update(CIV5_CL10_READ_LAB='1',CIV5_STATE_DUMP='1',CIV5_CL8_HOOK_LAB='1')
    out=(WORK/args.name).resolve();out.mkdir()
    report=dict(status='RUNNING',optional_marked_database=args.optional,copies=[],decisions=[],started=time.time(),abi_refusals=[],source=cl3.info(__file__))
    for name in ('modded.db','localization.db'):copy(WORK/'inputs'/name,out/'inputs'/name,report['copies'])
    if args.optional:
        with sqlite3.connect(out/'inputs/modded.db') as db:
            assert db.execute('SELECT COUNT(*) FROM DiploModifiers').fetchone()[0]==0
            db.execute("UPDATE CustomModOptions SET Value=1 WHERE Name='EVENTS_DIPLO_MODIFIERS'")
            db.execute("UPDATE CustomModOptions SET Value=1 WHERE Name='DIPLOAI_SHOW_ALL_OPINION_VALUES'")
            db.executemany('INSERT INTO DiploModifiers(Type,Description,FromCivilizationType,ToCivilizationType) VALUES(?,?,?,?)',[
                ('CL11_ALL','TXT_KEY_CL11_MODIFIER',None,None),
                ('CL11_SKIP_FROM','TXT_KEY_CL11_MODIFIER','CIVILIZATION_BARBARIAN',None),
                ('CL11_SKIP_TO','TXT_KEY_CL11_MODIFIER',None,'CIVILIZATION_BARBARIAN')])
            report['optional_rows']=db.execute('SELECT * FROM DiploModifiers').fetchall()
        db.close()
        with sqlite3.connect(out/'inputs/localization.db') as db:
            db.execute("INSERT INTO Language_en_US(Tag,Text) VALUES('TXT_KEY_CL11_MODIFIER','CL11 optional modifier')")
        db.close()
    cl3.WORK=out/'inputs';save=WORK/'inputs'/cl3.SAVE
    report['input']=cl3.info(save);mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    core=Probe(BUNDLE.resolve(),out)
    for name,rest,types in [('cl10_probe_snapshot',c.c_int,[c.c_char_p]),('lua_connect_gameevents',c.c_int,[c.c_void_p]),
        ('lua_disconnect_gameevents',c.c_int,[]),('cl8_probe_hooks',c.c_char_p,[c.c_int])]:
        cl3.signature(core.dll,'civ5core_'+name,rest,[c.c_uint64,*types])
    def snapshot(label):
        disk_wait('opinion raw snapshot '+label,out/'disk-gates.jsonl')
        core.checked(core.dll.civ5core_cl10_probe_snapshot(core.handle,label.encode()))
        return out/'core'/('state_cl10_'+label+'.bin')
    try:
        report['load']=core.open(out/'core',save,mods)
        core.json('cl8_probe_hooks',0)
        core.execute((ROOT/'host/cl8_probe/gameevents.lua').read_text())
        core.checked(core.dll.civ5core_lua_connect_gameevents(core.handle,core.state))
        core.execute('''CL11Enabled=false;CL11Trace={};CL11HookRefusals={};CL11ProgressRefusals=0
          function CL11Noop() end
          function CL11Progress()
            local ok,err=pcall(function() return Players[9]:GetOpinionTable(0) end)
            assert(not ok and err:find('refused inside an AI-progress callback',1,true))
            CL11ProgressRefusals=CL11ProgressRefusals+1
          end
          function CL11Clear()
            for _,name in ipairs({'GetScenarioDiploModifier1','GetScenarioDiploModifier2','GetScenarioDiploModifier3','GetDiploModifier'}) do
              GameEvents[name].RemoveAll()
            end
            CL11Trace={};for k in pairs(CL8EventErrors) do CL8EventErrors[k]=nil end
          end''')
        # Native inventory is reused inside the actual opinion callback.
        ops=core.json('pending_lua_operations');assert ops['callback_reads']==['Player.GetOpinionTable']
        allowed=set(ops['reads'])|{'Game.GetResourceUsageType','Map.GetPlot','Plot.GetPlotCity','Plot.GetWorkingCity',
            'Plot.GetResourceType','Plot.GetPlotIndex','City.GetOwner','City.GetName','City.GetGameTurnAcquired',
            'City.IsPuppet','City.IsResistance','Player.GetCityByID'}
        core.execute('CL11HookAllowed={}\n'+'\n'.join('CL11HookAllowed['+json.dumps(n)+']=true' for n in sorted(allowed)))
        core.execute('''CL11Inventory={}
          for _,ns in ipairs({'Game','Map','Fractal'}) do for name,f in pairs(_G[ns] or {}) do
            if type(f)=='function' and name:sub(1,2)~='__' then CL11Inventory[#CL11Inventory+1]={name=ns..'.'..name,fn=f} end end end
          for ns,t in pairs(LuaTypes) do for name,f in pairs(t) do
            if type(f)=='function' and name:sub(1,2)~='__' then CL11Inventory[#CL11Inventory+1]={name=ns..'.'..name,fn=f} end end end
          function CL11CheckHook()
            if #CL11HookRefusals>0 then return end
            for _,row in ipairs(CL11Inventory) do if not CL11HookAllowed[row.name] then
              local ok,err=pcall(row.fn)
              assert(not ok and (err:find('refused inside a synchronous GameEvents hook',1,true) or err:find('CL11 notification mutation refused',1,true)),row.name..':'..tostring(err))
              CL11HookRefusals[#CL11HookRefusals+1]=row.name
            end end
            for name,fn in pairs({RequestLeaveLeader=function() UI.RequestLeaveLeader() end,
              DoProposeDeal=function() UI.DoProposeDeal() end,DoEqualizeDealWithHuman=function() UI.DoEqualizeDealWithHuman() end,
              SetLeaderHeadRootUp=function() UI.SetLeaderHeadRootUp(true) end,
              SetOfferTradeRepeatCount=function() UI.SetOfferTradeRepeatCount(0) end,
              GetScratchDeal=function() UI.GetScratchDeal() end}) do
              local ok,err=pcall(fn);assert(not ok and err:find('CL11',1,true),name..':'..tostring(err))
              CL11HookRefusals[#CL11HookRefusals+1]='UI.'..name
            end
          end''')
        cl3.signature(core.lua,'lua_pushboolean',None,[c.c_void_p,c.c_int])
        cl3.signature(core.lua,'lua_setfield',None,[c.c_void_p,c.c_int,c.c_char_p])
        callback_type=c.CFUNCTYPE(c.c_int,c.c_void_p)
        def abi_refuse(state):
            result=core.dll.civ5core_submit(core.handle,b'1 1 128 diplomacy 0 -1 diplomacy_choice 9 0 -')
            error=core.dll.civ5core_last_error().decode()
            report['abi_refusals'].append(dict(operation='submit',refused=result is None,error=error))
            passed=result is None and 'embedding reentry refused' in error
            core.lua.lua_getfield(state,-10002,b'CL11Noop')
            for name,failure in (('lua_dispatch_pending',-1),('lua_pending_response',0)):
                value=getattr(core.dll,'civ5core_'+name)(core.handle,state,-1)
                error=core.dll.civ5core_last_error().decode()
                refused=value==failure and 'CL11 pending' in error
                report['abi_refusals'].append(dict(operation=name,refused=refused,error=error))
                passed=passed and refused
            core.lua.lua_settop(state,0)
            core.lua.lua_pushboolean(state,int(passed))
            return 1
        abi_callback=callback_type(abi_refuse)
        cl3.signature(core.lua,'lua_pushcclosure',None,[c.c_void_p,callback_type,c.c_int])
        core.lua.lua_pushcclosure(core.state,abi_callback,0)
        core.lua.lua_setfield(core.state,-10002,b'CL11AbiRefuse')
        core.lua.lua_getfield(core.state,-10002,b'CL11Progress')
        core.checked(core.dll.civ5core_lua_set_ai_progress(core.handle,core.state,-1));core.lua.lua_settop(core.state,0)
        original_calls(core,True)
        core.execute('function CL8Receive() UIManager.current=ContextPtr end')
        reply=core.json('end_turn_interactive',90000)
        for speaker,state in ((9,12),(16,4)):
            assert reply['status']=='pending_decision' and reply['legal']['diplomacy']['from']==speaker,reply
            assert core.dispatch()==1
            row=dict(speaker=speaker,pending=reply,readings=[]);report['decisions'].append(row)
            scenario_text=core.execute('return Locale.ConvertTextKey("TXT_KEY_SPECIFIC_DIPLO_STRING_1"),Locale.ConvertTextKey("TXT_KEY_SPECIFIC_DIPLO_STRING_2"),Locale.ConvertTextKey("TXT_KEY_SPECIFIC_DIPLO_STRING_3")',3)
            allowed_pending=dict(ops);allowed_pending['reads']=ops['reads']+ops['cache_reads']+ops['callback_reads']
            row['unlisted_refusals']=native_refusals(core,allowed_pending)
            for mode in ('debug','unhandled','zero','signed','error'):
                core.execute('CL11Clear();CL11Enabled=false')
                if mode not in ('debug','unhandled'):
                    core.execute('''CL11Mode='''+json.dumps(mode)+''';CL11Speaker='''+str(speaker)+'''
                      for i=1,3 do local index=i
                        GameEvents['GetScenarioDiploModifier'..i].Add(function(from,to)
                          if not CL11Enabled then return nil end
                          assert(from==CL11Speaker and to==0)
                          CL11Trace[#CL11Trace+1]={name='scenario'..index,from=from,to=to}
                          CL11CheckHook();assert(CL11AbiRefuse())
                          if CL11Mode=='error' and index==1 then error('CL11 expected callback error') end
                          return CL11Mode=='zero' and 0 or ({7,-13,5})[index]
                        end)
                      end
                      GameEvents.GetScenarioDiploModifier1.Add(function() if CL11Enabled and CL11Mode=='signed' then return 2 end end)
                      GameEvents.GetDiploModifier.Add(function(id,from,to)
                        if not CL11Enabled then return nil end
                        assert(from==CL11Speaker and to==0)
                        CL11Trace[#CL11Trace+1]={name='optional',id=id,from=from,to=to}
                        return CL11Mode=='zero' and 0 or 4
                      end)''')
                label='p'+str(speaker)+'_'+mode
                before=snapshot(label+'_before')
                seq=core.json('legal_commands')['next_sequence']
                core.execute('CL11Enabled=true')
                values=core.execute('return Players['+str(speaker)+']:GetOpinionTable(0'+(',true' if mode=='debug' else '')+')',1)[0]
                core.execute('CL11Enabled=false')
                after=snapshot(label+'_after')
                trace=core.execute('return CL11Trace',1)[0]
                errors=core.execute('return CL8EventErrors',1)[0]
                if mode not in ('debug','unhandled'):
                    assert [t['name'] for t in trace]==['scenario1','scenario2','scenario3']+(['optional'] if args.optional else []),trace
                    if args.optional:assert trace[-1]['id']==report['optional_rows'][0][0]
                assert core.json('legal_commands')['next_sequence']==seq
                delta=difference(before,after,out/(label+'-diff.json'));assert delta['changed_bytes']==0,delta
                if mode=='signed':
                    assert any(scenario_text[0] in value for value in values),values
                    assert any(scenario_text[1] in value for value in values),values
                    assert any(scenario_text[2] in value for value in values),values
                    if args.optional:
                        assert any('(-9)' in value for value in values),values
                        assert any('(13)' in value for value in values),values
                        assert any('(-5)' in value for value in values),values
                        assert any('CL11 optional modifier' in value and '(-4)' in value for value in values),values
                assert len(errors)==(1 if mode=='error' else 0),errors
                if mode=='error':assert 'CL11 expected callback error' in errors[0]['error']
                row['readings'].append(dict(mode=mode,values=values,trace=trace,callback_errors=errors,**delta))
            row['argument_refusals']=core.execute('''local errors={};for _,f in ipairs({
                function() Players[0]:GetOpinionTable(0) end,
                function() Players['''+str(speaker)+''']:GetOpinionTable(-1) end,
                function() Players['''+str(speaker)+''']:GetOpinionTable(1) end,
                function() Players['''+str(speaker)+''']:GetOpinionTable(0,1) end,
                function() Players['''+str(speaker)+''']:GetOpinionTable() end}) do
                local ok,err=pcall(f);assert(not ok and err:find('CL11',1,true));errors[#errors+1]=err end;return errors''',1)[0]
            core.execute('CL11Clear()')
            if state==4:
                core.execute('''g_bPVPTrade=false;g_bTradeReview=false;g_Deal=CL5Deal;g_iThem=16;g_iUs=0
                    g_bAIMakingOffer=true;g_iDiploUIState=4;g_iConcessionsPreviousDiploUIState=-1;g_bMessageFromDiploAI=true''')
            ok,error=core.respond('OnClose' if state==12 else 'OnBack');assert ok,error
            reply=core.json('end_turn_interactive',90000)
        report['final']=reply;assert reply['turn']==129
        report['hook_refusals']=core.execute('return CL11HookRefusals',1)[0];assert len(report['hook_refusals'])>3000
        report['progress_refusals']=core.execute('return CL11ProgressRefusals',1)[0];assert report['progress_refusals']>0
        assert report['abi_refusals'] and all(r['refused'] for r in report['abi_refusals'])
        events=[]
        while True:
            batch=core.json('drain_events')
            if not batch:break
            events.extend(r for r in batch if r['name'] in ('CL8.GameEventsError','CL8.AIProgressError'))
        report['transport_errors']=events;assert not events,events
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();assert cl3.info(save)==report['input']
        assert cl3.info(__file__)==report['source']
        report['seconds']=time.time()-report['started']
        report['binaries']=[cl3.info(BUNDLE/n) for n in ('civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
        cl3.write(out/'run.json',report)
    print('PASS opinion',len(report['decisions']),'native decisions; 0 changed bytes')


if __name__=='__main__':main()
