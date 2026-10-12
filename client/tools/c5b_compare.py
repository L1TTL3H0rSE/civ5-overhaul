"""Compare retained C5b runs; a blocked UI prefix never becomes an M3 PASS."""
import argparse
from collections import Counter
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity

ROOT = Path('D:/civ5-c5b-20261012')
JOURNALS = ('combat.jsonl', 'city_damage.jsonl', 'diplomacy.jsonl', 'trade_actions.jsonl')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def observation_path(output, reply):
    assert reply['active_player'] == 0
    snapshot = Path(reply['snapshot']).name
    assert snapshot.startswith('snap_') and snapshot.endswith('.json')
    return output / ('obs_' + snapshot[5:-5] + '_p0.json')


def equal(left, right):
    a, b = identity(left), identity(right)
    return dict(equal=a['sha256'] == b['sha256'], left=a, right=b)


def optional_identity(path):
    return identity(path) if path.exists() else dict(path=str(path), status='NOT WRITTEN')


def optional_equal(left, right):
    return equal(left, right) if left.exists() and right.exists() else dict(
        equal=None, status='NOT RUN: at least one journal was not produced', left=optional_identity(left), right=optional_identity(right))


def differences(left, right, path='$', limit=12):
    if left == right:
        return []
    if isinstance(left, dict) and isinstance(right, dict):
        rows = []
        for key in sorted(left.keys() | right.keys()):
            if key not in left or key not in right:
                rows.append(dict(path=path + '.' + key, left=str(left[key])[:240] if key in left else '<missing>',
                                 right=str(right[key])[:240] if key in right else '<missing>'))
            else:
                rows += differences(left[key], right[key], path + '.' + key, limit - len(rows))
            if len(rows) >= limit:
                break
        return rows
    if isinstance(left, list) and isinstance(right, list) and len(left) == len(right):
        rows = []
        for i, (a, b) in enumerate(zip(left, right)):
            rows += differences(a, b, path + '[' + str(i) + ']', limit - len(rows))
            if len(rows) >= limit:
                break
        return rows
    return [dict(path=path, left=str(left)[:240], right=str(right)[:240])]


def stream(rows):
    sequence = [r['seq'] for r in rows]
    return dict(count=len(rows), first=sequence[0] if rows else None, last=sequence[-1] if rows else None,
                contiguous=all(b == a + 1 for a, b in zip(sequence, sequence[1:])),
                names=dict(sorted(Counter(r['name'] for r in rows).items())))


def hud(tree):
    wanted = {'SciencePerTurn', 'CultureString', 'GoldPerTurn', 'HappinessString', 'CurrentDate',
              'CurrentTurn', 'FaithString', 'UnitSupplyString', 'CurrentTime'}
    result = {}

    def visit(node, active=False):
        active = active or node.get('instance') == 'InGame/TopPanel'
        if active and node.get('id') in wanted:
            result[node['id']] = dict(text=node.get('text'), visible=node.get('visible'))
        for child in node.get('children', []):
            visit(child, active)
    visit(tree)
    return dict(basis='actual original TopPanel control text; defaults are not measured HUD values', controls=result)


def client(name):
    directory = OUT / ('m2-' + name)
    output = ROOT / 'runs/core/runs' / name / 'client/out/run'
    run = read(directory / 'm3-ui-run.json')
    resume = read(directory / 'm3-resume.json')
    assert run['actions_completed'] == 0 and run['status'] == 'BLOCKED', 'this report is scoped to the measured blocked prefix'
    assert len(resume['commands']) == 1
    command = resume['commands'][0]
    reply = command['reply']
    assert reply['status'] == 'pending_decision' and reply['phase'] == 'diplomacy' and reply['turn'] == 128
    core = read(directory / 'm2-core.json')
    assert core['close_success']
    row = dict(name=name, status=run['status'], actions_completed=0, attempts=run['attempts'], reason=run['reason'],
               original_popup=run['original_popup'], R129='NOT RUN', H130='NOT RUN',
               loader_command=dict(request=command['request'], transport=command['transport'], outcome=command['outcome'],
                                   reply={k: reply[k] for k in ('status', 'turn', 'phase', 'decision_kind', 'blocking_type', 'id')},
                                   diplomacy=command['after_legal']['diplomacy'], provenance=reply.get('message_provenance')),
               raw_core=stream(resume['raw_core_events']), raw_ui=stream(resume['raw_ui_callbacks']),
               hud_before=hud(read(directory / 'm2-tree.json')), hud_after='NOT RUN: no R129 or H130 original HUD',
               native_L128_HUD_readback=core['state']['hud_values'],
               native_L128_basis='Independent pre-context native values, not original TopPanel text',
               frame=identity(directory / Path(run['frames']['L128']['path']).name),
               save=read(directory / 'save-identity.json'), core_closed=True,
               source_lifecycle='Aborted pending continuation: source hide/shutdown not called through idle-only guards; separate full M2 baseline retained',
               artifacts=[identity(directory / f) for f in ('m3-resume.json', 'm3-ui-run.json', 'm3-commands.json', 'm2-effects.json')])
    observation = observation_path(output, reply)
    assert read(observation) == reply['observation']
    assert [json.loads(line) for line in (output / 'commands.jsonl').read_text().splitlines()] == [
        dict(seq=1, turn=128, phase='human_active', player=0, unit=-1, type='end_turn', params={})]
    row['pending_observation'] = identity(observation)
    row['pending_snapshot'] = identity(output / reply['snapshot'])
    row['journal_identities'] = [optional_identity(output / n) for n in ('commands.jsonl', 'calls.jsonl', *JOURNALS)]
    return row, output, resume


