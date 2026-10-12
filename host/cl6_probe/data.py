"""Provider-order combat infos and typed loaded art rows; no invented renderer indices."""
import argparse
import ctypes as c
import os
from pathlib import Path
import sqlite3
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core,turn


def inspect(core,directory):
    infos=core.json('unit_combat_infos')
    top=core.lua.lua_gettop(core.state)
    core.checked(core.dll.civ5core_lua_push_unit_combat_infos(core.handle,core.state))
    pushed=core.value(-1); core.lua.lua_settop(core.state,top)
    assert pushed==infos['rows']
    assert len({r['ID'] for r in pushed})==len(pushed)
    assert [r['ProviderIndex'] for r in pushed]==sorted(r['ProviderIndex'] for r in pushed)
    art=core.json('art_data')
    assert art['native_registry_available'] is False and art['native_registry'] is None
    assert core.execute('return ArtInfo',1)==[None], 'art diagnostics must not fabricate framework readiness'
    with sqlite3.connect((directory/'gameplay.db').as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        for table,rows in art['tables'].items():
            actual=[dict(r) for r in db.execute('SELECT rowid AS database_rowid,* FROM '+table+' ORDER BY rowid')]
            assert actual==rows,table
    return dict(combat=infos,art=art)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl6')
    args=parser.parse_args();out=args.out.resolve()
    assert (ROOT/'host/work/cl6').resolve() in out.parents and not out.exists()
    out.mkdir();os.environ.update(cl3.ENVIRONMENT,CIV5_CL6_ROOT='D:/civ5-cl6-20261011',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save=(cl3.WORK/cl3.SAVE).resolve();mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),core=dict(commands=[],pending_dialogs=[]));cl3.write(out/'run.json',report)
    core=Core(args.bundle.resolve(),out)
    for name in ('unit_combat_infos','art_data'):cl3.signature(core.dll,'civ5core_'+name,c.c_char_p,[c.c_uint64])
    cl3.signature(core.dll,'civ5core_lua_push_unit_combat_infos',c.c_int,[c.c_uint64,c.c_void_p])
    try:
        report['unloaded_refused']=not core.dll.civ5core_unit_combat_infos(0)
        assert report['unloaded_refused']
        report['load']=core.open(out/'core',save,mods)
        report['t128']=inspect(core,out/'core');cl3.write(out/'run.json',report)
        turn(core,out,report)
        report['t129']=inspect(core,out/'core')
        assert report['t128']==report['t129']
        report['status']='PASS';report['art_provider_status']='UNAVAILABLE CL6-02'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_unchanged']=cl3.info(save)==report['input'];cl3.write(out/'run.json',report)
    print('PASS combat',len(report['t128']['combat']['rows']),'art provider UNAVAILABLE; raw rows verified',flush=True)


if __name__=='__main__':main()
