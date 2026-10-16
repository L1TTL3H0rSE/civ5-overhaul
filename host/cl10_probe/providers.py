"""Real idle deal/Mods DB providers and recoverable missing formatter arguments."""
import argparse
import ctypes as c
import os
import sqlite3
from common import ROOT, WORK, BUNDLE, cl3, configure, disk_wait
from pregame import Probe


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure();cl3.WORK=WORK/'inputs'
    os.environ.update(CIV5_STATE_DUMP='1',CIV5_CL10_READ_LAB='1',CIV5_CL8_HOOK_LAB='1');os.environ.pop('CIV5_CL9_LAB_CASE',None)
    out=WORK/args.name;out.mkdir();save=ROOT/'host/work/cl3'/cl3.SAVE
    mods=out/'mods.json';registry=cl3.registry(save);cl3.write(mods,registry)
    properties=out/'properties.db';bad=out/'wrong-activation.db'
    for path in (properties,bad):
        with sqlite3.connect(path) as db:
            db.executescript('CREATE TABLE Mods(ModID TEXT,Version INTEGER,Activated INTEGER);CREATE TABLE ModProperties(ModID TEXT,Version INTEGER,Name TEXT,Value TEXT);')
            for m in registry['mods']:db.execute('INSERT INTO Mods VALUES(?,?,?)',(m['id'],m['version'],int(path==properties)))
            db.execute('INSERT INTO Mods VALUES(?,?,1)',('11111111-1111-1111-1111-111111111111',7))
            mod=registry['mods'][0]
            db.executemany('INSERT INTO ModProperties VALUES(?,?,?,?)',[
                (mod['id'],mod['version'],'CL10-real-property','1'),
                (mod['id'],mod['version']+100,'CL10-wrong-version','1'),
                ('00000000-0000-0000-0000-000000000000',1,'CL10-inactive','1'),
                ('11111111-1111-1111-1111-111111111111',7,'CL10-ui-only','1'),
                (mod['id'],mod['version'],"quote'property","value'1")])
        # sqlite connection context commits but does not close.
        db.close()
    report=dict(status='RUNNING',input=cl3.info(save),properties=cl3.info(properties),marked_properties=True,
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=Probe(BUNDLE.resolve(),out)
    cl3.signature(core.dll,'civ5core_lua_install_mod_properties',c.c_int,[c.c_uint64,c.c_void_p,c.c_char_p])
    cl3.signature(core.dll,'civ5core_cl10_probe_snapshot',c.c_int,[c.c_uint64,c.c_char_p])
    for name,rest,result in [('lua_connect_gameevents',[c.c_void_p],c.c_int),
        ('lua_disconnect_gameevents',[],c.c_int),('cl8_probe_hooks',[c.c_int],c.c_char_p)]:
        cl3.signature(core.dll,'civ5core_'+name,result,[c.c_uint64,*rest])
    def snap(label):
        disk_wait('provider snapshot',out/'disk-gates.jsonl')
        core.checked(core.dll.civ5core_cl10_probe_snapshot(core.handle,label.encode()))
        return out/'core'/('state_cl10_'+label+'.bin')
    try:
        report['load']=core.open(out/'core',save,mods)
        core.execute('Modding={CL10Preserved=function() return 17 end}')
        assert not core.dll.civ5core_lua_install_mod_properties(core.handle,core.state,cl3.encoded(bad))
        report['activation_refusal']=core.dll.civ5core_last_error().decode();assert 'activation omits' in report['activation_refusal']
        core.checked(core.dll.civ5core_lua_install_mod_properties(core.handle,core.state,cl3.encoded(properties)))
        assert not core.dll.civ5core_lua_install_mod_properties(core.handle,core.state,cl3.encoded(properties))
        before=snap('providers_before')
        report['idle']=core.execute('''
            assert(Modding.CL10Preserved()==17)
            assert(Modding.AnyActivatedModsContainPropertyValue('CL10-real-property','1'))
            assert(Modding.AnyActivatedModsContainPropertyValue('CL10-ui-only','1'))
            assert(Modding.AnyActivatedModsContainPropertyValue('CL10-real-property',1))
            assert(Modding.AnyActivatedModsContainPropertyValue("quote'property","value'1"))
            assert(Locale.ToUpper('Abc i 019 [Color]')=='ABC I 019 [COLOR]')
            assert(Locale.ToLower('AbC I 019 [ICON]')=='abc i 019 [icon]')
            assert(Locale.ToUpper('')=='' and Locale.ToLower('')=='')
            assert(Locale.ToUpper(123)=='123')
            assert(Locale.ToUpper('TXT_KEY_CIV_ROME_SHORT_DESC')=='ROME')
            assert(Locale.ToLower('TXT_KEY_CIV_ROME_SHORT_DESC')=='rome')
            for _,name in ipairs({'CL10-wrong-version','CL10-inactive','CL10-absent','cl10-real-property',''}) do
                assert(not Modding.AnyActivatedModsContainPropertyValue(name,'1')) end
            local deals={}
            for p=0,63 do local to=UI.HasMadeProposal(p);assert(type(to)=='number' and to>=-1 and to<64)
                local count=0
                for q=0,63 do local exists=UI.ProposedDealExists(p,q);assert(type(exists)=='boolean')
                    if exists then count=count+1 end;if to==q then assert(exists) end end
                if to==-1 then assert(count==0) end;deals[#deals+1]={from=p,to=to,count=count}
            end
            local missing={Locale.ConvertTextKey('TXT_KEY_AT_WAR_WITH','Monaco')}
            assert(#missing==1 and type(missing[1])=='string' and missing[1]=='')
            assert(Locale.ConvertTextKey('prefix {1_Name} suffix')=='')
            assert(Locale.ConvertTextKey('prefix {2_Name} suffix','given')=='')
            assert(Locale.ConvertTextKey('prefix {1_Name} suffix','given')=='prefix given suffix')
            assert(Locale.ConvertTextKey('{TXT_KEY_AT_WAR_WITH}','Monaco')=='')
            assert(Locale.ConvertTextKey('{TXT_KEY_AT_WAR_WITH << {2_Name}}','Monaco')=='')
            assert(Locale.ToNumber(1234.5,'#,##0.0')=='1,234.5')
            return {deals=deals,missing=missing}
        ''',1)[0]
        report['refusals']=core.execute('''local calls={
            function() UI.HasMadeProposal() end,function() UI.HasMadeProposal(-1) end,
            function() UI.HasMadeProposal(64) end,function() UI.HasMadeProposal(1.5) end,
            function() UI.HasMadeProposal(true) end,function() UI.HasMadeProposal('0') end,
            function() UI.ProposedDealExists(0) end,function() UI.ProposedDealExists(0,-1) end,
            function() UI.ProposedDealExists(0,0,0) end,
            function() Modding.AnyActivatedModsContainPropertyValue('CL10-real-property',true) end,
            function() Modding.AnyActivatedModsContainPropertyValue({},'1') end,
            function() Modding.AnyActivatedModsContainPropertyValue('missing') end,
            function() Locale.ConvertTextKey(false) end,function() Locale.ConvertTextKey('x',{}) end,
            function() Locale.ToNumber(0/0) end,function() Locale.ToNumber(1,'invalid') end}
            local errors={};for i,f in ipairs(calls) do local ok,err=pcall(f);assert(not ok and type(err)=='string');errors[i]=err end
            return errors''',1)[0]
        report['case_scope']='CL-C4O-CASE ASCII after native text-key resolution; exact historical Unicode tables unavailable'
        report['case_refusals']=core.execute('''local errors={}
            for _,text in ipairs({'Привет','é','é','İ','ß'}) do
                for _,f in ipairs({Locale.ToUpper,Locale.ToLower}) do
                    local ok,err=pcall(f,text);assert(not ok and type(err)=='string')
                    errors[#errors+1]={input=text,error=err}
                end
            end
            for _,f in ipairs({function() Locale.ToUpper(false) end,function() Locale.ToLower({}) end,
                function() Locale.ToUpper() end,function() Locale.ToLower('a','b') end,
                function() Locale.ToUpper('a'..string.char(0)..'b') end}) do
                local ok,err=pcall(f);assert(not ok and type(err)=='string');errors[#errors+1]={error=err}
            end;return errors''',1)[0]
        after=snap('providers_after');assert before.read_bytes()==after.read_bytes()
        report['raw_bytes_equal']=True
        core.execute('''CL10ProviderCalls=0;function CL10IdleRefusals()
            for _,f in ipairs({function() UI.HasMadeProposal(0) end,
                function() UI.ProposedDealExists(0,9) end,
                function() Modding.AnyActivatedModsContainPropertyValue('CL10-real-property','1') end}) do
                local ok,err=pcall(f);assert(not ok and type(err)=='string');CL10ProviderCalls=CL10ProviderCalls+1
            end;return true end''')
        core.execute((ROOT/'host/cl8_probe/gameevents.lua').read_text())
        core.checked(core.dll.civ5core_lua_connect_gameevents(core.handle,core.state))
        core.execute('GameEvents.CL8Fixture.Add(CL10IdleRefusals)')
        report['hook']=core.json('cl8_probe_hooks',1)
        report['hook_refusals']=core.execute('return CL10ProviderCalls',1)[0]
        assert report['hook_refusals']==15
        core.checked(core.dll.civ5core_lua_disconnect_gameevents(core.handle))
        core.execute('CL10ProviderCalls=0')
        core.lua.lua_getfield(core.state,-10002,b'CL10IdleRefusals')
        core.checked(core.dll.civ5core_lua_set_ai_progress(core.handle,core.state,-1));core.lua.lua_settop(core.state,0)
        report['pending']=core.json('end_turn_interactive',90000)
        report['progress_refusals']=core.execute('return CL10ProviderCalls',1)[0]
        assert report['progress_refusals']>0
        report['pending_refusals']=core.execute('''local errors={};for i,f in ipairs({
            function() UI.HasMadeProposal(0) end,function() UI.ProposedDealExists(0,9) end,
            function() Modding.AnyActivatedModsContainPropertyValue('CL10-real-property','1') end}) do
            local ok,err=pcall(f);assert(not ok and err:find('core calls cannot reenter',1,true));errors[i]=err end
            assert(Locale.ConvertTextKey('TXT_KEY_AT_WAR_WITH','Monaco')=='')
            assert(Locale.ToUpper('TXT_KEY_CIV_ROME_SHORT_DESC')=='ROME');return errors''',1)[0]
        assert not core.dll.civ5core_lua_install_mod_properties(core.handle,core.state,cl3.encoded(properties))
        report['pending_install_refusal']=core.dll.civ5core_last_error().decode()
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();assert cl3.info(save)==report['input'] and cl3.info(properties)==report['properties']
        cl3.write(out/'run.json',report)
    print('PASS',args.name)


if __name__=='__main__':main()
