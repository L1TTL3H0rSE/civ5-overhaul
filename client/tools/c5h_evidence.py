"""Collect C5h receipts into stand/evidence/c5h-m3.json (bounded; hashes, no game files)."""
import datetime
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5g_check import STORAGE, usage

RUNS = STORAGE / 'runs/core/runs'
BUILDS = ('build-01', 'build-02', 'build-03', 'build-04', 'build-05', 'build-06')  # 04-06 on CL13


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def utc(seconds):
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).isoformat() if seconds else None


def gates(name):
    rows = [json.loads(l) for l in (OUT / name).read_text(encoding='utf-8').splitlines() if l.strip()]
    key = 'free_commit_mb' if 'memory' in name else 'free_e_gb'
    return dict(records=len(rows), waits=sum(1 for r in rows if r.get('wait_seconds')),
        wait_seconds=sum(r.get('wait_seconds', 0) for r in rows),
        minimum=min((r[key] for r in rows if key in r), default=None),
        minimum_c_gb=min((r['free_c_gb'] for r in rows if 'free_c_gb' in r), default=None))


def m3(step):
    out = RUNS / ('checks-' + step) / 'client/out'
    run = read(out / ('m2-' + step + '-m3') / 'm3-ui-run.json')
    resume = read(out / 'core/runs' / (step + '-m3') / 'client/out/m3-resume.json')
    frames = [dict(name=k, utc=utc(v.get('utc')), end_turn_text=v.get('end_turn_text'), sha256=v['sha256'],
                   active_players=v.get('active_players')) for k, v in run.get('frames', {}).items()]
    l128 = resume['frames']['L128']
    frames.append(dict(name='L128-HUD', utc=utc(l128.get('utc')), end_turn_text=l128.get('end_turn_text'), sha256=l128['sha256']))
    frames.sort(key=lambda f: f['utc'] or '')
    attempts = [dict(step=a['step'], status=a.get('status'), reason=a.get('reason'), control=a.get('control'),
        context=a.get('context'), pending_request=a.get('pending_request'),
        callbacks=[dict(context=c.get('context'), source=c.get('handler_source'), line=c.get('handler_line'),
                        phase=c.get('phase'), completed=c.get('completed'), diagnostic=c.get('diagnostic'))
                   for c in a.get('callbacks', [])], commands=len(a.get('commands', [])))
                for a in run['attempts']]
    routing = [dict(name=t['name'], ai_progress_index=t['ai_progress_index'], utc=utc(t['utc']),
        deferred_before=t['deferred_before'], end_turn_text_before=t['end_turn_text_before'],
        end_turn_text_after=t['end_turn_text_after'],
        listeners=[dict(context=l.get('context'), completed=l.get('completed'), diagnostic=l.get('diagnostic'))
                   for l in t['listeners']]) for t in resume.get('turn_end_routing') or []]
    return dict(report=identity(out / ('m2-' + step + '-m3') / 'm3-ui-run.json'), status=run['status'],
        reason=run.get('reason'), decisions=run['decisions_completed'], actions=run['actions_completed'],
        continuation=dict(scheduler=resume.get('scheduler'), origin=[c.get('origin') for c in resume['commands']],
            request=[c.get('request') for c in resume['commands']], outcome=[c.get('outcome') for c in resume['commands']],
            scheduled_utc=utc(resume.get('scheduled_utc')), returned_utc=utc(resume.get('returned_utc')),
            posted_input_before_first_decision=0, end_turn_text_after=resume.get('end_turn_text_after')),
        turn_end_routing=routing, timeline=frames, dispatch=run.get('pending_dispatch'), attempts=attempts,
        commands=[dict(request=x.get('request'), outcome=x.get('outcome'), origin=x.get('origin')) for x in run.get('commands') or []],
        response_refusals=[dict(request=r.get('request'), error=r.get('error'), outcome=r.get('outcome'))
                           for r in run.get('response_refusals') or []],
        ai_update_failures=len(run.get('ai_update_failures') or []), checkpoints=sorted(run.get('checkpoints', {})))


