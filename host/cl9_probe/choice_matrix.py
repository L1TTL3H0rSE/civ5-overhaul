"""One native process at a time, retained failures, no timeout kills or cleanup."""
import argparse
import os
import subprocess
import sys
from common import ROOT,WORK,cl3,configure

CASES=('research','research_free','research_steal','policy','policy_branch','ideology','tenet',
       'ideology_switch','pantheon','religion_found','religion_enhance','reformation',
       'great_person','faith_great_person','production','event_choice','city_event_choice',
       'league_proposal','league_proposal_repeal','league_vote','league_repeal','league_abstain',
       'league_sequence','league_sequence_refusal')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    parser.add_argument('--cases',nargs='+',default=CASES);args=parser.parse_args();configure()
    out=WORK/args.name;out.mkdir();report=dict(status='RUNNING',rows=[])
    for case in args.cases:
        name=args.name+'-'+case;log=out/(case+'.log')
        with log.open('wb') as stream:
            child=subprocess.run([sys.executable,ROOT/'host/cl9_probe/choices.py','--name',name,'--case',case],
                                 cwd=ROOT,env=os.environ,stdout=stream,stderr=subprocess.STDOUT)
        receipt=WORK/name/'run.json'
        result=cl3.read(receipt) if receipt.exists() else dict(status='FAIL',error='No runtime receipt')
        report['rows'].append(dict(case=case,status=result['status'],exit=child.returncode,error=result.get('error'),reason=result.get('reason'),
            receipt=cl3.info(receipt) if receipt.exists() else None,log=cl3.info(log)))
        cl3.write(out/'run.json',report);print(case,result['status'],result.get('error',''),flush=True)
    report['status']='PASS' if all(r['status']=='PASS' for r in report['rows']) else 'PARTIAL'
    cl3.write(out/'run.json',report)


if __name__=='__main__':main()
