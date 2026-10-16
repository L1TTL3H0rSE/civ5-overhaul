"""Compare retained CL10 runs without accepting an unfinished UI script as M3."""
import argparse
from pathlib import Path

from c4b_profile import OUT, REPO, identity, write
from c5b_compare import JOURNALS, differences, equal, hud, observation_path, optional_equal, read, stream
from c5d_snapshot_check import byte_delta, sealed
from c5f_check import STORAGE


def client(directory):
    assert directory.resolve().is_relative_to(STORAGE)
    run, resume = read(directory / 'm3-ui-run.json'), read(directory / 'm3-resume.json')
    core = read(directory / 'm2-core.json')
    assert core['close_success'] and run['status'] == 'BLOCKED'
    assert run['actions_completed'] == run['decisions_completed'] == 0
    commands = resume['commands']
    assert len(commands) == 1 and commands[0]['reply']['status'] == 'pending_decision'
    assert commands[0]['after_legal']['diplomacy']['from'] == 9
    assert commands[0]['after_legal']['diplomacy']['state'] == 12
    output = directory.parent / 'core/runs' / directory.name.removeprefix('m2-') / 'client/out/run'
    assert (output / 'state_step_1.bin').exists()
    effects = read(directory / 'm2-effects.json')
    return dict(report=identity(directory / 'm3-ui-run.json'), reason=run['reason'],
        decisions=0, actions=0, commands=[dict(request=c['request'], transport=c['transport'],
        outcome=c['outcome'], reply={k:c['reply'].get(k) for k in ('status','turn','phase')}) for c in commands],
        pending_dispatch=run['pending_dispatch'], hud_before=hud(read(directory / 'm2-tree.json')),
        native_T128_hud=core['state']['hud_values'], hud_after='NOT RUN: R129/H130 not reached',
        raw_core=stream(resume['raw_core_events']), raw_ui=stream(resume['raw_ui_callbacks']),
        ai_progress=dict(callbacks=len(effects['cl8_ai_progress']), frames=effects.get('cl8_ai_frames_rendered',0),
            handler_results=effects.get('cl8_ai_handler_results',[])),
        save=read(directory / 'save-identity.json')), output


def reference(name):
    receipt = read(OUT / ('c5f-reference-' + name + '.json'))
    directory = Path(receipt['output'])
    run = read(directory / 'run.json')
    assert receipt['status'] == run['status'] == run['m3'] == 'PASS'
    assert receipt['protected_inputs_unchanged']
    commands = run['core']['commands']
    checkpoints = {}
    for label, command in (('R129',commands[0]),('H130',commands[-1])):
        observation = observation_path(directory / 'core', command['reply'])
        observed = read(observation)
        checkpoints[label] = dict(observation=identity(observation), turn=observed['turn'],
            economy={k:v for k,v in observed['own']['details']['economy'].items() if not isinstance(v,(dict,list))})
    return dict(receipt=identity(OUT / ('c5f-reference-' + name + '.json')), run=identity(directory / 'run.json'),
        status='PASS', qualification='CL5 wire probe including rejected notification dismissal; no original UI acceptance',
        commands=[dict(request=c['request'], reply={k:c['reply'].get(k) for k in ('status','turn','phase','error')}) for c in commands],
        decisions=[dict(request=p['request'], answer=p['answer'], speaker=p['legal']['diplomacy']['from'],
            state=p['legal']['diplomacy']['state']) for p in run['core']['pending_dialogs']],
        core_vs_host=dict(status=run['host']['status'], comparisons=run['host']['comparisons'],
            ui_states=run['host']['ui_state_comparisons'], journals=run['host']['journals']),
        checkpoints=checkpoints), directory / 'core'


