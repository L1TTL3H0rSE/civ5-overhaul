"""CL8's receipt ledger, extended with its own attached-root rows on the CL9 bundle."""
from pathlib import Path
from common import ROOT,BUNDLE,configure
from host.cl8_probe import regressions as ledger

previous_tasks=ledger.tasks
previous_inputs=ledger.inputs


def tasks(bundle,out,original):
    rows=previous_tasks(bundle,out,original)
    for name,script,extra in (
        ('pending','pending',[]),('original-handlers','pending',['--full-handlers']),
        ('ai-progress','pending',['--full-handlers','--ai-progress']),('hooks','hooks',[]),
        ('providers','providers',[]),('city','city',[]),('refusals','refusals',[])):
        rows.append(dict(name='cl8-'+name,argv=['python','host/cl8_probe/'+script+'.py','--bundle',str(bundle),'--out','replace',*extra]))
    return rows


def inputs(task,root=ROOT):
    paths=previous_inputs(task,root)
    if task['name'].startswith('cl8-'):
        mods=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS/(3a) VP - EUI Compatibility Files/LUA"
        paths += [root/'host/cl8_probe'/name for name in ('pending.py','hooks.py','providers.py','city.py','refusals.py','gameevents.lua')]
        paths += [mods/name for name in ('LeaderHeadRoot.lua','TradeLogic.lua','NotificationPanel.lua','CityView.lua')]
    return list(dict.fromkeys(paths))


def priority(task):
    name=task['name']
    if name.startswith('cl5-') and not name.startswith('cl5-case-'):return 0
    if name.startswith('cl6-'):return 1
    if name.startswith('cl7-') and not name.startswith('cl7-case-'):return 2
    if name.startswith('cl8-'):return 3
    if name.startswith('cl5-case-'):return 4
    if name.startswith('cl7-case-'):return 5
    if name.startswith('unit-'):return 6
    if name.startswith('trade-'):return 7
    return 8


if __name__=='__main__':
    import os
    import sys
    configure()
    os.environ.pop('CIV5_CL9_LAB_CASE',None)
    assert '--bundle' in sys.argv and Path(sys.argv[sys.argv.index('--bundle')+1]).resolve()==BUNDLE
    # Preserve the frozen CL2 caller, whose second cycle copies databases before
    # its next gate. It cannot meet r4's per-write admission without rebuilding
    # the historical reference, which is outside this task.
    excluded={'cl2'}
    if '--only' in sys.argv:
        start=sys.argv.index('--only')+1
        selected=[]
        for value in sys.argv[start:]:
            if value.startswith('--'):break
            selected.append(value)
        assert selected and not excluded.intersection(selected), 'Select explicit rows; frozen CL2 copier is NOT RUN under r4 disk admission'
    else:
        original=ledger.cl3.read(ROOT/'host/work/cl8/r12-integration-tasks.json')
        matrix=tasks(BUNDLE,ROOT/'host/work/cl8',original)
        sys.argv += ['--only',*[row['name'] for row in matrix if row['name'] not in excluded]]
    ledger.tasks=tasks;ledger.inputs=inputs;ledger.priority=priority
    raise SystemExit(ledger.main())