def prefix(left, right):
    a, b = (read(p) for p in (left, right))
    same = lambda f: f(a) == f(b)
    fields = dict(
        pending_legal=same(lambda r: r['checkpoints']['T128-leader-1']['legal']),
        pending_ui=same(lambda r: r['checkpoints']['T128-leader-1']['ui']),
        pending_observation=same(lambda r: r['checkpoints']['T128-leader-1']['observation_sha256']),
        france_frame=same(lambda r: r['frames']['T128-leader-1']['sha256']),
        dispatch=same(lambda r: r['pending_dispatch']),
        answer_request=same(lambda r: [x.get('request') for x in r['response_refusals']]),
        answer_callbacks=same(lambda r: [(c['context'], c['completed'], c.get('diagnostic')) for c in r['attempts'][0]['callbacks']]),
        status=same(lambda r: (r['status'], r['reason'], r['decisions_completed'], r['actions_completed'])))
    return dict(left=identity(left), right=identity(right), fields=fields, equal=all(fields.values()),
        scope='Prefix to the Back boundary only; R129/H130 full-script comparison NOT RUN (script incomplete).')


def main():
    prep = read(OUT / 'c5h-preparation.json')
    evidence = dict(task='C5h', role='IMPLEMENTER 14a', branch='codex/C5h', bundle='cl12',
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        bundle_sums=prep['sums'], bundle_files={Path(r['copy']['path']).name: r['copy']['sha256']
            for r in prep['copies'] if '\\core\\' in r['copy']['path'] and r['copy']['path'].endswith(('.dll', '.exe'))},
        preparation=identity(OUT / 'c5h-preparation.json'), builds={}, c7d={}, frames={})
    cl13 = OUT / 'c5h-preparation-cl13.json'
    if cl13.exists():
        prep13 = read(cl13)
        evidence['cl13'] = dict(preparation=identity(cl13), sums=prep13['sums'], builds=['build-04', 'build-05', 'build-06'],
            bundle_files={Path(r['copy']['path']).name: r['copy']['sha256'] for r in prep13['copies']
                          if '\\core\\' in r['copy']['path'] and r['copy']['path'].endswith(('.dll', '.exe'))})
    for step in BUILDS:
        receipt = read(OUT / ('c5h-' + step + '.json'))
        evidence['builds'][step] = dict(executable=receipt['executable'], status=receipt['status'], m1=receipt['m1'],
            sv=receipt['sv'], m2={k: receipt['m2'][k] for k in ('count', 'gained', 'lost', 'addins_executed', 'addins_completed')},
            schema={c['name']: c['exit'] for c in receipt['commands'] if c['name'].startswith('schema')},
            m3=m3(step), receipt=identity(OUT / ('c5h-' + step + '.json')))
        for kind in ('accept', 'fresh-post'):
            path = OUT / ('c5h-m4-run-' + step + '-' + kind + '.json')
            if path.exists():
                r = read(path)
                evidence['c7d'].setdefault(step, {})[kind] = dict(exit=r['exit'], seconds=round(r['seconds']),
                    ui_result=r['ui_result'], owner_listing_equal=r['owner_listing']['equal'], receipt=identity(path))
        for kind in ('manual', 'quick', 'fresh-post'):
            path = OUT / ('c5h-m4-' + step + '-' + kind + '-equality.json')
            if path.exists():
                evidence['c7d'].setdefault(step, {})[kind + '_equal'] = dict(equal=read(path)['equal'], receipt=identity(path))
        frames = OUT / ('c5h-frames-m2-' + step + '-m3.json')
        if frames.exists():
            evidence['frames'][step] = [dict(phase=r['phase'], source_sha256=r['source']['sha256'],
                preview=Path(r['preview']['path']).name, preview_sha256=r['preview']['sha256']) for r in read(frames)]
    repeat = RUNS / 'checks-build-03/client/out/m2-repeat-03/m3-ui-run.json'
    left = RUNS / 'checks-build-03/client/out/m2-build-03-m3/m3-ui-run.json'
    evidence['repeat'] = prefix(left, repeat) if repeat.exists() else 'NOT RUN'
    evidence['gates'] = dict(memory=gates('memory-gates.jsonl'), disk=gates('disk-gates.jsonl'))
    waits = OUT / 'native-process-waits.jsonl'
    evidence['gates']['native_process_waits'] = len(waits.read_text().splitlines()) if waits.exists() else 0
    evidence['storage_bytes'] = usage()
    path = REPO / 'stand/evidence/c5h-m3.json'
    data = json.dumps(evidence, indent=1) + '\n'
    assert len(data.encode()) < 1 << 20, 'evidence must stay below 1 MiB'
    path.write_text(data, encoding='utf-8')
    print('wrote', path, len(data))


if __name__ == '__main__':
    main()
