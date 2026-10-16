"""Loaded PreGame victories and original Locale number calls on the owner copy."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl8_probe.pending import Client
from host.cl3_probe import run as cl3
from host.cl7_probe.localization import Argument,argument


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl8')
    parser.add_argument('--cl10',action='store_true',help='explicit audited GetGameSpeed pending read; legacy default unchanged')
    args=parser.parse_args();out=args.out.resolve()
    assert (ROOT/'host/work/cl8').resolve() in out.parents and not out.exists()
    out.mkdir(); os.environ.update(cl3.ENVIRONMENT,CIV5_CL8_ROOT='D:/civ5-cl8-20261012',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save=cl3.WORK/cl3.SAVE; mods=out/'mods.json'; cl3.write(mods,cl3.registry(save)); bundle=args.bundle.resolve()
    report=dict(status='RUNNING',input=cl3.info(save),binaries=[cl3.info(bundle/n) for n in
                ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=Client(bundle,out)
    for name in ('pregame','locale'):
        cl3.signature(core.dll,'civ5core_lua_install_'+name,c.c_int,[c.c_uint64,c.c_void_p])
    cl3.signature(core.dll,'civ5core_pregame',c.c_char_p,[c.c_uint64])
    cl3.signature(core.dll,'civ5core_localize',c.c_char_p,[c.c_uint64,c.c_char_p,c.POINTER(Argument),c.c_uint32,c.c_int])
    try:
        report['load']=core.open(out/'core',save,mods)
        core.checked(core.dll.civ5core_lua_install_pending(core.handle,core.state))
        core.execute('PreGame={sentinel=17}; Locale={sentinel=23}; oldPreGame=PreGame; oldLocale=Locale')
        for name in ('pregame','locale'): core.checked(getattr(core.dll,'civ5core_lua_install_'+name)(core.handle,core.state))
        assert core.execute('return PreGame==oldPreGame,PreGame.sentinel,Locale==oldLocale,Locale.sentinel',4)==[True,17,True,23]
        rows=core.json('pregame')['victories']; report['victories']=rows
        for row in rows:
            assert core.execute('return PreGame.IsVictory('+str(row['index'])+'),Game.IsVictoryValid('+str(row['index'])+')',2)==[row['enabled']]*2
        report['victory_refusals']=[]
        for value in ('-1',str(len(rows)),'0.5','"0"','{}','nil','math.huge'):
            ok,error=core.execute('return pcall(PreGame.IsVictory,'+value+')',2)
            assert ok is False
            report['victory_refusals'].append(dict(value=value,error=error))
        cases=[(0,'0'),(12,'12'),(1000,'1,000'),(1234567,'1,234,567'),(-1234567,'-1,234,567'),
               (1234.375,'1,234'),(1234.625,'1,235'),(1000000000000,'1,000,000,000,000')]
        report['numbers']=[]
        for value,expected in cases:
            expression='Locale.ToNumber('+str(value)+',"#,##0")'
            actual=core.execute('return '+expression,1)[0]
            arg=argument(float(value)); native=core.dll.civ5core_localize(core.handle,b'{1:number #,##0}',c.byref(arg),1,1)
            assert actual==expected==native.decode(),(value,actual,native)
            report['numbers'].append(dict(call=expression,value=actual))
        assert core.execute('return Locale.ToNumber(1234.375),Locale.ConvertTextKey("TXT_KEY_CIV_ROME_SHORT_DESC")',2)==['1,234.375','Rome']
        report['number_refusals']=[]
        for arguments in ('math.huge,"#,##0"','0/0,"#,##0"','"1000","#,##0"','1,"#,#"','1,"0.0000000000"','1,"{2}"','1,{}'):
            ok,error=core.execute('return pcall(Locale.ToNumber,'+arguments+')',2)
            assert ok is False
            report['number_refusals'].append(dict(arguments=arguments,error=error))
        idle_speed=core.execute('return PreGame.GetGameSpeed()',1)[0]
        reply=core.json('end_turn_interactive',90000)
        assert reply['status']=='pending_decision' and reply['legal']['diplomacy']['from']==9
        before=core.json('observe')
        assert core.execute('return Locale.ToNumber(1234567,"#,##0"),Locale.ConvertTextKey("TXT_KEY_CIV_ROME_SHORT_DESC")',2)==['1,234,567','Rome']
        assert core.execute('return PreGame.IsVictory(0)',1)==[rows[0]['enabled']]
        if args.cl10:assert core.execute('return PreGame.GetGameSpeed()',1)==[idle_speed]
        else:assert core.execute('return pcall(PreGame.GetGameSpeed)',2)[0] is False
        assert not core.dll.civ5core_lua_install_locale(core.handle,core.state)
        arg=argument(1234.0); assert not core.dll.civ5core_localize(core.handle,b'{1:number #,##0}',c.byref(arg),1,1)
        assert core.json('observe')==before
        report['pending_locale']='PASS'; report['legacy_idle_guards']='PASS'
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error)); raise
    finally:
        core.close(); report['input_unchanged']=cl3.info(save)==report['input']; cl3.write(out/'run.json',report)
    print(report['status'],rows,flush=True)


if __name__=='__main__': main()