def reference(name):
    directory = ROOT / 'standalone' / name
    run = read(directory / 'run.json')
    receipt = read(OUT / ('c5b-reference-' + name + '.json'))
    assert receipt['exit'] == 0 and receipt['protected_inputs_unchanged'] and run['status'] == run['m3'] == 'PASS'
    assert receipt['environment']['CIV5_R1_JOURNAL_SUMMARY'] == '2' and receipt['environment']['CIV5_R1_JOURNAL_PERSISTENT'] == '1'
    assert receipt['environment']['CIV5_R7_PERF'] == '0'
    admissions = [r['name'] for r in receipt['admissions']]
    assert admissions.count('civ5core_open') == admissions.count('civ5core_load_save') == 2
    assert admissions.count('standalone host load') == 1
    commands = run['core']['commands']
    assert commands[0]['reply']['turn'] == 129 and commands[-1]['reply']['turn'] == 130
    assert [c['kind'] for c in commands] == ['end_turn', 'notification_dismiss', 'notification_activate',
                                            'production_push', 'fortify', 'fortify', 'fortify', 'end_turn']
    assert [c['reply']['status'] for c in commands] == ['ok', 'rejected', 'ok', 'ok', 'ok', 'ok', 'ok', 'ok']
    assert commands[3]['request'].split()[5:] == ['1174', 'production_push', '1', '4', 'BUILDING_LIBRARY']
    assert [c['request'].split()[5:] for c in commands[4:7]] == [
        [str(unit), 'fortify', '-1', '-1', '-'] for unit in (1002, 1003, 1758)]
    expected = read(OUT / 'm2-profile.json')['sv_resume_choices']
    actual = run['core']['pending_dialogs']
    assert len(actual) == len(expected) == 2
    for pending, recorded in zip(actual, expected):
        dialog, bound = pending['legal']['diplomacy'], recorded['diplomacy']
        assert pending['reply']['turn'] == 128 and dialog['from'] == bound['from'] and dialog['state'] == bound['state']
        assert pending['descriptor']['native_message'] == bound['message'].split('\nOffered items:')[0]
        if '\nOffered items:' in bound['message']:
            # The old profile has an R11 explanatory footer; compare the actual offered item array separately.
            assert json.loads(dialog['message'].split('\nOffered items: ')[1].splitlines()[0]) == json.loads(
                bound['message'].split('\nOffered items: ')[1].splitlines()[0])
        wire = pending['request'].split(); choice = recorded['choice']
        assert wire[3:5] == ['diplomacy', '0'] and wire[5:] == [str(choice['unit']), choice['type'],
                                                              str(choice['x']), str(choice['y']), choice['symbol']]
    row = dict(name=name, report=identity(directory / 'run.json'), receipt=identity(OUT / ('c5b-reference-' + name + '.json')),
               status=run['status'], m3_wire_prefix=run['m3'], m4_turns=run['m4_turns'],
               qualification='Provided CL5 wire probe, includes a rejected notification dismissal; no original UI acceptance',
               admission_coverage='Caller checks C/D before published load/write ABI calls, native library load, standalone launch and large Python copies; commit checked before each library/open/save-load/host launch',
               admissions=receipt['admissions'],
               resume_binding='Both recorded T128 dialogs/answers matched speaker, state, original native speech, offered items and tuple; historical R11 explanatory footer excluded explicitly',
               commands=[dict(request=c['request'], reply={k: c['reply'].get(k) for k in ('status', 'turn', 'phase', 'error')}) for c in commands],
               pending_dialogs=[dict(request=p['request'], answer=p['answer'], descriptor=p['descriptor']) for p in run['core']['pending_dialogs']],
               core_vs_standalone=dict(status=run['host']['status'], observations=run['host']['comparisons'],
                                       ui_states=run['host']['ui_state_comparisons'], journals=run['host']['journals']),
               reload=run['reload'], checkpoints={})
    for label, command in (('R129', commands[0]), ('H130', commands[-1])):
        observation = observation_path(directory / 'core', command['reply'])
        observed = read(observation)
        row['checkpoints'][label] = dict(observation=identity(observation), turn=observed['turn'],
            economy={k: v for k, v in observed['own']['details']['economy'].items() if isinstance(v, (int, float, str, bool))},
            original_TopPanel='NOT RUN: standalone has no original UI')
    return row, directory / 'core'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clients', nargs=2, required=True)
    parser.add_argument('--references', nargs=2, required=True)
    args = parser.parse_args()
    clients = [client(name) for name in args.clients]
    references = [reference(name) for name in args.references]
    a, b = clients[0][1], clients[1][1]
    repeated = dict(pending_observation=equal(a / 'obs_step_1_p0.json', b / 'obs_step_1_p0.json'),
                    pending_snapshot=equal(a / 'snap_step_1.json', b / 'snap_step_1.json'),
                    journals={n: optional_equal(a / n, b / n) for n in ('commands.jsonl', 'calls.jsonl', *JOURNALS)},
                    raw_core_equal=clients[0][2]['raw_core_events'] == clients[1][2]['raw_core_events'],
                    raw_ui_equal=clients[0][2]['raw_ui_callbacks'] == clients[1][2]['raw_ui_callbacks'])
    reference_core = references[0][1]
    pending = dict(observation=equal(a / 'obs_step_1_p0.json', reference_core / 'obs_step_1_p0.json'),
                   snapshot=equal(a / 'snap_step_1.json', reference_core / 'snap_step_1.json'),
                   snapshot_differences= differences(read(a / 'snap_step_1.json'), read(reference_core / 'snap_step_1.json')),
                   command_prefix_equal=(reference_core / 'commands.jsonl').read_bytes().startswith((a / 'commands.jsonl').read_bytes()),
                   journal_prefix={n: (dict(bytes=(a / n).stat().st_size,
                                          equal=(reference_core / n).read_bytes().startswith((a / n).read_bytes()))
                                       if (a / n).exists() and (reference_core / n).exists() else
                                       dict(equal=None, status='NOT RUN: pending prefix did not produce this journal')) for n in JOURNALS})
    ref_repeat = {}
    for label in ('R129', 'H130'):
        ref_repeat[label] = equal(Path(references[0][0]['checkpoints'][label]['observation']['path']),
                                  Path(references[1][0]['checkpoints'][label]['observation']['path']))
    ref_repeat['journals'] = {n: equal(references[0][1] / n, references[1][1] / n) for n in JOURNALS}
    report = dict(status='BLOCKED', execution='FAIL: zero of five human actions; original-UI resume not complete',
                  full_turn_repeatability='NOT RUN', full_turn_client_vs_standalone='NOT RUN',
                  original_game_reference='NOT RUN: elevated Steam and original launch prohibited',
                  clients=[r[0] for r in clients], references=[r[0] for r in references],
                  blocked_prefix_repeat=repeated, client_vs_reference_pending_prefix=pending, standalone_repeat=ref_repeat)
    target = REPO / 'stand/evidence/c5b-m3.json'
    evidence = read(target); evidence['status'] = 'BLOCKED'; evidence['comparison'] = report
    text = json.dumps(evidence, ensure_ascii=False, indent=2) + '\n'
    assert len(text.encode('utf-8')) <= 1 << 20
    target.write_text(text, encoding='utf-8')
    print('Retained BLOCKED M3, two UI prefixes, two CL5 canonical references:', target)


if __name__ == '__main__':
    assert differences({'x': 1}, {'x': 2}) == [dict(path='$.x', left='1', right='2')]
    assert differences({}, {'x': None}) == [dict(path='$.x', left='<missing>', right='None')]
    assert stream([dict(seq=3, name='A'), dict(seq=4, name='A')])['contiguous']
    assert not stream([dict(seq=3, name='A'), dict(seq=5, name='A')])['contiguous']
    main()
