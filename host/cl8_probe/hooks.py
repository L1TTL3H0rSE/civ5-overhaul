"""Synchronous attached GameEvents, original notification hooks, and a native construction veto."""
import argparse
import ctypes as c
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl8_probe.pending import Client, original_calls
from host.cl3_probe import run as cl3


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl8')
    args=parser.parse_args(); out=args.out.resolve()
    assert (ROOT/'host/work/cl8').resolve() in out.parents and not out.exists()
    out.mkdir()
    os.environ.update(cl3.ENVIRONMENT,CIV5_CL8_ROOT='D:/civ5-cl8-20261012',CIV5_CL8_HOOK_LAB='1',
                      CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save=cl3.WORK/cl3.SAVE; mods=out/'mods.json'; cl3.write(mods,cl3.registry(save))
    bundle=args.bundle.resolve()
    report=dict(status='RUNNING',input=cl3.info(save),binaries=[cl3.info(bundle/n) for n in
                ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=Client(bundle,out)
    cl3.signature(core.dll,'civ5core_lua_connect_gameevents',c.c_int,[c.c_uint64,c.c_void_p])
    cl3.signature(core.dll,'civ5core_lua_disconnect_gameevents',c.c_int,[c.c_uint64])
    cl3.signature(core.dll,'civ5core_cl8_probe_hooks',c.c_char_p,[c.c_uint64,c.c_int])
    try:
        report['load']=core.open(out/'core',save,mods)
        core.checked(core.dll.civ5core_lua_install_pending(core.handle,core.state))
        core.execute('GameEvents=nil')
        assert not core.dll.civ5core_lua_connect_gameevents(core.handle,core.state)
        report['missing_namespace_refusal']=core.dll.civ5core_last_error().decode()
        core.json('cl8_probe_hooks',0)
        core.execute((ROOT/'host/cl8_probe/gameevents.lua').read_text())
        core.execute('CL8OriginalEvents=GameEvents; CL8Trace={}')
        core.checked(core.dll.civ5core_lua_connect_gameevents(core.handle,core.state))
        assert core.execute('return GameEvents==CL8OriginalEvents',1)==[True]
        foreign=core.lua.luaL_newstate()
        try:
            assert not core.dll.civ5core_lua_connect_gameevents(core.handle,foreign)
            report['foreign_runtime_refusal']=core.dll.civ5core_last_error().decode()
        finally: core.lua.lua_close(foreign)
        vectors=[]
        def fixture(code,expected,handled):
            core.execute('GameEvents.CL8Fixture.RemoveAll(); CL8Trace={}; '+code)
            values=core.json('cl8_probe_hooks',1)
            assert [r['value'] for r in values]==expected,values
            assert [r['handled'] for r in values]==[handled]*5,values
            vectors.append(dict(code=code,result=values,trace=core.execute('return CL8Trace',1)[0]))
        fixture('',[False,True,False,7,10],False)
        fixture('''GameEvents.CL8Fixture.Add(function(a,b,c,d,e)
          assert(a==true and b=='typed' and c==17 and d==1.5 and e==nil)
          CL8Trace[#CL8Trace+1]='first'; return 2 end)
          GameEvents.CL8Fixture.Add(function() CL8Trace[#CL8Trace+1]='last'; return 3 end)''',
          [True,True,True,12,15],True)
        assert len(vectors[-1]['trace'])==10
        fixture('''GameEvents.CL8Fixture.Add(function() return 1.25 end)
          GameEvents.CL8Fixture.Add(function() return 2.5 end)''',[True,True,True,10,13.75],True)
        fixture('''GameEvents.CL8Fixture.Add(function() CL8Trace[#CL8Trace+1]='false'; return false end)
          GameEvents.CL8Fixture.Add(function() CL8Trace[#CL8Trace+1]='error'; error('CL8 expected') end)
          GameEvents.CL8Fixture.Add(function() CL8Trace[#CL8Trace+1]='true'; return true end)''',
          [False,False,True,7,10],True)
        assert len(vectors[-1]['trace'])==15
        report['aggregation']=vectors
        core.execute('''GameEvents.CL8Fixture.RemoveAll(); CL8Other=CL8EventNamespace()
          CL8Other.CL8Fixture.Add(function() return 5 end)''')
        assert [r['value'] for r in core.json('cl8_probe_hooks',1)]==[True,True,True,12,15]
        core.execute('CL8Other.CL8Fixture.RemoveAll()')
        assert not any(r['handled'] for r in core.json('cl8_probe_hooks',1))
        report['context_teardown']='PASS'
        report['expected_callback_errors']=core.execute('return CL8EventErrors',1)[0]
        core.execute('for i=#CL8EventErrors,1,-1 do CL8EventErrors[i]=nil end')
        source=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS/(3a) VP - EUI Compatibility Files/LUA/NotificationPanel.lua"
        text=source.read_bytes().decode('latin-1'); start=text.index('GameEvents.SetPopulation.Add(')
        handlers=text[start:text.index('--[[',start)]
        core.execute('''Map_GetPlot=Map.GetPlot; g_activePlayerID=Game.GetActivePlayer();
          g_activePlayer=Players[g_activePlayerID]; g_activeTeamID=g_activePlayer:GetTeam(); L=CL8TextKey
        '''+handlers)
        report['notification_source']=cl3.info(source)
        report['notification_handlers']=handlers
        baseline=core.json('legal_commands')
        target=next(a for a in baseline['commands'] if a['type']=='production' and a['symbol']=='BUILDING_LIBRARY')
        report['construction_candidate']=target
        core.execute('''CL8Library=GameInfoTypes.BUILDING_LIBRARY; CL8VetoCalls=0
          CL8Veto=function(p,b) if p==0 and b==CL8Library then
            CL8VetoCalls=CL8VetoCalls+1
            local ok,err=pcall(function() Players[0]:ChangeGold(1) end)
            assert(not ok and err:find('refused inside a synchronous GameEvents hook'))
            CL8MutationRefused=err; return false end; return true end
          GameEvents.PlayerCanConstruct.Add(CL8Veto)''')
        original_calls(core)
        core.execute('function CL8Receive() UIManager.current=ContextPtr end')
        reply=core.json('end_turn_interactive',90000)
        for speaker,state in ((9,12),(16,4)):
            assert reply['status']=='pending_decision' and reply['legal']['diplomacy']['from']==speaker,reply
            assert core.dispatch()==1
            core.execute('OnClose()' if state==12 else 'CL8TradeRefuse(16,true)')
            reply=core.json('end_turn_interactive',90000)
        assert reply['turn']==129
        report['native_hook_counts']=core.execute('return CL8EventCounts',1)[0]
        assert report['native_hook_counts'].get('SetPopulation',0)>0
        assert report['native_hook_counts'].get('CityBoughtPlot',0)>0
        report['unexpected_errors']=core.execute('return CL8EventErrors',1)[0]
        assert not report['unexpected_errors'],report['unexpected_errors']
        legal=core.json('legal_commands')
        if reply['status']=='pending_decision':
            other=next(a for a in legal['commands'] if a['type']=='production' and a['symbol']!='BUILDING_LIBRARY')
            report['mandatory_answer']=core.json('submit',other['request'].encode())
            assert report['mandatory_answer']['status']=='ok'
            reply=core.json('end_turn_interactive',90000)
            assert reply['status']=='ok' and reply['turn']==129,reply
            legal=core.json('legal_commands')
        assert not any(a['type']=='production' and a['symbol']=='BUILDING_LIBRARY' for a in legal['commands'])
        fields=target['request'].split(); fields[1]=str(legal['next_sequence']); fields[2]='129'
        target=dict(target,request=' '.join(fields))
        core.execute('CL8GoldBefore=Players[0]:GetGold()')
        assert core.execute('return Players[0]:CanConstruct(CL8Library)',1)==[False]
        refused=core.json('submit',target['request'].encode())
        assert refused['status']=='rejected',refused
        assert core.execute('return Players[0]:GetGold()==CL8GoldBefore',1)==[True]
        report['construction_refused']=refused
        report['mutation_refused']=core.execute('return CL8MutationRefused,CL8VetoCalls',2)
        core.execute('GameEvents.PlayerCanConstruct.Remove(CL8Veto)')
        assert core.execute('return Players[0]:CanConstruct(CL8Library)',1)==[True]
        legal=core.json('legal_commands')
        restored=next(a for a in legal['commands'] if a['type']=='production' and a['symbol']=='BUILDING_LIBRARY')
        accepted=core.json('submit',restored['request'].encode())
        assert accepted['status']=='ok',accepted
        report['construction_accepted']=accepted
        report['after_construction']=core.json('observe')
        core.checked(core.dll.civ5core_lua_disconnect_gameevents(core.handle))
        assert not core.dll.civ5core_cl8_probe_hooks(core.handle,1)
        core.checked(core.dll.civ5core_lua_connect_gameevents(core.handle,core.state))
        core.close()
        report['reopen']=core.open(out/'reopen',save,mods)
        assert not core.dll.civ5core_cl8_probe_hooks(core.handle,1)
        report['retained_runtime_teardown']='PASS'
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error)); raise
    finally:
        core.close(); report['input_unchanged']=cl3.info(save)==report['input']
        cl3.write(out/'run.json',report)
    print(report['status'],flush=True)


if __name__=='__main__': main()
