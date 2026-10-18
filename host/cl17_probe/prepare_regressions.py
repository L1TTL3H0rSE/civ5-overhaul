"""Copy available declared historical inputs before native queue admission."""
from pathlib import Path
import subprocess
from common import ROOT, STORAGE, WORK, cl3, configure, copy, disk_wait


def main():
    configure(); disk_wait('CL17 regression input preparation', WORK/'disk-gates.jsonl')
    report = dict(status='PASS', copies=[], missing=[])
    for family in ('cl3','cl4','cl5','cl6','cl7','cl8','cl9','r12','astra'):
        link = ROOT/'host/work'/family
        target = STORAGE/'historical'/family
        assert not link.exists()
        target.mkdir(parents=True)
        subprocess.run(['powershell','-NoProfile','-Command',
            f"New-Item -ItemType Junction -Path '{link}' -Target '{target}' | Out-Null"],check=True)
    previous = ROOT/'host/work/historical'
    paths = [f'{family}/{name}' for family in ('cl3','cl4','r12/inputs')
             for name in (cl3.SAVE,'astra-cl0-20261010.Civ5Save','modded.db','localization.db')]
    paths += ['cl4/ui-inventory.json','cl6/localization-audit.json','cl7/localization.db',
              'cl8/r12-integration-tasks.json','r12/snapshot-04/modded.db',
              'r12/snapshot-04/localization.db','r12/snapshot-04/dictionary-en_US.json',
              'r12/tutorial-02/UserSettings.ini']
    for relative in paths:
        source = previous/relative
        if source.is_file(): copy(source,ROOT/'host/work'/relative,report['copies'])
        else: report['missing'].append(str(source))
    cl3.write(WORK/'regression-inputs.json',report)
    print('PASS prepared',len(report['copies']),'available inputs; missing',len(report['missing']))


if __name__ == '__main__': main()
