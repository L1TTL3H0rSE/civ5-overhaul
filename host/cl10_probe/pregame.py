"""Actual loaded PreGame values, all unlisted refusals, pending/progress/choice."""
import argparse
import ctypes as c
import os
from pathlib import Path
from common import ROOT, WORK, BUNDLE, cl3, configure, gate, disk_wait
from host.cl8_probe.pending import Client, native_refusals

READS = '''function CL10Reads()
 local rows={}
 for p=0,43 do
  rows[#rows+1]={player=p,leader=PreGame.GetLeaderName(p),civ=PreGame.GetCivilization(p),
    color=PreGame.GetCivilizationColor(p),description=PreGame.GetCivilizationShortDescription(p)}
 end
 return {slots=rows,speed=PreGame.GetGameSpeed(),internet=PreGame.IsInternetGame(),
    multiplayer=PreGame.IsMultiplayerGame(),victory=PreGame.IsVictory(0)}
end
function CL10Refusals()
 local allowed={GetCivilization=true,GetCivilizationColor=true,GetCivilizationShortDescription=true,
   GetGameSpeed=true,GetLeaderName=true,IsInternetGame=true,IsMultiplayerGame=true,IsVictory=true}
 local args={GetGameOption={0},GetMapOption={'missing'}}
 local rows={}
 for name,f in pairs(PreGame) do if type(f)=='function' and not allowed[name] then
   local ok,err=pcall(f,unpack(args[name] or {0}))
   assert(not ok and err:find('core calls cannot reenter',1,true),name..': '..tostring(err))
   rows[#rows+1]=name
 end end
 table.sort(rows);assert(#rows==39,#rows);return rows
end'''


class Probe(Client):
    def __init__(self,bundle,out):
        super().__init__(bundle,out)
        for name in ('pregame','locale','hud_ui','choices','city_select'):
            cl3.signature(self.dll,'civ5core_lua_install_'+name,c.c_int,[c.c_uint64,c.c_void_p])
        cl3.signature(self.dll,'civ5core_lua_set_ai_progress',c.c_int,[c.c_uint64,c.c_void_p,c.c_int])
        for name in ('pregame','begin_mandatory_choice','choice_lua_operations'):
            cl3.signature(self.dll,'civ5core_'+name,c.c_char_p,[c.c_uint64])

    def json(self,name,*args):
        if name in ('submit','end_turn_interactive','begin_mandatory_choice'):
            disk_wait('CL10 core '+name,self.out/'disk-gates.jsonl')
        return super().json(name,*args)

    def open(self,directory,save,mods):
        result=super().open(directory,save,mods)
        for name in ('hud_ui','pending','locale','pregame','city_select')+ (('choices',) if getattr(self,'mandatory',False) else ()):
            self.checked(getattr(self.dll,'civ5core_lua_install_'+name)(self.handle,self.state))
        self.execute(READS)
        return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);parser.add_argument('--mandatory',action='store_true')
    args=parser.parse_args();configure();cl3.WORK=WORK/'inputs'
    os.environ['CIV5_STATE_DUMP']='1'
    if args.mandatory:os.environ['CIV5_CL9_LAB_CASE']='policy'
    else:os.environ.pop('CIV5_CL9_LAB_CASE',None)
    out=WORK/args.name;out.mkdir()
    save=ROOT/'host/work/cl3'/('astra-cl0-20261010.Civ5Save' if args.mandatory else cl3.SAVE)
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),mandatory_marked_copy=args.mandatory,
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5core64.dll','CvGameCore_Expansion2.dll','civ5host64.exe','r1_lua.dll')])
    core=Probe(BUNDLE.resolve(),out)
    core.mandatory=args.mandatory
    try:
        report['load']=core.open(out/'core',save,mods)
        report['idle']=core.execute('return CL10Reads()',1)[0]
        # Compare installed scalar providers with the independent copied ICvPreGame1 aggregate.
        native=core.json('pregame')
        assert report['idle']['multiplayer']==native['multiplayer'] and report['idle']['internet']==native['internet']
        for value,slot in zip(report['idle']['slots'],native['slots']):
            assert value['civ']==slot['civilization']
        report['aggregate_comparison']='PASS'
        if args.mandatory:
            report['pending']=core.json('begin_mandatory_choice')
            assert report['pending']['decision_kind']=='mandatory_choice'
            report['values']=core.execute('return CL10Reads()',1)[0]
            assert report['idle']==report['values']
            report['refusals']=core.execute('return CL10Refusals()',1)[0]
        else:
            core.execute('''CL10Progress={};function CL10ProgressUI(json)
              local values=CL10Reads();local refused=CL10Refusals()
              assert(type(Players[0]:IsTurnActive())=='boolean')
              assert(type(Players[0]:GetDominantPolicyBranchForTitle())=='number')
              assert(type(Game.IsNetworkMultiPlayer())=='boolean')
              for _,f in ipairs({function() Players[0]:ChangeGold(1) end,
                 function() Game.DoControl(0) end,function() UI.RebroadcastNotifications() end}) do
                local ok,err=pcall(f);assert(not ok and type(err)=='string') end
              CL10Progress[#CL10Progress+1]={values=values,refused=refused}
            end''')
            core.lua.lua_getfield(core.state,-10002,b'CL10ProgressUI')
            core.checked(core.dll.civ5core_lua_set_ai_progress(core.handle,core.state,-1));core.lua.lua_settop(core.state,0)
            reply=core.json('end_turn_interactive',90000);report['decisions']=[]
            for speaker,state in ((9,12),(16,4)):
                assert reply['status']=='pending_decision' and reply['legal']['diplomacy']['from']==speaker
                before=out/'core'/('state_step_'+str(reply['id'])+'.bin')
                before_bytes=before.read_bytes()
                values=core.execute('return CL10Reads()',1)[0];assert values==report['idle']
                refused=core.execute('return CL10Refusals()',1)[0]
                native_refused=native_refusals(core,core.json('pending_lua_operations'),cl10=True)
                legal=core.json('legal_commands');seq=legal['next_sequence']
                rejection=core.json('submit',f'1 {seq} 128 diplomacy 0 -1 diplomacy_choice {speaker} 99 -'.encode())
                assert rejection['status']=='rejected',rejection
                after=out/'core'/('state_step_'+str(seq)+'.bin')
                assert before_bytes==after.read_bytes(),'read-only providers changed serialized state'
                report['decisions'].append(dict(speaker=speaker,state=state,values=values,refused=refused,
                    native_refusals=native_refused,bytes_equal=True,before=cl3.info(before),after=cl3.info(after)))
                core.execute('function CL10Answer() '+('UI.RequestLeaveLeader()' if speaker==9 else
                    'UI.GetScratchDeal():ClearItems();Players[16]:DoTradeScreenClosed(true);UI.SetOfferTradeRepeatCount(0);UI.RequestLeaveLeader()')+' end')
                result,error=core.respond('CL10Answer');assert result,error
                reply=core.json('end_turn_interactive',90000)
            report['final']=reply
            report['progress']=core.execute('return CL10Progress',1)[0]
            assert report['progress'] and all(r['values']==report['idle'] for r in report['progress'])
            events=[]
            while True:
                batch=core.json('drain_events')
                if not batch:break
                events+=batch
            assert not any(r['name']=='CL8.AIProgressError' for r in events)
            report['progress_callbacks']=len(report['progress'])
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_after']=cl3.info(save);assert report['input']==report['input_after']
        cl3.write(out/'run.json',report)
    print('PASS',args.name)


if __name__=='__main__':main()
