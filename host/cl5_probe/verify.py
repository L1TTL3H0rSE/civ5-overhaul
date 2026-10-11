"""Read-only CL3 preserved-reference and CL4 repeat checks, matching R12 integration."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl5_probe.evidence import info,receipt,WORK,BASE
from host import memory_gate


def compare(left,right):
    a,b=info(left),info(right)
    return dict(left=a,right=b,bytes_equal=a is not None and b is not None and a['bytes']==b['bytes'] and a['sha256']==b['sha256'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--run-prefix',default='cl5-qualified-regressions')
    args=parser.parse_args(); out=args.out.resolve()
    assert WORK in out.parents and not out.exists(),'fresh private verification receipt required'
    memory_gate.disk_wait('cl5-integration-verification',WORK/'disk-gates.jsonl')
    pinned=receipt(ROOT/'stand/evidence/r12-owner-game.json')['integration']['verification']
    assert info(pinned['path'])==pinned,'R12 verification reference changed'
    reference=receipt(pinned['path'])
    report=dict(status='RUNNING',tolerance=0,reference=pinned,cl3={},cl4={})
    try:
        for label,counts in [('t129',(50,2)),('t130',(54,2))]:
            group=reference['cl3_original_bytes']['integration-'+label]
            assert tuple(len(group[k]) for k in ('byte_equal','declared_r12_delta'))==counts
            baseline=Path('D:/civ5-r12/work/cl3/integration-'+label)
            current=BASE/'cl3'/(args.run_prefix+'-cl3-'+label)
            assert receipt(current/'run.json')['status']=='PASS'
            rows=[]
            for row in group['byte_equal']+group['declared_r12_delta']:
                source=row['right']; assert info(source['path'])==source,'preserved CL3 reference changed'
                rows.append(compare(source['path'],current/Path(source['path']).relative_to(baseline)))
            report['cl3'][label]=rows
            assert all(r['bytes_equal'] for r in rows),'CL3 differs from accepted R12 integration'
        a=BASE/'cl4'/(args.run_prefix+'-cl4-a'); b=BASE/'cl4'/(args.run_prefix+'-cl4-b')
        old=Path(reference['cl4_repeat_bytes'][0]['left']['path']).parents[1]
        left,right=receipt(a/'run.json'),receipt(b/'run.json')
        assert left['status']==right['status']=='PASS'
        for field in ('cl4_repeat_bytes','cl4_callback_bytes'):
            report['cl4'][field]=[compare(a/Path(r['left']['path']).relative_to(old),b/Path(r['left']['path']).relative_to(old)) for r in reference[field]]
            assert all(r['bytes_equal'] for r in report['cl4'][field]),field+' differs'
        fields=reference['cl4_repeated_bridge_fields']
        report['cl4']['bridge_fields']={field:left['core'][field]==right['core'][field] for field in fields}
        assert all(report['cl4']['bridge_fields'].values()),'CL4 bridge readback differs'
        report['status']='PASS'
    except (AssertionError,KeyError,OSError) as error: report.update(status='FAIL',error=str(error))
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(report['status'],report.get('error',''))
    return int(report['status']!='PASS')


if __name__=='__main__': raise SystemExit(main())
