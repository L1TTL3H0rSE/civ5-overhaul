"""Read the unchanged driver's receipts; never infer M3 acceptance from core load."""
import argparse
import json
from collections import deque
from common import ROOT,WORK,STORAGE,BUNDLE,cl3


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);args=parser.parse_args()
    directory=STORAGE/'client-runtime/client/out'/('m2-'+args.name)
    run=cl3.read(WORK/(args.name+'-client.json'));core=cl3.read(directory/'m2-core.json')
    m1=cl3.read(directory/'m1.json');commands=cl3.read(directory/'commands.json')
    command=next(r for r in commands if r['name']=='core')
    with (directory/'m2-core-calls.jsonl').open(encoding='utf-8') as stream:
        last=json.loads(deque(stream,maxlen=1)[0])
    log=(directory/'core.log').read_text(encoding='utf-8',errors='replace')
    assert m1['vectors']==dict(total=707,actual_outcomes=707,PASS=707,FAIL=0)
    assert m1['self_test_exit']==0 and len(m1['frames'])==3
    assert all(r['sha256']=='8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d' for r in m1['frames'])
    assert core['load_success'] and core['attached'] and core['state']['turn']==128
    assert last['called_name']=='GetTutorialLevel' and last['line']==543 and last['stage']=='core enter'
    assert 'unsupported: engine.GetTutorialLevel []' in log and command['exit']==78 and run['exit']==1
    assert not (directory/'m3-resume.json').exists() and not (directory/'m3-ui-run.json').exists()
    assert cl3.read(directory/'save-identity.json')['unchanged']
    for field,name in (('core_sha256','civ5core64.dll'),('gamecore_sha256','CvGameCore_Expansion2.dll'),('lua_sha256','r1_lua.dll')):
        assert core[field]==cl3.info(BUNDLE/name)['sha256']
    paths=['commands.json','m1.json','m2-core.json','m2-context-loads.json','m2-core-calls.jsonl',
           'm2-execution.jsonl','m3-locale-check.json','core.log','save-identity.json']
    report=dict(status='BLOCKED',scope='Unchanged client integration, not an engine qualification failure',
        furthest='T128 loaded/attached; InGame/WorldView/Tutorial initialization, TutorialEngine.lua:543 Game.GetTutorialLevel',
        native_exit=command['exit'],driver_exit=run['exit'],native_seconds=command['seconds'],
        tracked_client_sources=len(run['unchanged_client_sources']),client_sources_unchanged=True,
        m1=m1,load=dict(seconds=core['load_seconds'],turn=128,attached=True),last_native_call=last,
        answers=dict(completed=0,required=2),actions=dict(completed=0,required=5),M4='NOT RUN',
        nonfatal=[line for line in log.splitlines() if line.startswith('MISSING ')],
        locale=cl3.read(directory/'m3-locale-check.json'),
        evidence=[cl3.info(directory/p) for p in paths],driver_receipt=cl3.info(WORK/(args.name+'-client.json')),
        client=cl3.info(STORAGE/'client-runtime/client/out/client.exe'),
        limits='Client has not installed the new tutorial/provider integration; XML upper still uses its unsupported client formatter path. No client edits, provider auto-installation, or stubs were added.')
    cl3.write(WORK/(args.name+'-proof.json'),report)
    print(report['status'],report['furthest'])


if __name__=='__main__':main()
