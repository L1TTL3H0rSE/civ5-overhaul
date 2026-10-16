"""Private mutation/reload services refuse a real suspended AI diplomacy boundary."""
import argparse
import os
from common import WORK,BUNDLE,cl3,configure,gate
from save_reload import SaveClient,trace,answer
from host.cl5_probe.interactive import turn


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure();cl3.WORK=WORK/'snapshot-04'
    for key in ('CIV5_CL5_LAB_CASE','CIV5_CL7_LAB_CASE','CIV5_CL9_LAB_CASE','CIV5_R12_LAB_SCRIPT'):
        os.environ.pop(key,None)
    out=(WORK/args.name).resolve();out.mkdir();private=out/'saves';private.mkdir()
    save=WORK/'inputs'/cl3.SAVE;mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',marked=False,core=trace(),input=cl3.info(save),harness=cl3.info(__file__),
        refusals=[],binaries=[cl3.info(BUNDLE/n) for n in
        ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=SaveClient(BUNDLE,out);original=core.json

    def checked(name,*args):
        result=original(name,*args)
        if name!='end_turn_interactive' or result.get('decision_kind')!='diplomacy' or report['refusals']:
            return result
        observation=original('observe');legal=original('legal_commands')
        report['boundary']=dict(turn=result['turn'],decision_kind=result['decision_kind'],
            diplomacy_state=legal['diplomacy']['state'])
        root=cl3.encoded(private);path=cl3.encoded(private/'refused.c5rt')
        for operation,arguments in (
            ('save_private',(core.handle,root,path)),
            ('validate_reload',(core.handle,root,path,cl3.encoded(cl3.WORK/'modded.db'),
                                cl3.encoded(cl3.WORK/'localization.db'),cl3.encoded(mods))),
            ('load_private',(core.handle,root,path)),
            ('enable_autosave_requests',(core.handle,)),
            ('take_autosave_requests',(core.handle,)),
            ('lua_prepare_reload',(core.handle,core.state))):
            value=getattr(core.dll,'civ5core_'+operation)(*arguments)
            error=core.dll.civ5core_last_error().decode()
            assert not value and ('reenter' in error or 'diplomacy' in error),(operation,value,error)
            assert original('observe')==observation and original('legal_commands')==legal
            assert not list(private.iterdir()),'Refused private service created an artifact'
            report['refusals'].append(dict(operation=operation,error=error,unchanged=True))
        assert core.execute('return type(Game),type(GameEvents)',2)==['table','table']
        return result

    core.json=checked
    try:
        report['core']['load']=core.open(out/'core',save,mods)
        turn(core,out,report,mandatory=lambda c,l,o:answer(c,out,report,l,o,canonical=True))
        assert len(report['refusals'])==6 and original('observe')['turn']==129
        report['autosave']=original('take_autosave_requests')
        assert any(r['postTurn'] for r in report['autosave']['requests']),'Refusal consumed pending AutoSave requests'
        gate('CL9 healthy checkpoint after private diplomacy refusals')
        report['positive_save']=original('save_private',cl3.encoded(private),cl3.encoded(private/'H129.c5rt'))
        assert report['positive_save']['turn']==129
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_after']=cl3.info(save)
        assert report['input']==report['input_after'];cl3.write(out/'run.json',report)


if __name__=='__main__':main()
