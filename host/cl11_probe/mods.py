"""Real SQLite schema and prepare/bind/step failures, never false no-match results."""
import argparse
import ctypes as c
import os
import sqlite3
import time
from common import WORK,BUNDLE,cl3,configure
from host.cl10_probe.pregame import Probe


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure();cl3.WORK=WORK/'inputs'
    os.environ['CIV5_CL11_MODS_LAB']='1'
    out=(WORK/args.name).resolve();out.mkdir()
    save=WORK/'inputs'/cl3.SAVE;registry=cl3.registry(save);mods=out/'mods.json';cl3.write(mods,registry)
    report=dict(status='RUNNING',input=cl3.info(save),started=time.time(),schemas=[],faults=[])
    schemas={
        'missing':'',
        'missing-value':'CREATE TABLE ModProperties(ModID TEXT,Version INTEGER,Name TEXT)',
        'wrong-name':'CREATE TABLE ModProperties(ModID TEXT,Version INTEGER,Property TEXT,Value TEXT)',
        'wrong-type':'CREATE TABLE ModProperties(ModID TEXT,Version TEXT,Name TEXT,Value TEXT)',
        'view':'CREATE VIEW ModProperties AS SELECT 1 AS ModID,1 AS Version,1 AS Name,1 AS Value',
        'valid':'CREATE TABLE ModProperties(ModID TEXT,Version INTEGER,Name TEXT,Value TEXT)',
        'wrong-activation':'CREATE TABLE ModProperties(ModID TEXT,Version INTEGER,Name TEXT,Value TEXT)'}
    for name,sql in schemas.items():
        path=out/(name+'.db')
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE Mods(ModID TEXT,Version TEXT,Activated BOOL)')
            for m in registry['mods']:db.execute('INSERT INTO Mods VALUES(?,?,?)',(m['id'],m['version'],int(name!='wrong-activation')))
            if sql:db.execute(sql)
            if name=='valid':
                m=registry['mods'][0]
                db.execute('INSERT INTO Mods VALUES(?,?,1)',('11111111-1111-1111-1111-111111111111',7))
                db.executemany('INSERT INTO ModProperties VALUES(?,?,?,?)',[
                    (m['id'],m['version'],'property','value'),
                    (m['id'],m['version']+100,'wrong-version','value'),
                    ('11111111-1111-1111-1111-111111111111',7,'ui-only','value')])
        db.close()
    core=Probe(BUNDLE.resolve(),out)
    install=cl3.signature(core.dll,'civ5core_lua_install_mod_properties',c.c_int,[c.c_uint64,c.c_void_p,c.c_char_p])
    fault=cl3.signature(core.dll,'civ5core_cl11_probe_mod_sql_fault',c.c_int,[c.c_uint64,c.c_int])
    try:
        report['load']=core.open(out/'core',save,mods)
        for name in schemas:
            if name=='valid':continue
            assert install(core.handle,core.state,cl3.encoded(out/(name+'.db')))==0
            error=core.dll.civ5core_last_error().decode();assert error
            report['schemas'].append(dict(name=name,status='PASS',error=error))
        core.execute('Modding=17')
        assert install(core.handle,core.state,cl3.encoded(out/'valid.db'))==0
        report['registration_refusal']=core.dll.civ5core_last_error().decode()
        assert 'root must be a table' in report['registration_refusal']
        core.execute('Modding={Preserved=17}')
        core.checked(install(core.handle,core.state,cl3.encoded(out/'valid.db')))
        report['valid']=core.execute('''assert(Modding.Preserved==17)
          assert(Modding.AnyActivatedModsContainPropertyValue('property','value'))
          assert(Modding.AnyActivatedModsContainPropertyValue('ui-only','value'))
          assert(not Modding.AnyActivatedModsContainPropertyValue('wrong-version','value'))
          assert(not Modding.AnyActivatedModsContainPropertyValue('property','absent'))
          assert(not Modding.AnyActivatedModsContainPropertyValue('absent','value'))
          assert(not Modding.AnyActivatedModsContainPropertyValue("x' OR 1=1 --",'value'))
          local ok,err=pcall(Modding.AnyActivatedModsContainPropertyValue,'property'..string.char(0),'value')
          assert(not ok and err:find('contains NUL',1,true));return true''',1)[0]
        for mode,stage,arguments in ((1,'prepare',"'property','value'"),
                (2,'bind',"string.rep('x',256),'value'"),
                (2,'bind',"'property',string.rep('x',256)")):
            core.checked(fault(core.handle,mode))
            ok,error=core.execute('return pcall(Modding.AnyActivatedModsContainPropertyValue,'+arguments+')',2)
            assert ok is False and ('query '+stage+' failed') in error,(stage,ok,error)
            report['faults'].append(dict(stage=stage,arguments=arguments,status='PASS',error=error))
            core.checked(fault(core.handle,0))
            assert core.execute("return Modding.AnyActivatedModsContainPropertyValue('property','value')",1)==[True]
        # An actual exclusive lock makes the prepared VM's read step return BUSY.
        lock=sqlite3.connect(out/'valid.db')
        try:
            lock.execute('BEGIN EXCLUSIVE')
            ok,error=core.execute("return pcall(Modding.AnyActivatedModsContainPropertyValue,'property','value')",2)
            assert ok is False and 'query step failed' in error,(ok,error)
            report['faults'].append(dict(stage='step',status='PASS',error=error,source='exclusive lock on private test DB'))
        finally:
            lock.rollback();lock.close()
        assert core.execute("return Modding.AnyActivatedModsContainPropertyValue('property','value')",1)==[True]
        assert not fault(core.handle,4)
        report['fault_mode_refusal']=core.dll.civ5core_last_error().decode()
        # Schema can change after installation. A fresh prepare must still error.
        with sqlite3.connect(out/'valid.db') as db:db.execute('ALTER TABLE ModProperties RENAME TO ChangedProperties')
        db.close()
        ok,error=core.execute("return pcall(Modding.AnyActivatedModsContainPropertyValue,'property','value')",2)
        report['schema_after_install_refusal']=error
        # SQLite may discover the changed schema during automatic reprepare in Step.
        assert ok is False and error in ('mod property query prepare failed','mod property query step failed'),(ok,error)
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();assert cl3.info(save)==report['input']
        report['seconds']=time.time()-report['started']
        report['binaries']=[cl3.info(BUNDLE/n) for n in ('civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
        cl3.write(out/'run.json',report)
    print('PASS installer: six schemas, registration retry, prepare/bind/step, recovery and no-match')


if __name__=='__main__':main()
