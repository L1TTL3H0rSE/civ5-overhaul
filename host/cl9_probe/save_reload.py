"""Private H131 save, ordered same-process teardown, fresh-process reload and H132 equality."""
import argparse
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import shutil
import subprocess
import sys
import time
from common import ROOT,WORK,BUNDLE,cl3,configure,gate,memory_gate
from choices import Client,original_answer
from host.cl5_probe.interactive import turn
from host.cl5_probe.run import choose_mandatory,submit


class SaveClient(Client):
    def __init__(self,bundle,out):
        super().__init__(bundle,out)
        self.pending_choice=False
        for name,result,args in (
            ('save_private',c.c_char_p,[c.c_uint64,c.c_char_p,c.c_char_p]),
            ('load_private',c.c_int,[c.c_uint64,c.c_char_p,c.c_char_p]),
            ('read_save_header',c.c_char_p,[c.c_char_p,c.c_char_p]),
            ('import_save_copy',c.c_char_p,[c.c_char_p,c.c_char_p,c.c_char_p]),
            ('validate_reload',c.c_int,[c.c_uint64,c.c_char_p,c.c_char_p,c.c_char_p,c.c_char_p,c.c_char_p]),
            ('enable_autosave_requests',c.c_int,[c.c_uint64]),
            ('take_autosave_requests',c.c_char_p,[c.c_uint64]),
            ('lua_prepare_reload',c.c_char_p,[c.c_uint64,c.c_void_p]),
            ('lua_connect_gameevents',c.c_int,[c.c_uint64,c.c_void_p]),
            ('lua_set_ai_progress',c.c_int,[c.c_uint64,c.c_void_p,c.c_int]),
            ('set_tutorial_settings',c.c_int,[c.c_uint64,c.c_char_p])):
            cl3.signature(self.dll,'civ5core_'+name,result,args)
        load=self.dll.civ5core_load_save
        def configured(handle,path):
            self.checked(self.dll.civ5core_enable_autosave_requests(handle))
            self.checked(self.dll.civ5core_set_tutorial_settings(handle,cl3.encoded(WORK/'tutorial-02/UserSettings.ini')))
            copied=Path(path.decode('mbcs'))
            if copied.suffix.lower()=='.c5rt':
                return self.dll.civ5core_load_private(handle,cl3.encoded(copied.parent),path)
            return load(handle,path)
        self.dll.civ5core_load_save=configured

    def open(self,directory,save,mods):
        self.pending_choice=False
        result=super().open(directory,save,mods)
        self.execute((ROOT/'host/cl8_probe/gameevents.lua').read_text())
        self.checked(self.dll.civ5core_lua_connect_gameevents(self.handle,self.state))
        self.execute('CL9CachedLocale=Locale.ConvertTextKey; function CL9Progress() end')
        self.lua.lua_getfield(self.state,-10002,b'CL9Progress')
        self.checked(self.dll.civ5core_lua_set_ai_progress(self.handle,self.state,-1));self.lua.lua_settop(self.state,0)
        return result

    def json(self,name,*args):
        result=super().json(name,*args)
        if name in ('end_turn_interactive','begin_mandatory_choice'):
            self.pending_choice=result.get('status')=='pending_decision' and result.get('decision_kind')=='mandatory_choice'
        return result

    def choice_pause(self):
        return self.json('end_turn_interactive',90000) if self.pending_choice else self.json('begin_mandatory_choice')

    def header(self,root,path):
        value=self.dll.civ5core_read_save_header(cl3.encoded(root),cl3.encoded(path))
        self.checked(value is not None);return json.loads(value)


def trace():return dict(commands=[],pending_dialogs=[],ui_states={})


def answer(core,out,report,legal,obs,canonical=False):
    action=next((a for a in legal['commands'] if canonical and a['type']=='production_push'
                 and a['symbol']=='BUILDING_LIBRARY' and a['x']==1 and a['y']==4),None)
    if not action:action=choose_mandatory(legal,obs)
    assert action,'No qualified mandatory answer: '+str(obs['mandatory'])
    if action['type']=='research':
        action=next(a for a in legal['commands'] if a['type']=='research_choice' and a['symbol']==action['symbol']
                    and a['unit']==0 and a['x']==0 and a['y']==-1)
    db=sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro',uri=True)
    try:code,source=original_answer(action,db)
    finally:db.close()
    reply,error=core.answer(code);assert reply and reply['status']=='ok',error or reply
    report['core']['commands'].append(dict(kind=action['type'],request=action['request'],reply=reply,original=source))
    cl3.boundary(out/'core',f'step_{reply["id"]}',core.json('observe'))


