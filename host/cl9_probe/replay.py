"""Replay a completed organic core prefix with the explicit state-13 ACK/prompt contract."""
import argparse
import os
import subprocess
import time
from common import ROOT,WORK,BUNDLE,cl3,configure,memory_gate


def replay(out,save,mods,core):
    original=cl3.compare_reply
    pairs={}
    for previous,current in zip(core['pending_dialogs'],core['pending_dialogs'][1:]):
        answer=previous.get('answer',{})
        if (previous['legal']['diplomacy']['state']==41 and current['legal']['diplomacy']['state']==13
            and answer.get('status')=='ok' and answer.get('phase')=='diplomacy'
            and answer.get('id')==current['reply']['id']):
            pairs[current['reply']['id']]=(answer,current)
    mapped=[]
    def compare(actual,expected):
        if actual.get('status')=='ok' and expected.get('status')=='pending' and expected['id'] in pairs:
            answer,pending=pairs[expected['id']]
            assert expected==pending['reply']
            original(actual,answer)
            # The standalone packet acknowledges the answer and exposes the same
            # still-pending native state. Attached API returns ACK, then a prompt
            # on resume. Compare every other field; replay next compares the exact
            # pending observation/snapshot and sends its independently recorded Back.
            original(actual,dict(expected,status='ok'))
            mapped.append(dict(id=expected['id'],from_state=41,to_state=13,host=actual,
                attached_answer=answer,attached_prompt=expected,boundary=pending['boundary']))
            return
        original(actual,expected)
    cl3.compare_reply=compare
    try:
        result=cl3.replay(BUNDLE/'civ5host64.exe',out,save,mods,core)
        result['state13_ack_prompt_pairs']=mapped
        return result
    finally:
        cl3.compare_reply=original
        cl3.write(out/'state13-ack-prompt.json',mapped)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);parser.add_argument('--source',required=True)
    args=parser.parse_args();configure();cl3.WORK=WORK/'snapshot-04'
    for key in ('CIV5_CL5_LAB_CASE','CIV5_CL7_LAB_CASE','CIV5_CL9_LAB_CASE','CIV5_R12_LAB_SCRIPT'):os.environ.pop(key,None)
    source=WORK/args.source;source_receipt=source/'run.json';previous=cl3.read(source_receipt)
    assert previous['marked'] is False and [r['turn'] for r in previous['core']['turns']]==list(range(139,190))
    assert previous['input']==previous['input_after']==cl3.info(previous['input']['path'])
    assert previous['binaries']==[cl3.info(r['path']) for r in previous['binaries']]
    assert previous['sources']==[cl3.info(r['path']) for r in previous['sources']]
    assert previous['checkpoint']==cl3.info(previous['checkpoint']['path'])
    out=(WORK/args.name).resolve();out.mkdir()
    env=dict(os.environ,CL9_REPLAY_ALIAS=str(out/'core'),CL9_REPLAY_TARGET=str((source/'core').resolve()))
    subprocess.run(['powershell','-NoProfile','-Command',
        "$ErrorActionPreference='Stop'; New-Item -ItemType Junction -Path $env:CL9_REPLAY_ALIAS -Target $env:CL9_REPLAY_TARGET | Out-Null"],env=env,check=True)
    save=WORK/'inputs/astra-cl0-20261010.Civ5Save';mods=source/'mods.json'
    report=dict(status='RUNNING',marked=False,input=previous['input'],binaries=previous['binaries'],
        core=previous['core'],checkpoint=previous['checkpoint'],retained_core=cl3.info(source_receipt),
        original_run_status=previous['status'],original_error=previous.get('error'),harness=cl3.info(__file__))
    began=time.perf_counter()
    try:
        report['host']=replay(out,save,mods,report['core'])
        report['status']='PASS'
    except Exception as error:report.update(status='FAIL',error=str(error));raise
    finally:
        report['seconds']=time.perf_counter()-began;report['input_after']=cl3.info(save)
        assert report['input']==report['input_after'] and report['retained_core']==cl3.info(source_receipt)
        cl3.write(out/'run.json',report)


if __name__=='__main__':main()
