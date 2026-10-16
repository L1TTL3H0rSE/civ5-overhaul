"""All C7c case vectors through the native formatter; real attached Lua and refusals."""
import argparse
import ctypes as c
import json
import os
import sqlite3
import time
from common import ROOT, WORK, BUNDLE, STORAGE, cl3, configure, copy, gate
from host.cl10_probe.pregame import Probe
from host.cl7_probe.localization import Argument, argument
from generate_case import read, convert


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure()
    out=(WORK/args.name).resolve();out.mkdir()
    report=dict(status='RUNNING',copies=[],vectors=[],additional=[],lua=[],started=time.time())
    for name in ('modded.db','localization.db'):
        copy(WORK/'inputs'/name,out/'inputs'/name,report['copies'])
    with sqlite3.connect(out/'inputs/localization.db') as db:
        db.execute("INSERT INTO Language_en_US(Tag,Text) VALUES('TXT_KEY_SYNTHETIC',?)",('Рим',))
    db.close()
    report['marked_text_database']=cl3.info(out/'inputs/localization.db')
    cl3.WORK=out/'inputs'
    save=WORK/'inputs'/cl3.SAVE
    report['input']=cl3.info(save)
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    core=Probe(BUNDLE.resolve(),out)
    try:
        report['load']=core.open(out/'core',save,mods)
        mod_fault=cl3.signature(core.dll,'civ5core_cl11_probe_mod_sql_fault',c.c_int,[c.c_uint64,c.c_int])
        assert not mod_fault(core.handle,0)
        report['mod_lab_disabled_refused']=core.dll.civ5core_last_error().decode()
        assert 'lab is disabled' in report['mod_lab_disabled_refused']
        kernel=c.WinDLL('kernel32',use_last_error=True)
        kernel.GetModuleHandleW.restype=c.c_void_p
        kernel.GetModuleHandleW.argtypes=[c.c_wchar_p]
        handle=kernel.GetModuleHandleW(str(BUNDLE.resolve()/'CvGameCore_Expansion2.dll'))
        assert handle
        native=c.CDLL('borrowed own gamecore',handle=handle)
        localize=cl3.signature(native,'Civ5CL11CaseProbe',c.c_char_p,[c.c_char_p,c.POINTER(Argument),c.c_uint32,c.c_int,c.c_char_p])
        public=cl3.signature(core.dll,'civ5core_localize',c.c_char_p,[c.c_uint64,c.c_char_p,c.POINTER(Argument),c.c_uint32,c.c_int])
        report['lab_disabled_refused']=localize(b'{1: upper}',(Argument*1)(argument('a')),1,1,b'en_US') is None
        assert report['lab_disabled_refused']
        os.environ['CIV5_CL11_CASE_LAB']='1'
        def check(mode,text,locale,expected,identity,target):
            argv=(Argument*1)(argument(text))
            pattern=('{1: '+mode+'}').encode()
            actual=localize(pattern,argv,1,1,locale.encode())
            target.append(dict(id=identity,mode=mode,locale=locale,input_utf8=text.encode().hex(),
                               actual_utf8=actual.hex() if actual is not None else None,expected_utf8=expected.encode().hex(),
                               status='PASS' if actual==expected.encode() else 'FAIL'))
            assert actual==expected.encode(),target[-1]
            if locale=='en_US':
                assert public(core.handle,pattern,argv,1,1)==actual
                source='return Locale.To'+mode.capitalize()+'('+json.dumps(text,ensure_ascii=False)+')'
                value=core.execute(source,1)[0]
                assert value==expected,(identity,value,expected)
                assert core.execute('return Locale.ConvertTextKey('+json.dumps(pattern.decode())+','+json.dumps(text,ensure_ascii=False)+')',1)[0]==expected
                report['lua'].append(identity)
        for v in cl3.read(ROOT/'client/spec/contract-vectors/c7c-case.json')['vectors']:
            inp,expected=v['input'],v['expected']
            check(inp.get('mode','upper' if inp.get('api')=='Locale.ToUpper' else 'lower'),
                  inp.get('input',inp.get('text')),inp.get('locale',inp.get('formatter_locale')),
                  expected.get('text',expected.get('result')),v['id'],report['vectors'])
        # Independent explicit context boundaries, aliases, supplementary and no-normalization checks.
        for mode,text,locale,expected in [
            ('lower',"AΣ'A",'en_US',"aσ'a"),('lower',"AΣ'",'en_US',"aς'"),
            ('lower','Σ\u0345','en_US','σ\u0345'),('lower','AΣ\u0345A','en_US','aσ\u0345a'),
            ('lower','I\u0323\u0307','TR_tr','i\u0323'),('lower','I\u0301\u0307','tr_TR','ı\u0301\u0307'),
            ('lower','I\u034f\u0307','tr_TR','ı\u034f\u0307'),('upper','i','tur_TR','İ'),
            ('upper','i','AZE-AZ','İ'),('upper','i','tricky','I'),
            ('lower','J\u0323\u0301','lit_LT','j\u0307\u0323\u0301'),
            ('lower','Į\u0300','lt_LT','į\u0307\u0300'),('lower','ÍĨ','lt_LT','i\u0307\u0301i\u0307\u0303'),
            ('upper','i\u0323\u0307','lt_LT','I\u0323'),('upper','i\u0301\u0307','lt_LT','I\u0301\u0307'),
            ('upper','i\u034f\u0307','lt_LT','I\u034f\u0307'),('upper','𐐨ßﬃ','en_US','𐐀SSFFI'),
            ('upper','აꭰ','en_US','აꭰ'),('lower','ᲐᎠ','en_US','ᲐᎠ'),
            ('upper','[color]e\u0301','en_US','[COLOR]E\u0301'),('upper','','en_US','')]:
            check(mode,text,locale,expected,'extra-'+str(len(report['additional'])+1),report['additional'])
        # Every simple/full mapping and conditional rule has native coverage, with
        # the independently traversed Python UCD evaluator as expected output.
        data=read('5.1.0');corpus=' '.join(chr(cp) for cp in sorted(data['chars']))
        report['table_corpus_codepoints']=len(data['chars'])
        for locale in ('en_US','tr_TR','az_AZ','lt_LT'):
            for mode in ('upper','lower'):
                check(mode,corpus,locale,convert(data,corpus,mode,locale),'table-'+locale+'-'+mode,report['additional'])
        report['refusals']=core.execute('''local invalid={string.char(0x80),string.char(0xc0,0xaf),
          string.char(0xc2),string.char(0xe0,0x80,0x80),string.char(0xed,0xa0,0x80),
          string.char(0xf0,0x80,0x80,0x80),string.char(0xf4,0x90,0x80,0x80),string.char(0xf5,0x80,0x80,0x80),
          'a'..string.char(0)..'b'};local errors={}
          for _,s in ipairs(invalid) do for _,f in ipairs({Locale.ToUpper,Locale.ToLower,
            function(x) return Locale.ConvertTextKey('{1: upper}',x) end}) do
            local ok,err=pcall(f,s);assert(not ok and type(err)=='string');errors[#errors+1]=err end end
          for _,f in ipairs({function() Locale.ToUpper(false) end,function() Locale.ToLower({}) end,
            function() Locale.ToUpper() end,function() Locale.ToLower('a','b') end,
            function() Locale.ToLower(string.rep('x',1048577)) end,
            function() Locale.ToUpper(string.rep(string.char(0xef,0xac,0x83),400000)) end,
            function() Locale.ToLower(string.rep(string.char(0xc4,0xb0),350000)) end,
            function() Locale.ConvertTextKey('a'..string.char(0)..'b') end}) do
            local ok,err=pcall(f);assert(not ok and type(err)=='string');errors[#errors+1]=err end
          return errors''',1)[0]
        report['pending']=core.json('end_turn_interactive',90000)
        assert report['pending']['status']=='pending_decision'
        report['pending_unicode']=core.execute("return Locale.ToUpper('Straße ﬃ 𐐨'),Locale.ToLower('ΟΣ É')",2)
        assert report['pending_unicode']==['STRASSE FFI 𐐀','ος é']
        report['binaries']=[cl3.info(BUNDLE/n) for n in ('civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();os.environ.pop('CIV5_CL11_CASE_LAB',None)
        assert cl3.info(save)==report['input']
        report['seconds']=time.time()-report['started']
        cl3.write(out/'run.json',report)
    print('PASS',len(report['vectors']),'C7c vectors;',len(report['refusals']),'refusals')


if __name__=='__main__':main()
