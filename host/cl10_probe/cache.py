"""Measure unnormalized bytes per UI read and replay the identical reads in stdio host."""
import argparse
import ctypes as c
import json
import os
import subprocess
import time
from common import ROOT, WORK, BUNDLE, cl3, configure, gate, disk_wait
from pregame import Probe
from host.cl8_probe.pending import native_refusals

CACHE=['Player.GetTotalValueToMeNormal','Player.GetTotalValueToMe',
       'Player.IsTradeItemValuedImpossible','Deal.GetRenewDealMessage','Player.GetUnhappinessForecast','Game.SetAdvisorRecommenderCity',
       'Player.CanMajorBullyGold','Player.GetMajorBullyValue','Player.CanMajorStartProtection','Player.CountAggressiveMilitaryScore',
       'Player.GetFriendshipChangePerTurnTimes100']


def expressions(speaker):
    player=f'Players[{speaker}]'
    return [f'{player}:GetTotalValueToMeNormal(UI.GetScratchDeal())',
        f'{player}:GetTotalValueToMe(UI.GetScratchDeal())',
        f'{player}:IsTradeItemValuedImpossible(TradeableItems.TRADE_ITEM_GOLD,0,true,Game.GetDealDuration(),1)',
        f'UI.GetScratchDeal():GetRenewDealMessage({speaker},0)',
        '(function() for city in Players[0]:Cities() do return Players[0]:GetUnhappinessForecast(city) end end)()',
        '(function() for city in Players[0]:Cities() do Game.SetAdvisorRecommenderCity(city);return true end end)()',
        *['(function() for p=0,63 do if Players[p]:IsMinorCiv() and Players[p]:IsAlive() and Players[p]:GetNumCities()>0 then return Players[p]:'+method+' end end;error("no minor capital") end)()'
          for method in ('CanMajorBullyGold(0)','GetMajorBullyValue(0,false)','CanMajorStartProtection(0)')],
        'Players[0]:CountAggressiveMilitaryScore('+str(speaker)+')',
        '(function() for p=0,63 do if Players[p]:IsMinorCiv() and Players[p]:IsAlive() and Players[p]:GetNumCities()>0 then return Players[p]:GetFriendshipChangePerTurnTimes100(0) end end;error("no minor capital") end)()']


def difference(before,after,target):
    a,b=before.read_bytes(),after.read_bytes()
    spans=[];start=None;changed=0
    for i in range(0 if a==b else max(len(a),len(b))):
        same=i<len(a) and i<len(b) and a[i]==b[i]
        if not same:
            changed+=1
            if start is None:start=i
        elif start is not None:
            spans.append(dict(offset=start,before=a[start:i].hex(),after=b[start:i].hex()));start=None
    if start is not None:spans.append(dict(offset=start,before=a[start:].hex(),after=b[start:].hex()))
    cl3.write(target,dict(before=cl3.info(before),after=cl3.info(after),changed_bytes=changed,spans=spans))
    return dict(changed_bytes=changed,span_count=len(spans),exact_diff=cl3.info(target),
                before=cl3.info(before),after=cl3.info(after))


