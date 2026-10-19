"""Bounded unchanged-client callback/response evidence, without full world snapshots."""
import argparse
from pathlib import Path
from common import WORK,cl3,configure


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    parser.add_argument('--driver',action='store_true')
    args=parser.parse_args();configure()
    if args.driver:
        from client import RUNTIME
        out=RUNTIME/'client/out'/('m2-'+args.name)
        command=next(r for r in cl3.read(out/'commands.json') if r['name']=='core')
        receipt=dict(command,driver_receipt=cl3.info(WORK/(args.name+'-client.json')),
            m1=cl3.read(out/'m1.json'),scope='Unchanged c4b_check --resume --m3 after its real M1 gate')
    else:
        receipt=cl3.read(WORK/(args.name+'-native.json'));out=Path(receipt['out'])
    source=out/'m3-ui-run.json';run=cl3.read(source);calls=cl3.read(out/'m2-calls.json')
    callbacks=[r for r in calls if r.get('event')=='Events.AILeaderMessage' and r.get('api')=='Lua.callback']
    report=dict(native=receipt,m3=cl3.info(source),status=run['status'],reason=run.get('reason'),
        decisions_completed=run['decisions_completed'],actions_completed=run['actions_completed'],
        checkpoints=list(run['checkpoints']),dispatch=run['pending_dispatch'],callbacks=callbacks,
        responses=[dict(request=r.get('request'),outcome=r.get('outcome'),transport=r.get('transport'),
            reply={k:r.get('reply',{}).get(k) for k in ('status','returned','scope')},
            input={k:(r.get('input') or {}).get(k) for k in ('context','control','step','pending_request')})
            for r in run['commands']],
        pending_callback_failures=run['pending_callback_failures'],
        last_control_query=run.get('last_control_query'),
        ai_progress_failure_count=len(run['ai_update_failures']),
        ai_progress_first_failures=run['ai_update_failures'][:2],
        binaries=cl3.read(out/'m2-profile.json')['core']['bundle_files'])
    target=WORK/(args.name+'-bounded.json');assert not target.exists();cl3.write(target,report)
    print(report['status'],report['reason'],'decisions',report['decisions_completed'],'actions',report['actions_completed'])
    print('leader callbacks',[(r['args'][:2],r['context'],r.get('completed')) for r in callbacks])


if __name__=='__main__':main()
