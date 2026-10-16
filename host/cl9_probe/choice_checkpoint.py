"""Save and reload an explicitly marked mandatory-policy checkpoint in one process."""
import argparse
import ctypes as c
import os
import sqlite3
from common import ROOT, WORK, BUNDLE, cl3, configure, gate
from choices import action_for, original_answer
from save_reload import SaveClient, journal_offsets, journal_tail, compare_journals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    args = parser.parse_args(); configure(); cl3.WORK = WORK/'snapshot-04'
    os.environ['CIV5_CL9_LAB_CASE'] = 'policy'
    out = (WORK/args.name).resolve(); out.mkdir(); private = out/'saves'; private.mkdir()
    save = WORK/'inputs/astra-cl0-20261010.Civ5Save'
    mods = out/'mods.json'; cl3.write(mods, cl3.registry(save))
    report = dict(status='RUNNING', marked=True, input=cl3.info(save), harness=cl3.info(__file__),
        binaries=[cl3.info(BUNDLE/n) for n in
                  ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core = SaveClient(BUNDLE, out)

    def answer(directory):
        action = action_for('policy', core.json('legal_commands'), core.json('observe'))
        assert action, 'No native policy answer at the restored mandatory checkpoint'
        db = sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro', uri=True)
        try: code, proof = original_answer(action, db, 'policy')
        finally: db.close()
        offsets = journal_offsets(directory)
        response, error = core.answer(code)
        assert response and response['status']=='ok', error or response
        assert core.json('end_turn_interactive',90000)['status']=='ok'
        return dict(response=response, source=proof, observation=core.json('observe'),
                    journals=journal_tail(directory, offsets, directory.parent/'answer-journals'))

    try:
        report['load'] = core.open(out/'core', save, mods)
        report['pause'] = core.json('begin_mandatory_choice')
        assert report['pause']['decision_kind']=='mandatory_choice'
        report['autosave_at_pause']=core.json('take_autosave_requests')
        assert report['autosave_at_pause']['save_permitted'] and report['autosave_at_pause']['checkpoint_kind']=='mandatory_choice'
        report['checkpoint_observation'] = core.json('observe')
        checkpoint = private/'mandatory-policy.c5rt'
        gate('CL9 mandatory-choice private checkpoint')
        report['save'] = core.json('save_private',cl3.encoded(private),cl3.encoded(checkpoint))
        assert report['save']['layout']==2 and report['save']['metadata_status']=='hash-bound'
        assert core.header(private,checkpoint)==report['save']
        assert core.json('observe')==report['checkpoint_observation']
        report['checkpoint_journals']=journal_tail(out/'core',{},out/'checkpoint-journals')
        before_legal=core.json('legal_commands');callback_rows=[]
        @c.CFUNCTYPE(c.c_int,c.c_void_p)
        def private_reentry(state):
            for name,arguments in (
                ('save_private',(core.handle,cl3.encoded(private),cl3.encoded(private/'inside-answer.c5rt'))),
                ('read_save_header',(cl3.encoded(private),cl3.encoded(checkpoint))),
                ('import_save_copy',(cl3.encoded(private),cl3.encoded(save),cl3.encoded(private/'inside-answer.Civ5Save'))),
                ('validate_reload',(core.handle,cl3.encoded(private),cl3.encoded(checkpoint),cl3.encoded(cl3.WORK/'modded.db'),cl3.encoded(cl3.WORK/'localization.db'),cl3.encoded(mods))),
                ('load_private',(core.handle,cl3.encoded(private),cl3.encoded(checkpoint))),
                ('enable_autosave_requests',(core.handle,)),('take_autosave_requests',(core.handle,)),
                ('lua_prepare_reload',(core.handle,state))):
                value=getattr(core.dll,'civ5core_'+name)(*arguments)
                callback_rows.append(dict(name=name,refused=not value,error=core.dll.civ5core_last_error().decode()))
            return 0
        cl3.signature(core.lua,'lua_pushcclosure',None,[c.c_void_p,c.c_void_p,c.c_int])
        cl3.signature(core.lua,'lua_setfield',None,[c.c_void_p,c.c_int,c.c_char_p])
        core.lua.lua_pushcclosure(core.state,c.cast(private_reentry,c.c_void_p),0)
        core.lua.lua_setfield(core.state,-10002,b'CL9PrivateReentry')
        valid_action=action_for('policy',before_legal,report['checkpoint_observation'])
        assert valid_action, 'Missing positive policy control for callback refusals'
        db=sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro',uri=True)
        try: valid_code,valid_proof=original_answer(valid_action,db,'policy')
        finally: db.close()
        response,error=core.answer('CL9PrivateReentry(); '+valid_code)
        report['private_callback_positive_source']=valid_proof
        assert response is None and error and len(callback_rows)==8 and all(r['refused'] and r['error'] for r in callback_rows)
        assert core.json('observe')==report['checkpoint_observation'] and core.json('legal_commands')==before_legal
        assert not (private/'inside-answer.c5rt').exists() and not (private/'inside-answer.Civ5Save').exists()
        report['private_callback_refusals']=callback_rows
        report['unsaved_answer'] = answer(out/'core')
        old = core.handle
        report['teardown'] = core.json('lua_prepare_reload',core.state)
        core.close()
        # The mark belongs only to the original copied session, never reapply it.
        os.environ.pop('CIV5_CL9_LAB_CASE',None)
        restored = out/'restored'; restored.mkdir()
        report['reload'] = core.open(restored/'core',checkpoint,mods)
        assert core.handle!=old and not core.dll.civ5core_observe(old)
        assert core.json('observe')==report['checkpoint_observation']
        report['boundary'] = cl3.compare_boundaries(out/'core',restored/'core','final','initial')
        assert report['boundary']['observation_bytes_equal']
        restored_journals=journal_tail(restored/'core',{},restored/'checkpoint-journals')
        report['checkpoint_journal_comparison']=compare_journals(report['checkpoint_journals'],restored_journals)
        assert core.json('begin_mandatory_choice')['decision_kind']=='mandatory_choice'
        report['restored_answer'] = answer(restored/'core')
        assert report['restored_answer']['observation']==report['unsaved_answer']['observation']
        report['journals'] = compare_journals(report['unsaved_answer']['journals'],report['restored_answer']['journals'])
        report['status'] = 'PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error)); raise
    finally:
        core.close(); report['input_after'] = cl3.info(save)
        assert report['input']==report['input_after']
        cl3.write(out/'run.json',report)


if __name__ == '__main__': main()
