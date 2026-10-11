"""A synchronous callback cannot destroy its active core, even without caller Lua."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl5_probe.interactive import Core
from host.cl3_probe import run as cl3


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(); out=args.out.resolve(); bundle=args.bundle.resolve()
    cl3.require((ROOT/'host/work/cl5').resolve() in out.parents and not out.exists(),'fresh private output required')
    out.mkdir(); os.environ.update(cl3.ENVIRONMENT)
    os.environ['CIV5_CL4_DISK_GATE_LOG']=str(out/'disk-gates.jsonl')
    save=(cl3.WORK/cl3.SAVE).resolve(); mods=out/'mods.json'; cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),refusals=[],callback_errors=[])
    core=Core(bundle,out)
    try:
        report['load']=core.open(out/'core',save,mods)
        core.lua.lua_close(core.state); core.state=None
        def progress(_,raw):
            try:
                reply=json.loads(raw)
                if reply.get('status')!='pending': return
                before=core.json('observe')
                closed=core.dll.civ5core_close(core.handle)
                error=(core.dll.civ5core_last_error() or b'').decode()
                cl3.require(not closed and error,'synchronous close was accepted')
                cl3.require(core.json('observe')==before,'refused close changed observation')
                action=cl3.diplomacy_answer(core.json('legal_commands'),before)
                answer=core.json('submit',action['request'].encode('ascii'))
                cl3.require(answer['status']=='ok','answer after refused close failed')
                report['refusals'].append(dict(error=error,request=action['request'],answer=answer))
            except Exception as error:
                report['callback_errors'].append(str(error))
        callback=cl3.PROGRESS(progress)
        report['reply']=core.json('end_turn',90000,callback,None)
        cl3.require(report['reply']['status']=='ok' and report['reply']['turn']==129,'guarded turn did not complete')
        cl3.require(report['refusals'] and not report['callback_errors'],'guard callback unqualified')
        report['status']='PASS'
    except Exception as error: report.update(status='FAIL',error=str(error))
    finally:
        core.close(); report['input_unchanged']=cl3.info(save)==report['input']; cl3.write(out/'run.json',report)
    print(report['status'],report.get('error',''),flush=True)
    return int(report['status']!='PASS')


if __name__=='__main__': raise SystemExit(main())
