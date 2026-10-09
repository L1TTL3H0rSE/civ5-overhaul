"""Retain one uninterrupted 105-turn producer and two fresh 100-to-105 reloads."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).absolute().parents[2];W=ROOT/'host/work/r8'
label=sys.argv[1] if len(sys.argv)>1 else 'baseline'
profile=sys.argv[2] if len(sys.argv)>2 else 'r8-probe'
assert (W/'commit0-hash.txt').exists()
binary=ROOT/'host/out'/profile
build=json.loads((binary/'build.json').read_text())
assert build['completed'], 'profile build is incomplete'
env=dict(os.environ,CIV5_R8_TRACE='100')
env.pop('CIV5_R8_JOURNAL',None)
for flag in ('CIV5_R8_DROP_BOREDOM', 'CIV5_R8_DROP_HOMELAND'):
    env.pop(flag, None)
common=[sys.executable,str(ROOT/'stand/run_big_game.py'),'--host',str(binary/'civ5host64.exe'),'--dll',str(binary/'CvGameCore_Expansion2.dll'),'--db',str(ROOT/'host/work/modded.db'),'--text',str(ROOT/'host/work/localization.db'),'--mods',str(ROOT/'host/fixtures/r4_mods.json'),'--perf-profile',str(ROOT/'stand/scenarios/r7_big_43_ai.profile.json'),'--save-out']
reports=[]
if True:  # Calibrate every compiled profile before the 100-turn experiment.
    smoke=W/(label+'-'+profile+'-smoke.json')
    argv=common+['--label','r8-'+label+'-'+profile+'-smoke','--turns','1','--output',str(smoke)]
    assert not smoke.exists()
    with smoke.with_suffix('.log').open('xb') as log:
        subprocess.run(argv,cwd=ROOT,env=dict(env,CIV5_R8_TRACE='0'),stdout=log,stderr=subprocess.STDOUT,check=True)
    actual=json.loads(smoke.read_text());expected=json.loads((W/'commit0-big.json').read_text())
    assert actual['verdict']=='PASS'
    assert actual['semantic_paths']=={str(t):expected['semantic_paths'][str(t)] for t in (0,1)}
    calibration='state_turn_1.bin' if build.get('raw_only') else 'r8_turn_1.tsv'
    assert (Path(actual['run_dir'])/calibration).stat().st_size>100000
    print('source trace smoke matches all nine PATHS at turns 0 and 1',flush=True)
for part in ('source','reload1','reload2'):
    output=W/(label+'-'+part+'.json')
    assert not output.exists()
    argv=common+['--label','r8-'+label+'-'+part,'--turns','105' if part=='source' else '5','--output',str(output)]
    if part!='source':argv+=['--save',str(Path(reports[0]['run_dir'])/'midpoint.c5rt')]
    with (W/(label+'-'+part+'.log')).open('xb') as log:
        p=subprocess.run(argv,cwd=ROOT,env=dict(env,CIV5_R8_CHOICES=str(W/(label+'-'+part+'-choices.txt'))),stdout=log,stderr=subprocess.STDOUT)
    if p.returncode:raise RuntimeError(part+' failed: '+str(output))
    report=json.loads(output.read_text());assert report['verdict']=='PASS' and report['turns_reached']==105
    reports.append(report);print(part,report['run_dir'],flush=True)
    if part!='source':
        subprocess.run([sys.executable,str(ROOT/'host/r8/compare_paths.py'),reports[0]['run_dir'],report['run_dir'],str(W/(label+'-'+part+'-paths.json'))],cwd=ROOT,check=True)
print('completed source plus two reload processes',flush=True)
