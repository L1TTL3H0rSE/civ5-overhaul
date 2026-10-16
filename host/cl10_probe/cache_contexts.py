"""Audited cache reads: mandatory UI effect and synchronous-hook refusal."""
import argparse
import ctypes as c
import os
from common import ROOT,WORK,BUNDLE,cl3,configure,disk_wait
from pregame import Probe
from cache import CACHE,expressions,difference
from host.cl9_probe.choices import refusal_inventory


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure();cl3.WORK=WORK/'inputs'
    os.environ.update(CIV5_STATE_DUMP='1',CIV5_CL10_READ_LAB='1',CIV5_CL8_HOOK_LAB='1',CIV5_CL9_LAB_CASE='policy')
    out=WORK/args.name;out.mkdir();save=ROOT/'host/work/cl3/astra-cl0-20261010.Civ5Save'
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),marked_mandatory_copy='policy',reads=[],
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=Probe(BUNDLE.resolve(),out);core.mandatory=True
    for name,rest,result in [('cl10_probe_snapshot',[c.c_char_p],c.c_int),
        ('lua_connect_gameevents',[c.c_void_p],c.c_int),('lua_disconnect_gameevents',[],c.c_int),
        ('cl8_probe_hooks',[c.c_int],c.c_char_p)]:
        cl3.signature(core.dll,'civ5core_'+name,result,[c.c_uint64,*rest])
    def snap(label):
        disk_wait('mandatory cache snapshot',out/'disk-gates.jsonl')
        core.checked(core.dll.civ5core_cl10_probe_snapshot(core.handle,label.encode()))
        return out/'core'/('state_cl10_'+label+'.bin')
    try:
        report['load']=core.open(out/'core',save,mods)
        core.execute((ROOT/'host/cl8_probe/gameevents.lua').read_text())
        core.checked(core.dll.civ5core_lua_connect_gameevents(core.handle,core.state))
        body=';'.join('do local ok,err=pcall(function() return '+expression+' end);assert(not ok and err:find("synchronous GameEvents",1,true));CL10Refused=CL10Refused+1 end' for expression in expressions(9))
        core.execute('CL10Refused=0;GameEvents.CL8Fixture.Add(function() '+body+';return true end)')
        report['hook']=core.json('cl8_probe_hooks',1)
        report['hook_refusals']=core.execute('return CL10Refused',1)[0];assert report['hook_refusals']==5*len(CACHE)
        core.checked(core.dll.civ5core_lua_disconnect_gameevents(core.handle))
        report['pending']=core.json('begin_mandatory_choice');assert report['pending']['decision_kind']=='mandatory_choice'
        ops=core.json('choice_lua_operations')
        assert set(ops['cache_reads'])==set(CACHE) and not set(ops['reads']) & set(CACHE)
        report['native_refusals']=refusal_inventory(core,ops,cl10=True)
        report['pregame_refusals']=core.execute('return CL10Refusals()',1)[0]
        # Mandatory popups retain native objects obtained before opening the UI.
        # GetScratchDeal itself is not in the CL9 mandatory UI allow-list.
        for index,expression in enumerate(expressions(9),1):
            expression=expression.replace('UI.GetScratchDeal()','CL5Deal')
            before=snap('choice_r'+str(index)+'_before')
            value=core.execute('return tostring('+expression+')',1)[0]
            after=snap('choice_r'+str(index)+'_after')
            report['reads'].append(dict(call=CACHE[index-1],expression=expression,value=value,
                **difference(before,after,out/('choice_r'+str(index)+'-diff.json'))))
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();assert cl3.info(save)==report['input'];cl3.write(out/'run.json',report)
    print('PASS',args.name)


if __name__=='__main__':main()
