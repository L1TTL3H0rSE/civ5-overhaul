"""Free/faith rewards: invalid unit, wrong player and exhausted-counter refusals."""
import argparse
import json
import os
import sqlite3
from common import WORK, BUNDLE, cl3, configure
from choices import Client, action_for, original_answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    parser.add_argument('--case', choices=('great_person', 'faith_great_person'), required=True)
    args = parser.parse_args()
    configure()
    cl3.WORK = WORK/'snapshot-04'
    os.environ['CIV5_CL9_LAB_CASE'] = args.case
    out = WORK/args.name
    out.mkdir()
    save = WORK/'inputs/astra-cl0-20261010.Civ5Save'
    mods = out/'mods.json'
    cl3.write(mods, cl3.registry(save))
    report = dict(status='RUNNING', case=args.case, marked=True, input=cl3.info(save),
                  core=dict(commands=[], pending_dialogs=[]), refusals=[],
                  binaries=[cl3.info(BUNDLE/n) for n in
                            ('civ5host64.exe', 'civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll')])
    core = Client(BUNDLE, out)
    try:
        report['load'] = core.open(out/'core', save, mods)
        assert core.json('begin_mandatory_choice')['decision_kind'] == 'mandatory_choice'
        before = core.json('observe')
        legal = core.json('legal_commands')
        action = action_for(args.case, legal)
        assert action, 'No native reward candidate'
        db = sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro', uri=True)
        try:
            unit = db.execute('SELECT ID FROM Units WHERE Type=?', (action['symbol'],)).fetchone()[0]
            ordinary = db.execute("SELECT ID FROM Units WHERE Type='UNIT_WARRIOR'").fetchone()[0]
        finally:
            db.close()
        network = 'Network.SendFaithGreatPersonChoice' if args.case == 'faith_great_person' else 'Network.SendGreatPersonChoice'
        reply, error = core.answer(f'{network}(1,{unit})')
        assert reply is None and 'active human' in error
        assert core.json('observe') == before and core.json('legal_commands') == legal
        report['refusals'].append(dict(case='wrong-player', error=error, sequence_unchanged=True))

        def command(source, expected, label):
            previous = core.json('observe')
            old_suffix = report['core'].get('final_suffix', 'initial')
            reply, error = core.answer(source)
            assert reply and reply['status'] == expected, error or reply
            suffix = f'step_{reply["id"]}'
            cl3.boundary(out/'core', suffix, core.json('observe'))
            if expected == 'rejected':
                assert core.json('observe') == previous
                check = cl3.compare_paths(cl3.read(out/'core'/('snap_'+old_suffix+'.json')),
                                          cl3.read(out/'core'/('snap_'+suffix+'.json')), cl3.REFUSAL_PATHS)
                report['refusals'].append(dict(case=label, reply=reply, unchanged_sections=check))
            report['core']['final_suffix'] = suffix

        command(f'{network}(0,{ordinary})', 'rejected', 'ordinary-unit-is-not-a-reward')
        action = action_for(args.case, core.json('legal_commands'))
        db = sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro', uri=True)
        try:
            source, report['original_handler'] = original_answer(action, db, args.case)
        finally:
            db.close()
        command(source, 'ok', 'original-answer')
        command(f'{network}(0,{unit})', 'rejected', 'exhausted-reward-counter')
        for row in map(json.loads, (out/'core/core_requests.jsonl').read_text().splitlines()):
            report['core']['commands'].append(dict(kind=row['request'].split()[6], **row))
        assert len(report['core']['commands']) == 3
        core.close()
        report['host'] = cl3.replay(BUNDLE/'civ5host64.exe', out, save, mods, report['core'])
        report['status'] = 'PASS'
    except Exception as error:
        report.update(status='FAIL', error=str(error))
        raise
    finally:
        core.close()
        report['input_after'] = cl3.info(save)
        assert report['input_after'] == report['input']
        cl3.write(out/'run.json', report)
    print(report['status'], args.case, flush=True)


if __name__ == '__main__':
    main()