def play_round(core,out,report,target):
    # M4-P1 preserves existing persistent orders. All choices use the original mapped call.
    if core.json('observe')['mandatory']['blocking_type'] not in (-1,3,5,7,8,10):
        reply=core.choice_pause()
        while reply['status']=='pending_decision':
            assert reply['decision_kind']=='mandatory_choice'
            answer(core,out,report,core.json('legal_commands'),core.json('observe'))
            reply=core.json('end_turn_interactive',90000)
    for _ in range(256):
        legal=core.json('legal_commands');obs=core.json('observe');action=choose_mandatory(legal,obs)
        if action:
            reply=core.choice_pause()
            assert reply['status']=='pending_decision'
            answer(core,out,report,legal,obs)
            while core.json('end_turn_interactive',90000)['status']=='pending_decision':
                answer(core,out,report,core.json('legal_commands'),core.json('observe'))
            continue
        for unit in sorted(legal['units'],key=lambda u:u['id']):
            kinds=('continue_mission',) if unit['can_continue_mission'] else ('fortify','sleep','skip') if unit['needs_order'] else ()
            action=next((a for kind in kinds for a in legal['commands'] if a['type']==kind and a['unit']==unit['id']),None)
            if action:break
        if action:submit(core,out,report,action)
        else:break
    else:raise ValueError('M4-P1 exceeds 256 commands')
    turn(core,out,report,mandatory=lambda *args:False)
    assert core.json('observe')['turn']==target


def journal_offsets(directory):
    # CL18: running-memory-gates.jsonl is the CL13 decision-113 admission telemetry (PID, wall time, free commit; written
    # at most once a minute), not game state; CL12 excludes it the same way (host/cl3_probe/run.py diagnostics).
    return {p.name:p.stat().st_size for p in directory.glob('*.jsonl')
            if p.name not in ('calls.jsonl','commands.jsonl','core_requests.jsonl','perf.jsonl','running-memory-gates.jsonl')}


def journal_tail(directory,before,target):
    target.mkdir();rows={}
    names=set(before)|set(journal_offsets(directory))
    for name in sorted(names):
        path=directory/name
        with path.open('rb') as stream:stream.seek(before.get(name,0));data=stream.read()
        if len(data)>=1024**2:
            memory_gate.disk_wait('CL9 gameplay journal-tail copy',WORK/'disk-gates.jsonl')
        output=target/name;output.write_bytes(data)
        rows[name]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),path=str(output))
    return rows


def compare_journals(expected,actual):
    assert set(expected)==set(actual), 'Gameplay journal presence differs across continuation: only expected %s, only actual %s'%(sorted(set(expected)-set(actual)),sorted(set(actual)-set(expected)))
    result={}
    for name in sorted(set(expected)|set(actual)):
        left=Path(expected[name]['path']).read_bytes()
        right=Path(actual[name]['path']).read_bytes()
        assert left==right,'Gameplay journal continuation differs: '+name
        result[name]=dict(status='PASS',bytes=len(left),sha256=hashlib.sha256(left).hexdigest())
    return result


def copy_companions(source,target,checkpoint_hash=None,corrupt_journal=False):
    """Fresh negative-control copies; preserve the real private checkpoint."""
    metadata=Path(str(source)+'.metadata').read_bytes();body=metadata[:-64]
    if checkpoint_hash:
        original=hashlib.sha256(source.read_bytes()).hexdigest().encode()
        assert body.count(original)==1
        body=body.replace(original,checkpoint_hash.encode())
    Path(str(target)+'.metadata').write_bytes(body+hashlib.sha256(body).hexdigest().encode())
    directory=Path(str(target)+'.journals');directory.mkdir();changed=False
    for path in Path(str(source)+'.journals').iterdir():
        if path.stat().st_size>=1024**2:
            memory_gate.disk_wait('CL9 journal integrity control copy',WORK/'disk-gates.jsonl')
        data=path.read_bytes()
        if corrupt_journal and not changed:
            data=data+b'corrupt';changed=True
        (directory/path.name).write_bytes(data)
    assert not corrupt_journal or changed


