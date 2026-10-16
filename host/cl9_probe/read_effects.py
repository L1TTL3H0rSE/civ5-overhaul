"""Isolate native getter writes on a marked copy, without normalizing save bytes."""
import argparse
import os
import sys
from common import ROOT, WORK, BUNDLE, cl3, configure, gate
from choices import Client
sys.path.insert(0, str(ROOT/'host'))
from host.check_r2_save import inspect_save, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    parser.add_argument('--expression', action='append', required=True)
    parser.add_argument('--legacy-root',action='store_true',help='CL8 root without opt-in CL9 read scopes')
    args = parser.parse_args()
    configure(); cl3.WORK = WORK/'snapshot-04'
    os.environ['CIV5_CL9_LAB_CASE'] = 'league_vote'
    out = WORK/args.name; out.mkdir()
    save = WORK/'inputs/astra-cl0-20261010.Civ5Save'
    mods = out/'mods.json'; cl3.write(mods, cl3.registry(save))
    report = dict(status='RUNNING', input=cl3.info(save), marked=True, cl9_reads=not args.legacy_root, rows=[],
                  binaries=[cl3.info(BUNDLE/n) for n in
                            ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')])
    from choices import PendingClient
    core = (PendingClient if args.legacy_root else Client)(BUNDLE, out)
    def checkpoint(index):
        gate('CL9 getter-effect checkpoint '+str(index))
        path = out/(str(index)+'.c5rt')
        core.checked(core.dll.civ5core_save(core.handle, cl3.encoded(path)))
        raw = inspect_save(path.read_bytes())['raw']
        return raw, dict(file=cl3.info(path), raw_sha256=sha(raw))
    try:
        report['load'] = core.open(out/'core', save, mods)
        previous, before = checkpoint(0)
        for index, expression in enumerate(['return true']+args.expression, 1):
            value = core.execute(expression, 1)
            current, after = checkpoint(index)
            changes = [(i,a,b) for i,(a,b) in enumerate(zip(previous,current)) if a != b]
            report['rows'].append(dict(expression=expression, value=value, before=before, after=after,
                unchanged=previous==current, raw_lengths=[len(previous),len(current)],
                changed_bytes=len(changes), first_changes=changes[:128]))
            cl3.write(out/'run.json', report)
            print('UNCHANGED' if previous==current else 'WRITES', expression, len(changes), flush=True)
            previous, before = current, after
        assert report['rows'][0]['unchanged'], 'Saving alone changed the native payload'
        report['status'] = 'MEASURED'
    finally:
        core.close(); report['input_after'] = cl3.info(save)
        assert report['input']==report['input_after']
        cl3.write(out/'run.json', report)


if __name__ == '__main__': main()
