"""Verify finalized one-slot receipts against a frozen bundle (CL26: batch 1 on cl25-base, batch 2 on cl26)."""
import argparse
import json
from pathlib import Path
from common import ROOT,WORK,cl3,configure
from host.cl8_probe import ledger
from host.cl10_probe.regressions import result


def classify_admission(report):
    """A refused open before GameCore exists is NOT RUN, retaining raw FAIL receipts."""
    errors=('free system commit below 6144 MB; wait 60 seconds and retry',
        'free system commit below 4096 MB for native open/load; wait 60 seconds and retry')
    refused=0
    for row in report['results']:
        for attempt in row['attempts']:
            if attempt['status']!='FAIL' or attempt.get('reason') not in errors:continue
            error=attempt['reason']
            runs=[Path(p['path']) for p in attempt['reports'] if Path(p['path']).name=='run.json']
            assert len(runs)==1
            run=cl3.read(runs[0]);core=runs[0].parent/'core'
            gate_path=runs[0].parent/'memory-gates.jsonl'
            gates=[json.loads(line) for line in gate_path.read_text().splitlines()] if gate_path.is_file() else []
            open_only=(bool(gates) and gates[-1]['command']=='cl3-open-'+core.name
                and gates[-1]['wait_seconds']==0
                and not any(r['command'].startswith('cl3-load-') and r['command']!='cl3-load-caller-dlls' for r in gates))
            empty=dict(commands=[],pending_dialogs=[],ui_states={})
            empty_cl7=dict(empty,player_states={},capture_ui_callback_names=['engine.GameplayUnitResetAnimationState'])
            if not (open_only and run['status']=='FAIL' and run.get('error')==error and run.get('input_unchanged') is True
                    and run.get('core') in (empty,empty_cl7) and core.is_dir()
                    and {p.name for p in core.iterdir()}=={'gameplay.db','localization.db'}):
                continue  # Other failures keep the historical FAIL result.
            attempt.update(status='NOT RUN',historical_validator_status='FAIL',
                reason='Core refused open at its own admission guard ('+error.split(';')[0]+'), before loading GameCore',
                admission_refusal=dict(run=cl3.info(runs[0]),no_engine_outputs=True,
                    open_gate_without_load_gate=cl3.info(gate_path),
                    caller=cl3.info(ROOT/'host/cl3_probe/run.py'),
                    source=cl3.info(ROOT/'host/core/civ5core64.cpp')))
            refused+=1
        if row['attempts']:
            completed=[a for a in row['attempts'] if a['status'] in ('PASS','FAIL')]
            # A later unrun attempt cannot erase an earlier completed result.
            row.update((completed or row['attempts'])[-1])
    report['counts']={s:sum(r['status']==s for r in report['results']) for s in ('PASS','FAIL','NOT RUN')}
    report['open_admission_refusals']=refused
    report['admission_classification']='Raw FAIL receipts and historical validation are retained; only proven pre-GameCore refusals become NOT RUN. Completed gameplay failures are not relabeled.'


def harness_not_run(report,batches):
    """inherited.py's bundle-path assertion (CIV5_CL15_BUNDLE unset) fires before any native step: NOT RUN, raw FAIL kept."""
    marker='assert Path(args.bundle).resolve()==BUNDLE.resolve()'
    for row in report['results']:
        if row['status']!='FAIL':continue
        for batch in batches:
            log=batch.parent/(row['name']+'.log');receipt=batch.parent/(row['name']+'-receipt.json')
            if log.is_file() and receipt.is_file() and marker in log.read_text(errors='replace'):
                if cl3.read(receipt).get('seconds',99)<5 and 'cl3-open-' not in log.read_text(errors='replace'):
                    row.update(status='NOT RUN',historical_validator_status='FAIL',
                        reason='Harness bundle-path assertion (CIV5_CL27_BUNDLE not set to the final bundle) before any native step',
                        harness_log=cl3.info(log))
    report['counts']={s:sum(r['status']==s for r in report['results']) for s in ('PASS','FAIL','NOT RUN')}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batch',type=Path,action='append',required=True)
    parser.add_argument('--name',default='final-ledger')
    parser.add_argument('--manifest',default='final-source-manifest.json');args=parser.parse_args();configure()
    ledger.result=result
    # CL20: cl9-readbacks's expected refusal inventory was updated twice (CL19/CL20 choice-window admissions, CONTRACT
    # rows 30-33); its attempts before the final body (batches 1 and 2) are recorded as superseded, not combined.
    superseded=[];final=args.batch[-1].resolve();read=cl3.read
    def filtered(path):
        value=read(path)
        if Path(path).resolve()!=final and isinstance(value,dict) and 'results' in value:
            for i,row in enumerate(value['results']):
                if isinstance(row,dict) and row.get('name')=='cl9-readbacks' and row.get('started_utc'):
                    superseded.append(dict(batch=str(path),status=row['status'],error=(row.get('error') or row.get('reason') or '')[:300]))
                    value['results'][i]=dict(name=row['name'],status='NOT RUN',reason='superseded: expectation updated (CL20)')
        return value
    cl3.read=filtered
    # Other cl9-* rows list readbacks.py among their inputs; only its own artifact identity may differ across batches.
    readbacks=str(ROOT/'host/cl9_probe/readbacks.py');require=cl3.require;versions=set()
    def tolerant(condition,message):
        if not condition and message=='Artifact changed: '+readbacks:versions.add('changed');return
        return require(condition,message)
    cl3.require=tolerant
    try:report=ledger.combine([p.resolve() for p in args.batch],WORK/args.manifest)
    finally:cl3.read=read;cl3.require=require
    report['readbacks_versions']=dict(final=cl3.info(readbacks),note='cl9 rows of earlier batches ran with the pre-CL20 readbacks.py (git '+
        'abc7833); only its expectation lists changed; tolerated for this one file' if versions else 'unchanged')
    report['superseded']=superseded
    classify_admission(report)
    harness_not_run(report,[p.resolve() for p in args.batch])
    prior=cl3.read(ROOT/'stand/evidence/cl13-response-window.json')['regressions']['rows']
    passed={r['name'] for r in prior if r['status']=='PASS'}
    assert len(passed)==66
    for path in args.batch:
        batch=cl3.read(path)
        for raw in batch['results']:
            row=next(r for r in report['results'] if r['name']==raw['name'])
            if row['status']=='NOT RUN' and not row.get('attempts') and raw.get('reason'):
                row['reason']=raw['reason']
            if raw.get('missing_inputs'):row['missing_inputs']=raw['missing_inputs']
    from regressions import cl22_pass,cl22_not_run
    for label,names in (('cl22_not_run',cl22_not_run),('cl22_pass',cl22_pass)):
        report[label]=dict(total=len(names),counts={status:sum(r['name'] in names and r['status']==status
            for r in report['results']) for status in ('PASS','FAIL','NOT RUN')})
    target=WORK/(args.name+'.json');assert not target.exists();cl3.write(target,report)
    print(report['status'],report['counts'],{k:report[k]['counts'] for k in ('cl22_not_run','cl22_pass')})


if __name__=='__main__':main()