def continued(core,out,report):
    before=journal_offsets(out/'core');play_round(core,out,report,132)
    report['continuation_journals']=journal_tail(out/'core',before,out/'journal-tail')
    report['native_ui']=core.json('ui_state');report['observation']=core.json('observe')
    report['autosave']=core.json('take_autosave_requests')
    assert core.json('take_autosave_requests')['requests']==[]


def reload_branch(core,out,source,previous,mods):
    out.mkdir(exist_ok=True);report=dict(status='RUNNING',core=trace())
    report['core']['load']=core.open(out/'core',source/'saves/H131.c5rt',mods)
    core.json('observe')
    report['checkpoint']=cl3.compare_boundaries(source/'core',out/'core','final','initial')
    assert report['checkpoint']['observation_bytes_equal']
    report['checkpoint_journals']=journal_tail(out/'core',{},out/'checkpoint-journals')
    report['checkpoint_journal_comparison']=compare_journals(previous['checkpoint_journals'],report['checkpoint_journals'])
    assert core.json('ui_state')==previous['checkpoint_ui'],'Loaded native UI differs'
    assert core.execute('return CL9OldGeneration==nil,Game.GetTutorialLevel()',2)==[True,0]
    private=out/'saves';private.mkdir();gate('CL9 restored H131 metadata checkpoint')
    report['restored_save']=core.json('save_private',cl3.encoded(private),cl3.encoded(private/'H131-restored.c5rt'))
    metadata=lambda row:{k:v for k,v in row['metadata'].items() if k!='checkpoint_sha256'}
    assert metadata(report['restored_save'])==metadata(previous['save']), 'Restored session or journal metadata differs'
    continued(core,out,report)
    report['continued']=cl3.compare_boundaries(source/'core',out/'core',previous['core']['final_suffix'],report['core']['final_suffix'])
    assert report['continued']['observation_bytes_equal']
    assert report['native_ui']==previous['native_ui']
    report['journal_comparison']=compare_journals(previous['continuation_journals'],report['continuation_journals'])
    report['status']='PASS';cl3.write(out/'run.json',report);return report


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    parser.add_argument('--fresh-source',type=Path);args=parser.parse_args();configure();cl3.WORK=WORK/'snapshot-04'
    for key in ('CIV5_CL5_LAB_CASE','CIV5_CL7_LAB_CASE','CIV5_CL9_LAB_CASE','CIV5_R12_LAB_SCRIPT'):os.environ.pop(key,None)
    out=(WORK/args.name).resolve()
    if args.fresh_source:
        source=args.fresh_source;previous=cl3.read(source/'before-reload.json');core=SaveClient(BUNDLE,out)
        try:reload_branch(core,out,source,previous,source/'mods.json')
        finally:core.close()
        return
    memory_gate.disk_wait('CL9 save/reload preparation',WORK/'disk-gates.jsonl');out.mkdir();private=out/'saves';private.mkdir()
    save=WORK/'inputs'/cl3.SAVE;mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',core=trace(),input=cl3.info(save),refusals=[],harness=cl3.info(__file__),
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=SaveClient(BUNDLE,out);started=time.perf_counter()
    try:
        memory_gate.disk_wait('CL9 original-save private import',WORK/'disk-gates.jsonl')
        report['import']=json.loads(core.checked(core.dll.civ5core_import_save_copy(cl3.encoded(private),cl3.encoded(save),cl3.encoded(private/'owner-import.Civ5Save'))))
        assert report['import']['format']=='Civ5Save' and cl3.info(private/'owner-import.Civ5Save')['sha256']==report['input']['sha256']
        assert report['import']['metadata_status']=='embedded_header'
        original_mods=json.loads(report['import']['metadata']['ActivatedModsJSON'])
        expected=cl3.read(mods)['mods']
        assert sorted((m['ModID'].lower(),m['Version'],m['Name']) for m in original_mods)==sorted((m['id'],m['version'],m['name']) for m in expected)
        report['core']['load']=core.open(out/'core',private/'owner-import.Civ5Save',mods)
        turn(core,out,report,mandatory=lambda c,l,o:answer(c,out,report,l,o,canonical=True))
        assert core.json('observe')['turn']==129
        for unit in (1002,1003,1758):submit(core,out,report,next(a for a in core.json('legal_commands')['commands'] if a['type']=='fortify' and a['unit']==unit))
        turn(core,out,report,mandatory=lambda c,l,o:answer(c,out,report,l,o));assert core.json('observe')['turn']==130
        play_round(core,out,report,131)
        report['checkpoint_ui']=core.json('ui_state');report['checkpoint_observation']=core.json('observe')
        report['initial_autosave']=core.json('take_autosave_requests')
        checkpoint=private/'H131.c5rt';gate('CL9 private H131 save')
        report['save']=core.json('save_private',cl3.encoded(private),cl3.encoded(checkpoint))
        assert report['save']['layout']==2 and report['save']['turn']==131 and report['save']['metadata_status']=='hash-bound'
        assert core.header(private,checkpoint)==report['save']
        report['checkpoint_journals']=journal_tail(out/'core',{},out/'checkpoint-journals')
        assert not Path(str(checkpoint)+'.pending').exists()
        occupied=private/'metadata-collision.c5rt'
        Path(str(occupied)+'.metadata').write_text('retained collision sentinel',encoding='utf-8')
        assert not core.dll.civ5core_save_private(core.handle,cl3.encoded(private),cl3.encoded(occupied))
        report['refusals'].append(dict(case='metadata-collision',error=core.dll.civ5core_last_error().decode()))
        assert not occupied.exists() and not Path(str(occupied)+'.pending').exists()
        assert Path(str(occupied)+'.metadata').read_text()=='retained collision sentinel'
        journal_collision=private/'journal-collision.c5rt'
        Path(str(journal_collision)+'.journals').mkdir()
        assert not core.dll.civ5core_save_private(core.handle,cl3.encoded(private),cl3.encoded(journal_collision))
        report['refusals'].append(dict(case='journal-directory-collision',error=core.dll.civ5core_last_error().decode()))
        assert not journal_collision.exists() and not Path(str(journal_collision)+'.pending').exists()
        named=private/'Рим-H131.c5rt';gate('CL9 lossless ANSI private filename')
        report['named_save']=core.json('save_private',cl3.encoded(private),cl3.encoded(named))
        assert report['named_save']['path']==str(named) and core.header(private,named)==report['named_save']
        for label,path in (('overwrite',checkpoint),('escape',out/'escape.c5rt'),('traversal',private/'../traversal.c5rt'),
                           ('device',private/'NUL.c5rt'),('stream',str(private/'stream.c5rt')+':data')):
            assert not core.dll.civ5core_save_private(core.handle,cl3.encoded(private),cl3.encoded(path)),label
            report['refusals'].append(dict(case=label,error=core.dll.civ5core_last_error().decode()))
        outside=out/'outside-private';outside.mkdir();alias=private/'escape-junction'
        junction_env=dict(os.environ,CL9_TEST_JUNCTION=str(alias),CL9_TEST_TARGET=str(outside))
        subprocess.run(['powershell','-NoProfile','-Command',
            "$ErrorActionPreference='Stop'; New-Item -ItemType Junction -Path $env:CL9_TEST_JUNCTION -Target $env:CL9_TEST_TARGET | Out-Null"],
            env=junction_env,check=True)
        assert not core.dll.civ5core_save_private(core.handle,cl3.encoded(private),cl3.encoded(alias/'escape.c5rt'))
        report['refusals'].append(dict(case='reparse-escape',error=core.dll.civ5core_last_error().decode()))
        assert not (outside/'escape.c5rt').exists()
        assert not core.dll.civ5core_import_save_copy(cl3.encoded(private),cl3.encoded(save),cl3.encoded(checkpoint))
        report['refusals'].append(dict(case='import-overwrite',error=core.dll.civ5core_last_error().decode()))
        assert core.header(private,checkpoint)==report['save']
        assert core.json('observe')==report['checkpoint_observation']
        # Integrity and identity checks happen before teardown and preserve the live generation.
        data=checkpoint.read_bytes();broken=private/'corrupt-footer.c5rt'
        memory_gate.disk_wait('CL9 corrupt-header test copy',WORK/'disk-gates.jsonl')
        broken.write_bytes(data[:-1]+bytes([data[-1]^1]))
        assert not core.dll.civ5core_read_save_header(cl3.encoded(private),cl3.encoded(broken))
        report['refusals'].append(dict(case='corrupt-header',error=core.dll.civ5core_last_error().decode()))
        mismatch=private/'different-identity.c5rt'
        old_hash=report['save']['identity']['db_sha256'].encode()
        body=data[:-64].replace(old_hash,b'0'*64)
        memory_gate.disk_wait('CL9 incompatible-identity test copy',WORK/'disk-gates.jsonl')
        mismatched=body+hashlib.sha256(body).hexdigest().encode();mismatch.write_bytes(mismatched)
        copy_companions(checkpoint,mismatch,hashlib.sha256(mismatched).hexdigest())
        assert core.header(private,mismatch)['identity']['db_sha256']=='0'*64
        assert not core.dll.civ5core_validate_reload(core.handle,cl3.encoded(private),cl3.encoded(mismatch),
            cl3.encoded(cl3.WORK/'modded.db'),cl3.encoded(cl3.WORK/'localization.db'),cl3.encoded(mods))
        report['refusals'].append(dict(case='incompatible-identity',error=core.dll.civ5core_last_error().decode()))
        assert 'identity differs: db_sha256' in report['refusals'][-1]['error']
        damaged=private/'corrupt-journal.c5rt'
        memory_gate.disk_wait('CL9 journal integrity checkpoint copy',WORK/'disk-gates.jsonl')
        shutil.copyfile(checkpoint,damaged);copy_companions(checkpoint,damaged,corrupt_journal=True)
        assert not core.dll.civ5core_read_save_header(cl3.encoded(private),cl3.encoded(damaged))
        report['refusals'].append(dict(case='corrupt-journal',error=core.dll.civ5core_last_error().decode()))
        assert 'journal companion SHA256 mismatch' in report['refusals'][-1]['error']
        assert core.json('observe')==report['checkpoint_observation']
        core.checked(core.dll.civ5core_validate_reload(core.handle,cl3.encoded(private),cl3.encoded(checkpoint),
            cl3.encoded(cl3.WORK/'modded.db'),cl3.encoded(cl3.WORK/'localization.db'),cl3.encoded(mods)))
        continued(core,out,report)
        cl3.write(out/'before-reload.json',report)
        old=core.handle
        core.execute('CL9OldGeneration=true; UI.SetCityScreenUp(true); UI.incTurnTimerSemaphore()')
        report['teardown']=core.json('lua_prepare_reload',core.state)
        assert report['teardown']['order']==['GameEvents','pending','AI_progress','city_selection','locale']
        assert core.execute('return GameEvents==nil,Locale.ConvertTextKey==nil,pcall(CL9CachedLocale,"TXT_KEY_IGE_IGE")',3)==[True,True,False]
        assert not core.dll.civ5core_observe(old)
        core.close()
        report['same_process']=reload_branch(core,out/'same-process',out,report,mods)
        assert core.handle!=old and not core.dll.civ5core_observe(old)
        core.close()
        name=args.name+'-fresh'
        with (out/'fresh-process.log').open('wb') as log:
            child=subprocess.run([sys.executable,ROOT/'host/cl9_probe/save_reload.py','--name',name,'--fresh-source',str(out)],cwd=ROOT,env=os.environ,stdout=log,stderr=subprocess.STDOUT)
        assert child.returncode==0,'Fresh-process reload failed'
        report['fresh_process']=cl3.read(WORK/name/'run.json');assert report['fresh_process']['status']=='PASS'
        requests=report['initial_autosave']['requests']+report['autosave']['requests']
        report['autosave_producers']={key:dict(status='PASS' if any(r[key] for r in requests) else 'NOT RUN',
            occurrences=sum(bool(r[key]) for r in requests),reason='Native requests delivered at healthy human boundaries' if any(r[key] for r in requests) else 'No natural producer occurrence in this owner continuation')
            for key in ('initial','postTurn')}
        report['journal_history_cases']={key:dict(status='PASS' if int(report['save']['metadata'][key]) else 'NOT RUN',
            count=int(report['save']['metadata'][key]),reason='Nonzero checkpoint history restored with exact continuation' if int(report['save']['metadata'][key]) else 'No nonzero history at this owner checkpoint')
            for key in ('JournalUnitMessageSequence','JournalProductionRefundCount')}
        report['status']='PASS'
    except Exception as error:report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['seconds']=time.perf_counter()-started;report['input_after']=cl3.info(save)
        assert report['input_after']==report['input'];cl3.write(out/'run.json',report)


if __name__=='__main__':main()