def cache_exception(output):
    contract = read(REPO / 'stand/evidence/cl8-attached-client.json')['snapshot_hash']
    receipts = {k:sealed(contract[k]) for k in ('baseline','reproduction')}
    reports = {k:read(Path(v['path'])) for k,v in receipts.items()}
    dumps = {k:sealed(v['state_dump']) for k,v in reports.items()}
    current = identity(output / 'state_step_1.bin')
    with Path(dumps['baseline']['path']).open('rb') as a, Path(current['path']).open('rb') as b:
        delta = byte_delta(a,b)
    changes = differences(reports['baseline']['snapshot'], read(output / 'snap_step_1.json'))
    passed = (delta['equal_length'] and delta['different_bytes'] == contract['different_bytes'] and
        delta['different_ranges'] == contract['different_ranges'] and current['sha256'] == dumps['reproduction']['sha256'] and
        [r['path'] for r in changes] == ['$.volatile.state_hash_players'] and
        reports['baseline']['snapshot']['volatile']['state_hash_players'] == contract['baseline_hash'] and
        read(output / 'snap_step_1.json')['volatile']['state_hash_players'] == contract['reproduced_hash'])
    assert passed, 'FAIL: snapshot difference exceeds exact CL8 byte exception'
    return dict(status='PASS', normalization=False, scope='first T128 pending only', receipts=receipts,
        dumps=dumps, current=current, delta=delta, snapshot_differences=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clients', nargs=2, type=Path, required=True)
    parser.add_argument('--references', nargs=2, required=True)
    args = parser.parse_args()
    clients = [client(path) for path in args.clients]
    references = [reference(name) for name in args.references]
    a,b = [c[1] for c in clients]
    repeat = {name:equal(a/name,b/name) for name in ('obs_step_1_p0.json','snap_step_1.json','state_step_1.bin','commands.jsonl',*JOURNALS) if (a/name).exists() and (b/name).exists()}
    assert all(row['equal'] for row in repeat.values()), 'client repeated prefix differs'
    raw = [read(path/'m3-resume.json') for path in args.clients]
    raw_repeat = {key:raw[0][key] == raw[1][key] for key in ('raw_core_events','raw_ui_callbacks')}
    ref = references[0][1]
    pending = dict(observation=equal(a/'obs_step_1_p0.json',ref/'obs_step_1_p0.json'),
        snapshot_differences=differences(read(ref/'snap_step_1.json'),read(a/'snap_step_1.json')),
        exact_CL8_exception=[cache_exception(c[1]) for c in clients],
        command_prefix_equal=(ref/'commands.jsonl').read_bytes().startswith((a/'commands.jsonl').read_bytes()),
        journals={n:dict(equal=(ref/n).read_bytes().startswith((a/n).read_bytes()), bytes=(a/n).stat().st_size)
            if (a/n).exists() and (ref/n).exists() else dict(equal=None,status='NOT PRODUCED at pending boundary') for n in JOURNALS})
    assert pending['observation']['equal'] and pending['command_prefix_equal']
    assert [r['path'] for r in pending['snapshot_differences']] == ['$.volatile.state_hash_players']
    assert all(r['equal'] is not False for r in pending['journals'].values())
    repeated_reference = {label:equal(Path(references[0][0]['checkpoints'][label]['observation']['path']),
        Path(references[1][0]['checkpoints'][label]['observation']['path'])) for label in ('R129','H130')}
    repeated_reference['journals'] = {n:optional_equal(references[0][1]/n,references[1][1]/n) for n in JOURNALS}
    assert all(repeated_reference[k]['equal'] for k in ('R129','H130'))
    assert all(r['equal'] for r in repeated_reference['journals'].values())
    report = dict(status='PARTIAL', client_M3='FAIL: first original leader callback blocked',
        client_vs_standalone_R129_H130='NOT RUN', full_script_repeat='NOT RUN',
        CL8_canonical_attached_R129='NOT RUN: client never produces attached R129 checkpoint',
        original_game_reference='NOT RUN: original launch prohibited; elevated Steam',
        clients=[c[0] for c in clients], references=[r[0] for r in references],
        client_pending_repeat=repeat, client_raw_stream_repeat=raw_repeat,
        pending_journals_not_produced=[n for n in JOURNALS if not (a/n).exists() or not (b/n).exists()],
        client_vs_standalone_pending=pending, standalone_repeat=repeated_reference)
    write(OUT/'c5f-comparison.json',report)
    print('PASS exact repeated pending prefix and standalone repeat; full UI M3 remains blocked')


if __name__ == '__main__':
    main()
