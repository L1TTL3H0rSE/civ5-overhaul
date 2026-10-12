"""Append one measured C4i checkpoint to the bounded evidence; keep raw ledgers on D:."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json

from c4b_profile import OUT, REPO, identity
from c4h_observe import summarize
from c3g_check import BASELINE
from sv_storage import write

ROLE = ('14a COMPLIED: did not read host/work/analysis anywhere or .env, and did not open, disassemble or inspect Firaxis DLL/EXE. '
        'No original game, x86 engine or Computer Use run; no downloads. '
        'Installed game/mods/saves, fixtures, pins, reference bundle and vp-src unchanged. '
        'No host implementation, client-bevy or existing client/spec edits; only the explicitly requested report/document exceptions. '
        'Game DATA used through own loaders; one exact CL6 r1_lua.dll per process. '
        'Local codex/C4i commits only, no push/merge; requested main-worktree C4i/impl-status.md is the sole external write.')


def counts(value):
    return {k: value[k] for k in ('PASS', 'FAIL', 'NOT RUN') if k in value}


def compact(run):
    result = {k: run[k] for k in ('core', 'frames', 'frame_stability', 'frame_intervals',
        'visible_hud_controls', 'draw_statuses', 'callback_counts', 'native_callback_names')}
    result['contexts'] = {k: v for k, v in run['contexts'].items() if k != 'ledger'}
    result['contexts']['ledger'] = [dict(
        id=r['manifest_id'], instance=r['instance'], complete=r['complete'],
        source_status=r['source_status'], chunk_completed=r.get('chunk_completed'),
        capture_complete=r.get('capture_complete'),
        source_error=r.get('source_error'), deferred_reason=r.get('deferred_reason'),
        first_failure=next((dict(api=f.get('api'), source=f.get('source'), line=f.get('line'),
                                diagnostic=f.get('diagnostic', '')[:300]) for f in r.get('failures', [])), None),
        diagnostics=list(dict.fromkeys(d.get('reason', '')[:200] for d in r.get('diagnostic_details', []))),
        phases={name: dict(executed=len(rows), completed=sum(bool(v.get('completed')) for v in rows)
            if any('completed' in v for v in rows) else None) for name, rows in r['phases'].items()})
        for r in run['contexts']['ledger']]
    result['addins'] = {k: v for k, v in run['addins'].items() if k != 'ledger'}
    result['addins']['ledger'] = [{k: r[k] for k in ('id', 'request', 'executed', 'completed', 'records')}
                                  for r in run['addins']['ledger']]
    result['addins']['completion_basis'] = 'Unchanged C4h count: completed root chunks; full callback/teardown phases retained in raw c4h-observed.json'
    for raw_addin, addin in zip(run['addins']['ledger'], result['addins']['ledger']):
        roots = [row['context'] for row in raw_addin['records']]
        failures = [row for row in run['failures'] if any(row.get('context', '') == root or
                    row.get('context', '').startswith(root + '/') for root in roots)]
        addin['root_or_descendant_failures'] = list(dict.fromkeys(row['diagnostic'] for row in failures))
        addin['observed_failure_count'] = len(failures)
    result['addins']['completed_roots_without_observed_descendant_failures'] = sum(
        bool(row['completed']) and not row['observed_failure_count'] for row in result['addins']['ledger'])
    result['addins']['full_lifecycle_acceptance'] = 'NOT VERIFIED: root/descendant observations do not exercise every possible callback'
    failures = Counter((r.get('api'), r.get('source'), r.get('line'), r.get('diagnostic')) for r in run['failures'])
    result['failures'] = [dict(api=k[0], source=k[1], line=k[2], diagnostic=k[3], occurrences=v)
                          for k, v in failures.items()]
    result['phases_meaning'] = run['phases_meaning']
    assert len(result['contexts']['ledger']) == 125 and len(result['addins']['ledger']) == 22
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('baseline', 'bound', 'final', 'repeat', 't129'))
    parser.add_argument('--checkpoint', help='retain a later, uniquely named run under the requested comparison stage')
    args = parser.parse_args()
    checkpoint = args.checkpoint or 'c4i-' + args.stage
    assert checkpoint.replace('-', '').isalnum()
    directory = OUT / ('m2-' + checkpoint)
    raw = directory / 'c4h-observed.json'
    run = json.loads(raw.read_text(encoding='utf-8')) if raw.exists() else summarize(directory)
    if not raw.exists():
        write(raw, run)
    section = compact(run)
    section['checkpoint'] = checkpoint
    section['m1'] = json.loads((directory / 'm1.json').read_text(encoding='utf-8'))
    assert section['m1']['vectors']['PASS'] == 707 and section['m1']['vectors']['FAIL'] == 0
    assert section['m1']['self_test_exit'] == 0 and all(r['sha256'] == BASELINE for r in section['m1']['frames'])
    for name, total in (('c4-vectors', 1765), ('sv-vectors', 1068)):
        path = directory / (name + '.json')
        if not path.exists():
            continue
        vectors = json.loads(path.read_text(encoding='utf-8'))
        if name == 'c4-vectors' and vectors.get('c4j_contract_revision'):
            total += 75
        section[name] = dict(counts(vectors), total=len(vectors['vectors']), artifact=identity(path),
            failures=[dict(id=r['id'], errors=r['errors']) for r in vectors['vectors'] if r['status'] == 'FAIL'])
        assert sum(counts(vectors).values()) == len(vectors['vectors']) == total
        if name == 'c4-vectors' and total == 1840:
            section[name]['launch_families'] = dict(Counter(r['status'] for r in vectors['vectors']
                if not r['id'].startswith(('C4-ARTREG.', 'C4-VFS.'))))
            section[name]['c4j_families'] = dict(Counter(r['status'] for r in vectors['vectors']
                if r['id'].startswith(('C4-ARTREG.', 'C4-VFS.'))))
    section['artifacts'] = [identity(p) for p in directory.iterdir() if p.is_file()]
    target = REPO / 'stand/evidence/c4i-m2.json'
    evidence = json.loads(target.read_text(encoding='utf-8')) if target.exists() else dict(
        schema='C4i-M2-CL6-integration', status='PARTIAL', branch='codex/C4i',
        launch_head='7d4b6024d1c63313ce9e15b36fb12b45d5e69cea',
        started_utc='2026-10-12T00:39:36+00:00', deadline_utc='2026-10-12T06:39:36+00:00',
        role_boundary=ROLE, stages={}, owner_pixels='NOT VERIFIED until the Astra M2 reference')
    evidence['recorded_utc'] = datetime.now(timezone.utc).isoformat()
    evidence['stages'][args.stage] = section
    data = json.dumps(evidence, ensure_ascii=False, separators=(',', ':')) + '\n'
    assert len(data.encode('utf-8')) <= 1 << 20, 'C4i evidence exceeds 1 MiB'
    target.write_text(data, encoding='utf-8')
    print(args.stage, section['contexts']['complete'], '/ 125;', section['addins']['executed'],
          '/ 22 executed;', section['addins']['completed'], 'completed; evidence bytes', len(data.encode('utf-8')))


if __name__ == '__main__':
    assert counts({'PASS': 2, 'FAIL': 1, 'NOT RUN': 3, 'total': 6}) == {'PASS': 2, 'FAIL': 1, 'NOT RUN': 3}
    main()
