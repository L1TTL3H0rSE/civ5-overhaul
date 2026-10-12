"""Real loaded-core localization calls for the CL6 435-source grammar audit."""
import argparse
import ctypes as c
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core


class Argument(c.Structure):
    _fields_=[('type',c.c_uint32),('integer',c.c_int64),('decimal',c.c_double),('text',c.c_char_p)]


def argument(value,kind=None):
    if isinstance(value,str): return Argument(4,0,0,value.encode('utf-8'))
    if isinstance(value,int): return Argument(1 if kind is None else kind,value,0,None)
    return Argument(3 if kind is None else kind,0,value,None)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--worker',action='store_true')
    args=parser.parse_args();out=args.out.resolve();bundle=args.bundle.resolve()
    assert c.sizeof(Argument)==32 and [getattr(Argument,n).offset for n in ('type','integer','decimal','text')]==[0,8,16,24]
    assert (ROOT/'host/work/cl7').resolve() in out.parents and not out.exists()
    out.mkdir(parents=True)
    if not args.worker:
        start=time.perf_counter();target=out/'native'
        with (out/'process.log').open('wb') as log:
            child=subprocess.Popen([sys.executable,__file__,'--bundle',str(bundle),'--out',str(target),'--worker'],stdout=log,stderr=subprocess.STDOUT)
            code=child.wait()
        report=cl3.read(target/'run.json') if (target/'run.json').exists() else dict(status='FAIL',cases=[],error='No worker receipt')
        if code or report['status']!='PASS':report.update(status='FAIL',error=report.get('error') or 'Native formatter worker did not finish PASS with exit 0')
        report.update(exit=code,pid=child.pid,seconds=time.perf_counter()-start)
        if report.get('input'):report['input_unchanged']=cl3.info(report['input']['path'])==report['input']
        if not report.get('input_unchanged'):report.update(status='FAIL',error='Formatter input preservation not verified')
        cl3.write(out/'run.json',report);print(report['status'],len(report['cases']),'real localization calls',report.get('error'),flush=True)
        return int(report['status']!='PASS')
    os.environ.update(cl3.ENVIRONMENT,CIV5_CL7_ROOT='D:/civ5-cl7-20261012',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    for key in ('CIV5_CL7_LAB_CASE','CIV5_CL5_LAB_CASE','CIV5_R12_LAB_SCRIPT','CIV5_R12_LAB_CASE','CIV5_CL6_SELECTION_LAB'): os.environ.pop(key,None)
    audit_path=ROOT/'host/work/cl6/localization-audit.json';audit=cl3.read(audit_path)
    cl3.require(audit['source_count']==435,'owner source audit count differs')
    save=cl3.WORK/cl3.SAVE;mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),audit=cl3.info(audit_path),source_count=435,cases=[],
                binaries=[cl3.info(bundle/n) for n in ('civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=None;cl3.write(out/'run.json',report)
    try:
        core=Core(bundle,out);report['load']=core.open(out/'core',save,mods)
        localize=cl3.signature(core.dll,'civ5core_localize',c.c_char_p,[c.c_uint64,c.c_char_p,c.POINTER(Argument),c.c_uint32,c.c_int])
        def check(key,values,expected,form=1,kind=None):
            argv=(Argument*len(values))(*(argument(v,kind) for v in values))
            output=localize(core.handle,key.encode('utf-8'),argv,len(values),form)
            core.checked(output is not None);actual=output.decode('utf-8')
            report['cases'].append(dict(key=key,arguments=values,kind=kind,form=form,actual=actual,expected=expected,status='PASS' if actual==expected else 'FAIL'))
            cl3.write(out/'run.json',report);cl3.require(actual==expected,'localization mismatch: '+repr((key,values,actual,expected)))
        check('{1:number}',[9223372036854775807],'9,223,372,036,854,775,807')
        check('{1:number}',[-9223372036854775808],'-9,223,372,036,854,775,808')
        check('{1:number #}',[2147483647],'2147483647',kind=0)
        check('{1:number "#,##0.00"}',[9007199254740993],'9,007,199,254,740,993.00')
        patterns={
            'number':('1,234.375','-1,234.375'),
            'number #':('1234','-1234'),
            'number "#,###"':('1,234','-1,234'),
            'number "#.##"':('1234.38','-1234.38'),
            'number #.#':('1234.4','-1234.4'),
            'number #.##':('1234.38','-1234.38'),
            'number "\'(+\'#,###\')\';\'[COLOR:255:60:60:255](-\'#,###\')\'"':('(+1,234)','[COLOR:255:60:60:255](-1,234)'),
            'number "\'+\'##.##;\'-\'##.##"':('+1234.38','-1234.38'),
            'number "\'+\'##;\'-\'##"':('+1234','-1234'),
            'number "\'+\'#,###\'[ICON_GOLD]\';\'[COLOR:255:60:60:255]-\'#,###\'[ICON_GOLD]\'"':('+1,234[ICON_GOLD]','[COLOR:255:60:60:255]-1,234[ICON_GOLD]'),
            'number "\'-\'##;\'+\'##"':('-1234','+1234'),
            'number "\'[COLOR_POSITIVE_TEXT]\'#,##0.00;\'[COLOR_NEGATIVE_TEXT]-\'#,##0.00"':('[COLOR_POSITIVE_TEXT]1,234.38','[COLOR_NEGATIVE_TEXT]-1,234.38'),
            'number \\"\'+\'##;\'[COLOR_RED]-\'##\\"':('+1234','[COLOR_RED]-1234')}
        reached=[r for r in audit['transforms'] if r['source_reachable_tags'] or r['source_literals']]
        for row in reached:
            transform=row['transform']
            if not transform.startswith('number'): continue
            cl3.require(transform in patterns and patterns[transform] is not None,'unlisted reached number pattern '+repr(transform))
            for value,expected in zip((1234.375,-1234.375),patterns[transform]): check('{1:'+transform+'}',[value],expected)
        check('{1:number #.##}',[12.5],'12.5',kind=2)
        check('{1}',[1234.375],'1234.375')
        check('{1:number "0.00"}',[0.0],'0.00')
        for kind in (2,3):
            check('{1:number}',[-0.0],'-0',kind=kind)
            check('{1:number "\'+\'##;\'-\'##"}',[-0.0],'-0',kind=kind)
        check('{1:plural 0?none; 1?one; 2?two; other?{1} items;}',[0],'none')
        check('{1:plural 0?none; 1?one; 2?two; other?{1} items;}',[1],'one')
        check('{1:plural 0?none; 1?one; 2?two; other?{1} items;}',[2],'two')
        check('{1:plural 0?none; 1?one; 2?two; other?{1} items;}',[7],'7 items')
        check('{1:plural 1?is; 2?are;}',[0],'are')
        check('{1:plural 1?once; 2?twice; other?{1_Num} times;}',[3],'3 times')
        check('{1} / {1:plural 1?one; other?other;}',[''],' / other')
        plural_forms=[r for r in reached if r['transform'].startswith('plural ')]
        for row in plural_forms:
            transform=row['transform']
            branches=dict(re.findall(r'(?:^|;\s*)(0|1|2|other)\?([^;]*)(?=;)',transform[7:]))
            cl3.require(branches and set(branches)<={'0','1','2','other'},'unmeasured plural selector '+transform)
            for value in (0,1,2,3,-1):
                selected=branches.get(str(value),branches.get('other',branches.get('2','')))
                expected=selected.replace('{1_Num}',str(value)).replace('{1}',str(value)).replace('{2}','17')
                cl3.require('{' not in expected and '}' not in expected,'unmeasured nested plural expression '+selected)
                check('{1:'+transform+'}',[value,17],expected)
        database=sqlite3.connect((ROOT/'host/work/cl7/localization.db').resolve().as_uri()+'?mode=ro',uri=True)
        for key,text in database.execute("SELECT Tag,Text FROM Language_en_US WHERE Plurality='1|2' ORDER BY Tag"):
            for form,expected in enumerate(text.split('|'),1): check(key,[],expected,form)
        feminine=database.execute("SELECT Tag,Text FROM Language_en_US WHERE Gender='feminine' AND instr(Text,'{')=0 ORDER BY Tag LIMIT 1").fetchone()
        check('{1:gender masculine?he; feminine?she; other?it;}',[feminine[0]],'she')
        check('{1:gender *:an?an; other?a;}',['TXT_KEY_SPECIALIST_ARTIST'],'an')
        check('TXT_KEY_GRAMMAR_A_AN',['TXT_KEY_SPECIALIST_ARTIST'],'an Artist')
        for gender,prefix in (('neuter:an','an '),('neuter:the','the '),('neuter:no_article',''),('feminine','a ')):
            key,text=database.execute("SELECT Tag,Text FROM Language_en_US WHERE Gender=? AND instr(Text,'{')=0 AND instr(Text,'|')=0 ORDER BY Tag LIMIT 1",(gender,)).fetchone()
            check('TXT_KEY_GRAMMAR_A_AN',[key],prefix+text)
            check('{1:gender *:an?an; other?a;}',[key],'an' if gender=='neuter:an' else 'a')
        check('TXT_KEY_TIME_BC',[800],'800 BC',kind=0)
        report['date']=core.execute('return Game.GetTurnString()',1)[0];cl3.require(report['date']=='800 BC','native date regression')
        for bad in (Argument(0,2147483648,0,None),Argument(2,0,1e300,None),Argument(3,0,float('nan'),None),Argument(9,0,0,None),Argument(4,0,0,None)):
            cl3.require(localize(core.handle,b'{1}',c.byref(bad),1,1) is None,'invalid typed argument accepted')
        cl3.require(localize(core.handle,b'TXT_KEY_SPECIALIST_ARTIST',None,0,3) is None,'missing string form accepted')
        check('TXT_KEY_SPECIALIST_ARTIST',[],'Artists',2)
        report['argument_refusals']='PASS';report['reached_number_forms']=len([r for r in reached if r['transform'].startswith('number')])
        report['reached_plural_forms']=len(plural_forms);report['reached_gender_forms']=len([r for r in reached if r['transform'].startswith('gender ')])
        report['limits']=['Only the loaded en_US profile is qualified.', 'Dynamic key/form construction remains CL7-40 NOT RUN.',
                          'Actual open-core calls and source grammar are measured; original executable conformance is not claimed.']
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        if core: core.close()
        report['input_unchanged']=cl3.info(save)==report['input'];cl3.write(out/'run.json',report)
    print('PASS',len(report['cases']),'real localization calls',flush=True)


if __name__=='__main__': raise SystemExit(main())