def replay(out,save,mods,report,directory_name='host'):
    directory=out/directory_name;disk_wait('cache host inputs',out/'disk-gates.jsonl');cl3.copy_databases(directory)
    command=[str(BUNDLE.resolve()/'civ5host64.exe'),'--mode','load','--out',str(directory),
        '--game',str(BUNDLE.resolve()),'--dll',str(BUNDLE.resolve()/'CvGameCore_Expansion2.dll'),
        '--db',str(directory/'gameplay.db'),'--text',str(directory/'localization.db'),'--save',str(save),
        '--turns','0','--command','none','--diagnostics','full','--observe-players','0',
        '--observation-version','2','--mods',str(mods),'--session','stdio','--profile','owner-game']
    gate('cache standalone load');began=time.perf_counter()
    with (directory/'host.log').open('wb') as log:
        child=subprocess.Popen(command,cwd=directory,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log)
        def receive():
            value=child.stdout.readline(32*1024*1024);assert value.endswith(b'\n'),value[-1000:]
            return json.loads(value)
        def send(line):
            disk_wait('cache host write',out/'disk-gates.jsonl')
            child.stdin.write((line+'\n').encode());child.stdin.flush();return receive()
        seq=0;closed=False
        try:
            assert receive()['status']=='ready'
            for value in ('0','12','01','1x','1 '):
                assert send('cl10_cache_probe '+value)==dict(ok=False,value='')
            reply=send(report['outer']);seq=reply['id']
            for row in report['decisions']:
                assert reply['status']=='pending' and reply['id']==row['pending']['id'],reply
                for read in row['reads']:
                    actual=send('cl10_cache_probe '+str(read['index']))
                    assert actual==dict(ok=True,value=read['value']),actual
                    for suffix in ('before','after'):
                        name=f'state_cl10_p{row["speaker"]}_r{read["index"]}_{suffix}.bin'
                        left,right=out/'core'/name,directory/name
                        assert left.read_bytes()==right.read_bytes(),name
                    read['standalone_bytes_equal']=True
                reply=send(row['invalid_request']);seq=reply['id'];assert reply['status']=='rejected',reply
                reply=send(row['answer_request']);seq=reply['id']
            assert reply['status']=='ok' and reply['turn']==129,reply
            assert (out/'core'/f'state_step_{seq}.bin').read_bytes()==(directory/f'state_step_{seq}.bin').read_bytes()
            reply=send(f'1 {seq+1} close');closed=True;assert reply['status']=='closed'
        finally:
            if not closed and child.poll() is None:
                child.stdin.write(f'1 {seq+1} close\n'.encode());child.stdin.flush()
            child.stdin.close();status=child.wait();child.stdout.close()
    assert status==0,status
    return dict(status='PASS',seconds=time.perf_counter()-began,command=command,final_raw_bytes_equal=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    parser.add_argument('--replay-from',help='reuse retained successful core measurements after a standalone harness fix')
    args=parser.parse_args();configure();cl3.WORK=WORK/'inputs'
    os.environ.update(CIV5_STATE_DUMP='1',CIV5_CL10_READ_LAB='1');os.environ.pop('CIV5_CL9_LAB_CASE',None)
    save=ROOT/'host/work/cl3'/cl3.SAVE
    if args.replay_from:
        out=WORK/args.replay_from;report=cl3.read(out/'run.json')
        assert report['final']['turn']==129 and report['progress_refusals']>0
        assert report['input']==cl3.info(save)
        report['retained_core_receipt']=cl3.info(out/'run.json')
        report['replay_binaries']=[cl3.info(BUNDLE/n) for n in ('civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
        report['replay']=replay(out,save,out/'mods.json',report,args.name)
        report['status']='PASS';report.pop('error',None)
        cl3.write(WORK/(args.name+'.json'),report);print('PASS',args.name);return
    out=WORK/args.name;out.mkdir()
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),decisions=[],
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=Probe(BUNDLE.resolve(),out)
    cl3.signature(core.dll,'civ5core_cl10_probe_snapshot',c.c_int,[c.c_uint64,c.c_char_p])
    def snapshot(label):
        disk_wait('cache snapshot',out/'disk-gates.jsonl')
        core.checked(core.dll.civ5core_cl10_probe_snapshot(core.handle,label.encode()))
        return out/'core'/('state_cl10_'+label+'.bin')
    try:
        report['load']=core.open(out/'core',save,mods)
        report['outer']=next(a['request'] for a in core.json('legal_commands')['commands'] if a['type']=='end_turn')
        allowed=core.json('pending_lua_operations')['reads']+['Game.GetNumGameTurnActive']
        core.execute('local allowed={'+','.join('['+json.dumps(name)+']=true' for name in allowed)+'};'+'''
            CL10Inventory={};CL10AIRefused={};CL10Next=1
            local function scan(ns,t) for name,f in pairs(t) do
                local key=ns..'.'..name
                if type(f)=='function' and name:sub(1,2)~='__' and not allowed[key] then
                    CL10Inventory[#CL10Inventory+1]={name=key,f=f}
                end
            end end
            for _,ns in ipairs({'Game','Map','Fractal'}) do scan(ns,_G[ns] or {}) end
            for ns,t in pairs(LuaTypes) do scan(ns,t) end
            function CL10CheckUnlisted()
                for i=CL10Next,math.min(CL10Next+99,#CL10Inventory) do
                    local row=CL10Inventory[i];local ok,err=pcall(row.f)
                    assert(not ok and err:find('AI-progress',1,true),row.name..': '..tostring(err))
                    CL10AIRefused[#CL10AIRefused+1]=row.name
                end
                CL10Next=CL10Next+100
            end''')
        refused=';'.join('do local ok,err=pcall(function() return '+e+' end);assert(not ok and err:find("AI-progress",1,true)) end' for e in expressions(16))
        core.execute('CL10Progress=0;function CL10ProgressUI(json) CL10CheckUnlisted();'+refused+';CL10Progress=CL10Progress+1 end')
        core.lua.lua_getfield(core.state,-10002,b'CL10ProgressUI')
        core.checked(core.dll.civ5core_lua_set_ai_progress(core.handle,core.state,-1));core.lua.lua_settop(core.state,0)
        reply=core.json('end_turn_interactive',90000)
        for speaker in (9,16):
            assert reply['status']=='pending_decision' and reply['legal']['diplomacy']['from']==speaker
            row=dict(speaker=speaker,pending=reply,reads=[],
                scratch=core.execute('local d=UI.GetScratchDeal();return {items=d:GetNumItems(),from=d:GetFromPlayer(),to=d:GetToPlayer()}',1)[0])
            report['decisions'].append(row)
            ops=core.json('pending_lua_operations')
            assert set(ops['cache_reads'])==set(CACHE) and not set(ops['reads']) & set(CACHE)
            ops['reads']+=CACHE
            row['unlisted_native_refusals']=native_refusals(core,ops)
            for index,expression in enumerate(expressions(speaker),1):
                label=f'p{speaker}_r{index}'
                before=snapshot(label+'_before')
                value=core.execute('return tostring('+expression+')',1)[0]
                after=snapshot(label+'_after')
                row['reads'].append(dict(index=index,call=CACHE[index-1],expression=expression,value=value,
                    **difference(before,after,out/(label+'-diff.json'))))
            seq=core.json('legal_commands')['next_sequence']
            row['invalid_request']=f'1 {seq} 128 diplomacy 0 -1 diplomacy_choice {speaker} 99 -'
            row['invalid_reply']=core.json('submit',row['invalid_request'].encode())
            assert row['invalid_reply']['status']=='rejected',row['invalid_reply']
            assert after.read_bytes()==(out/'core'/f'state_step_{seq}.bin').read_bytes()
            core.execute('function CL10Answer() '+('UI.RequestLeaveLeader()' if speaker==9 else
                'UI.GetScratchDeal():ClearItems();Players[16]:DoTradeScreenClosed(true);UI.SetOfferTradeRepeatCount(0);UI.RequestLeaveLeader()')+' end')
            ok,error=core.respond('CL10Answer');assert ok,error
            row['answer_request']=json.loads((out/'core/core_requests.jsonl').read_text().splitlines()[-1])['request']
            reply=core.json('end_turn_interactive',90000)
        report['final']=reply;assert reply['turn']==129
        report['progress_refusals']=core.execute('return CL10Progress',1)[0];assert report['progress_refusals']>0
        report['progress_unlisted_refusals']=core.execute('assert(#CL10AIRefused==#CL10Inventory and #CL10Inventory>1000);return CL10AIRefused',1)[0]
        errors=[]
        while True:
            batch=core.json('drain_events')
            if not batch:break
            errors += [r for r in batch if r['name']=='CL8.AIProgressError']
        assert not errors,errors
        core.close()
        report['replay']=replay(out,save,mods,report)
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();assert cl3.info(save)==report['input'];cl3.write(out/'run.json',report)
    print('PASS',args.name)


if __name__=='__main__':main()
