"""CL8/CL9 receipt ledger, explicit CL10 expectations, pending rows first."""
import sys
from pathlib import Path
from common import ROOT,BUNDLE,WORK,cl3,configure
from host.cl8_probe import regressions as ledger
from host.cl9_probe.regressions import tasks as historical_tasks,inputs as historical_inputs
from host.cl9_probe.choice_matrix import CASES
historical_result=ledger.result


def tasks(bundle,out,original):
    rows=historical_tasks(bundle,out,original)
    for row in rows:
        if row['name'] in ('cl8-pending','cl8-original-handlers','cl8-ai-progress','cl8-providers','cl8-refusals'):
            row['argv']+=['--cl10']
    for case in CASES:
        rows.append(dict(name='cl9-choice-'+case,argv=['python','host/cl10_probe/inherited.py',
            '--script','choices','--bundle',str(bundle),'--out','replace','--case',case,'--cl10']))
    rows.append(dict(name='cl9-readbacks',argv=['python','host/cl10_probe/inherited.py',
        '--script','readbacks','--bundle',str(bundle),'--out','replace','--cl10']))
    for name,script,extra in (
        ('private-refusals','private_refusals',[]),('mandatory-checkpoint','choice_checkpoint',[]),
        ('tutorial','tutorial',[]),('reward-free-refusals','reward_refusals',['--case','great_person']),
        ('reward-faith-refusals','reward_refusals',['--case','faith_great_person'])):
        rows.append(dict(name='cl9-'+name,argv=['python','host/cl10_probe/inherited.py',
            '--script',script,'--bundle',str(bundle),'--out','replace',*extra]))
    return rows


def inputs(task,root=ROOT):
    paths=historical_inputs(task,root)
    if task['name'] in ('cl8-pending','cl8-original-handlers','cl8-ai-progress'):
        paths.append(Path('D:/civ5-cl5-20261011/work/guarded-canonical/core/obs_step_3_p0.json'))
    if task['name'].startswith('cl9-'):
        paths += [root/'host/work/r12/inputs/astra-cl0-20261010.Civ5Save']
        paths += [root/'host/work/r12/snapshot-04'/n for n in ('modded.db','localization.db','dictionary-en_US.json')]
        paths += [root/'host/cl9_probe'/n for n in ('choices.py','readbacks.py','choice_reads.lua')]
        paths += [root/'client/spec/c7c-calls-choice.json']
        paths += [root/'host/cl9_probe'/(task['argv'][task['argv'].index('--script')+1]+'.py')]
    if task['name']=='cl9-tutorial':
        game=Path("Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V")
        paths += [game/'Assets/Tutorial/lua/TutorialEngine.lua',game/'Assets/Gameplay/Lua/FLuaVector.lua',
            Path.home()/"Documents/My Games/Sid Meier's Civilization 5/UserSettings.ini"]
    if task['name'] in ('cl9-private-refusals','cl9-mandatory-checkpoint'):
        paths += [root/'host/work/r12/tutorial-02/UserSettings.ini',root/'host/cl9_probe/save_reload.py']
    return list(dict.fromkeys(paths))


def priority(task):
    name=task['name']
    if name in ('cl5-interactive','cl5-cancel'):return 0
    if name in ('cl8-pending','cl8-original-handlers','cl8-ai-progress'):return 1
    if name.startswith('cl9-'):return 3 if name=='cl9-tutorial' else 2
    if name.startswith('cl8-'):return 3
    if name.startswith('cl5-') and not name.startswith('cl5-case-'):return 4
    if name.startswith('cl6-') or name in ('cl7-player-state','cl7-localization'):return 5
    return 6


def result(name,target,code):
    if not name.startswith('cl9-'):return historical_result(name,target,code)
    path=target/'run.json';report=cl3.read(path) if path.is_file() else {}
    status=report.get('status')
    if code!=0 or status not in ('PASS','NOT RUN'):status='FAIL'
    if name.startswith('cl9-choice-') and report.get('case')!=name[len('cl9-choice-'):]:status='FAIL'
    if report.get('input') and cl3.info(report['input']['path'])!=report['input']:status='FAIL'
    if status=='NOT RUN' and not report.get('reason'):status='FAIL'
    return dict(status=status,error=report.get('error') if status=='FAIL' else None,
        reason=report.get('reason'),reports=[cl3.info(path)] if path.is_file() else [])


if __name__=='__main__':
    configure()
    ledger.tasks=tasks;ledger.inputs=inputs;ledger.priority=priority;ledger.result=result
    # The frozen CL2 copier does not recheck disk before its second load's writes.
    assert '--only' in sys.argv and 'cl2' not in sys.argv[sys.argv.index('--only')+1:]
    raise SystemExit(ledger.main())
