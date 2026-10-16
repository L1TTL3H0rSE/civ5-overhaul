"""Compact, hash-linked qualification; never promote an unfinished native receipt."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from common import ROOT, WORK, cl3
from choice_matrix import CASES

KINDS = {
    'research_choice': ('research', 'research_free', 'research_steal'),
    'policy': ('policy', 'tenet'), 'policy_branch': ('policy_branch',),
    'ideology_choice': ('ideology',), 'ideology_switch': ('ideology_switch',),
    'pantheon': ('pantheon',), 'religion_found': ('religion_found',),
    'religion_enhance': ('religion_enhance',), 'reformation': ('reformation',),
    'great_person_choice': ('great_person',), 'faith_great_person_choice': ('faith_great_person',),
    'production_push': ('production',), 'event_choice': ('event_choice',),
    'city_event_choice': ('city_event_choice',), 'league_enact': ('league_proposal',),
    'league_repeal': ('league_proposal_repeal',),
    'league_vote_enact': ('league_vote', 'league_sequence', 'league_sequence_refusal'),
    'league_vote_repeal': ('league_repeal',), 'league_vote_abstain': ('league_abstain',),
}
UNQUALIFIED = {
    'minor_quest_legacy': 'Declared blocker enum has no producer reference in the audited open CvNotifications/CvPlayer sources; no reachable owner occurrence.',
    'pending_deal_human_blocker': 'The notification blocker is distinct from a CL8 returned AI-diplomacy message; no original mandatory-choice deal-popup qualification.',
    'maya_long_count': 'Distinct ResponseMayaBonusChoice and Maya reward history; ordinary free-person choice is not parity.',
    'archaeology': 'No measured owner occurrence or original SendArchaeologyChoice bridge.',
    'legacy_diplo_vote': 'BNW Congress enact/repeal/abstain does not qualify the legacy vote popup.',
    'unit_promotion_popup': 'Existing player_v1 promotion is not an original pending-popup bridge qualification.',
    'city_tile_popup': 'Existing CL7 tile commands are not an original mandatory city-tile popup qualification.',
    'city_fate_popup': 'CL7 capture commands exist; OCC/legacy liberation and original pending capture popup remain CL10.',
}


def receipt(name):
    path = WORK/name/'run.json'
    if not path.is_file():
        return dict(status='NOT RUN', reason='Missing finalized receipt: '+str(path))
    result = cl3.read(path)
    status = result.get('status')
    if status not in ('PASS', 'FAIL', 'NOT RUN'):
        status = 'NOT RUN'
    row = dict(status=status, receipt=cl3.info(path), error=result.get('error'), reason=result.get('reason'),
               binaries=result.get('binaries'), input=result.get('input'), input_after=result.get('input_after'))
    if status == 'PASS':
        assert result.get('input') == result.get('input_after'), name+' input changed'
    host = result.get('host')
    if host:
        row['host'] = dict(status=host['status'], seconds=host['seconds'],
            comparisons=len(host['comparisons']),
            observation_bytes_equal=all(r.get('observation_bytes_equal', True) for r in host['comparisons']),
            gameplay_journals={k:v['bytes_equal'] for k,v in host['all_journal_identities'].items()
                              if k not in ('calls.jsonl', 'core_requests.jsonl')})
        if host.get('state13_ack_prompt_pairs'):
            row['host']['reply_cadence']=[dict(id=p['id'],from_state=p['from_state'],to_state=p['to_state'],
                standalone_status=p['host']['status'],attached_answer_status=p['attached_answer']['status'],
                attached_prompt_status=p['attached_prompt']['status'],pending_boundary=p['boundary'])
                for p in host['state13_ack_prompt_pairs']]
        if status == 'PASS':
            assert host['status'] == 'PASS' and row['host']['observation_bytes_equal']
            assert all(row['host']['gameplay_journals'].values())
    for key in ('marked', 'case', 'response', 'operations', 'idle_before', 'idle_after',
                'pending_before', 'pending_after', 'popup_lifecycle', 'existing_network_provider_guard', 'seconds',
                'retained_core', 'original_run_status', 'original_error', 'harness'):
        if key in result:
            row[key] = result[key]
    if 'idle_reads' in result:
        row['read_count'] = len(result['idle_reads'])
        row['refused_native_operations'] = result['refusals']['count']
        exercised={r['name'] for r in result['idle_reads']}
        row['readback_not_run']=[dict(name=name,status='NOT RUN',reason='No direct idle/pending value comparison in this readback receipt')
            for name in sorted(set(result['operations']['reads'])-exercised)]
        row['unregistered_allowlist_entries']=result['refusals']['unregistered_allowlist_entries']
        row['abi_refusal_count']=len(result.get('abi_refusals',[]))
        row['nested_response_refusal']=result.get('nested_response_refusal')
    if 'original_choices' in result.get('core', {}):
        row['organic_choices'] = [{k:r[k] for k in ('turn', 'blocking', 'action')}
                                  for r in result['core']['original_choices']]
        row['human_turns'] = result['core']['turns']
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--matrix', required=True)
    parser.add_argument('--case', action='append', default=[], help='CASE=finalized-run-name override; earlier attempt retained')
    parser.add_argument('--check', action='append', default=[])
    parser.add_argument('--organic')
    args = parser.parse_args()
    matrix_path = WORK/args.matrix/'run.json'
    matrix = cl3.read(matrix_path)
    assert matrix['status'] in ('PASS', 'PARTIAL'), 'Matrix has no final receipt'
    assert sorted(c for cases in KINDS.values() for c in cases)==sorted(CASES)
    variants = {case: dict(case=case, attempts=[receipt(args.matrix+'-'+case)]) for case in CASES}
    for override in args.case:
        case, name = override.split('=', 1)
        variants[case]['attempts'].append(receipt(name))
    for value in variants.values():
        value['status'] = value['attempts'][-1]['status']
    kinds = [dict(kind=kind, variants=list(cases),
                  status='PASS' if all(variants[c]['status']=='PASS' for c in cases) else
                         'FAIL' if any(variants[c]['status']=='FAIL' for c in cases) else 'NOT RUN')
             for kind, cases in KINDS.items()]
    kinds += [dict(kind=k, status='NOT RUN', reason=v) for k,v in UNQUALIFIED.items()]
    report = dict(task='CL9 mandatory choices', status='PARTIAL',
        scope='Original answer calls/bodies, explicit native reads and refusal guards in an attached client-role Lua root. Full popup population/rendering is not acceptance.',
        matrix=dict(receipt=cl3.info(matrix_path), recorded_status=matrix['status']),
        variant_counts=dict(Counter(v['status'] for v in variants.values())),
        kind_counts=dict(Counter(k['status'] for k in kinds)), kinds=kinds, variants=list(variants.values()),
        checks={name:receipt(name) for name in args.check},
        organic=receipt(args.organic) if args.organic else dict(status='NOT RUN',reason='No finalized organic continuation supplied'),
        registration=cl3.read(WORK/'choice-read-registration.json'),
        exclusions=cl3.read(WORK/'choice-read-exclusions.json'),
        sources=[cl3.info(ROOT/name) for name in ('host/core/lua_bridge_choices.cpp',
            'host/cl5_native.cpp','host/cl9_probe/lab.cpp','host/cl9_probe/choice_reads.lua',
            'host/cl9_probe/readbacks.py','host/cl9_probe/choices.py','host/cl9_probe/report_choices.py')],
        reconciliation=cl3.info(ROOT/'host/cl9_probe/reconciled-m4.md'))
    # Each receipt already hash-links the full result. Store identical operation
    # catalogs once so repeated qualification does not exceed the git file cap.
    catalogs = {}
    for row in [*(a for v in variants.values() for a in v['attempts']),
                *report['checks'].values(), report['organic']]:
        operations = row.pop('operations', None)
        if operations is not None:
            digest = hashlib.sha256(json.dumps(operations, sort_keys=True).encode()).hexdigest()
            catalogs.setdefault(digest, operations)
            row['operations_catalog_sha256'] = digest
    report['operation_catalogs'] = catalogs
    path=ROOT/'stand/evidence/cl9-mandatory-choices.json'
    data = (json.dumps(report, indent=2, ensure_ascii=False)+'\n').encode()
    assert len(data) <= 1024**2, 'Compact choice evidence exceeds git file cap'
    path.write_bytes(data)
    print(report['status'], report['kind_counts'], report['variant_counts'])


if __name__ == '__main__':
    main()
