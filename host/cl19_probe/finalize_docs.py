"""CL18: fill the regression ledger and gate totals into README/REPORT/HANDOFF and write the pipeline status."""
import argparse
import glob
import json
from pathlib import Path
from common import ROOT,WORK,cl3

E=Path('E:/civ5-cl18-20261018')
STATUS_FILE=ROOT.with_name('civ5')/'host/work/pipeline/CL18/impl-status.md'


def gates():
    rows=lambda pattern:[json.loads(l) for f in glob.glob(pattern,recursive=True)
        for l in Path(f).read_text(encoding='utf-8',errors='replace').splitlines() if l.startswith('{')]
    mem=sum((rows(str(E)+'/'+p+'/**/'+n) for p in ('host-work','historical')
        for n in ('memory-gates.jsonl','engine-memory-gates.jsonl','running-memory-gates.jsonl')),[])
    disk=sum((rows(str(E)+'/'+p+'/**/disk-gates.jsonl') for p in ('host-work','historical')),[])
    free=[r['free_commit_mb'] for r in mem if 'free_commit_mb' in r]
    return dict(memory=len(mem),memory_waits=sum(r.get('wait_seconds',0)>0 for r in mem),min_free_commit_mb=round(min(free)),
        disk=len(disk),disk_waits=sum(r.get('wait_seconds',0)>0 for r in disk),
        min_e_gb=round(min(r['e_free_gb'] for r in disk if 'e_free_gb' in r),1),
        min_c_gb=round(min(r['c_free_gb'] for r in disk if 'c_free_gb' in r),1))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--ledger',required=True)
    parser.add_argument('--status',required=True);args=parser.parse_args()
    ledger=cl3.read(WORK/args.ledger);counts=ledger['counts'];tiers={k:ledger[k]['counts'] for k in ('cl17_fail','cl17_not_reached','cl17_pass')}
    fails=[r for r in ledger['results'] if r['status']=='FAIL']
    g=gates()
    regress=(f"**{counts['PASS']} PASS / {counts['FAIL']} FAIL / {counts['NOT RUN']} NOT RUN** on the final bundle (one native slot, "
        f"batches cl18-batch-1 and cl18-batch-2b, each within 110 minutes). CL17's 3 FAIL rows: {tiers['cl17_fail']['PASS']} PASS, "
        f"{tiers['cl17_fail']['FAIL']} FAIL. CL17's 93 unreached rows: {tiers['cl17_not_reached']['PASS']} PASS, {tiers['cl17_not_reached']['FAIL']} FAIL, "
        f"{tiers['cl17_not_reached']['NOT RUN']} NOT RUN. CL17's 64 PASS rows: {tiers['cl17_pass']['PASS']} PASS, {tiers['cl17_pass']['FAIL']} FAIL, "
        f"{tiers['cl17_pass']['NOT RUN']} NOT RUN (budget; cl2 missing inputs)."
        +(' FAIL rows: '+'; '.join(f"{r['name']} ({(r.get('reason') or '')[:120]})" for r in fails)+'.' if fails else ''))
    causes=("The CL17 FAIL causes were stale expectations. The cl9-choice and cl9-readbacks refusal inventories did not know "
        "the CL16 window reads (`window_reads`, additive) or the CL15–CL17 returned-choice ABI/UI admissions. "
        "cl9-mandatory-checkpoint compared the CL13 `running-memory-gates.jsonl` admission telemetry as a gameplay journal; "
        "CL12 already excludes it the same way.")
    gate_text=(f"Memory: {g['memory']} gate records, {g['memory_waits']} waits, minimum free commit {g['min_free_commit_mb']} MB. "
        f"Disk: {g['disk']} records, {g['disk_waits']} waits, minimum E {g['min_e_gb']} GB, C {g['min_c_gb']} GB. Nothing was killed; "
        "Docker untouched; nothing written to C: (besides the worktree) or D:.")
    readme=ROOT/'host/core/README.md';text=readme.read_text(encoding='utf-8')
    old='**Regressions** on the final bundle: see the ledger summary below (filled in when the queue ends).\n\n<!-- CL18-REGRESSIONS -->'
    assert old in text;readme.write_text(text.replace(old,'### Regressions\n\n'+regress+' '+causes+'\n\n'+gate_text),encoding='utf-8')
    report=Path(E/'report-cl18.md').read_text(encoding='utf-8').replace('@@STATUS@@',args.status).replace('@@REGRESSIONS@@',regress+' '+causes).replace('@@GATES@@',gate_text)
    path=ROOT/'host/REPORT.md';path.write_text(report+'\n'+path.read_text(encoding='utf-8'),encoding='utf-8')
    hand=Path(E/'handoff-cl18.md').read_text(encoding='utf-8').replace('@@STATUS@@',args.status).replace('@@REGRESSIONS@@',
        f"{counts['PASS']} PASS / {counts['FAIL']} FAIL / {counts['NOT RUN']} NOT RUN (CL17's 3 FAIL rows {tiers['cl17_fail']['PASS']}/3 PASS)")
    handoff=ROOT/'HANDOFF.md';lines=handoff.read_text(encoding='utf-8').split('\n')
    assert lines[0].startswith('# Handoff') and lines[2]=='---'
    handoff.write_text('\n'.join(lines[:4])+'\n'+hand.rstrip()+'\n\n'+'\n'.join(lines[4:]),encoding='utf-8')
    cl3.write(WORK/'final-gates.json',g)
    print(regress);print(gate_text)
    return counts,tiers,g


if __name__=='__main__':main()
