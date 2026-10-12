"""Retain each C5b build's M1, fixed M2 lifecycle ledger and SV regression gate."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from c3g_check import BASELINE
from c4b_profile import OUT, REPO, identity
from c4h_observe import summarize
from sv_storage import write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint')
    args = parser.parse_args()
    assert args.checkpoint.replace('-', '').isalnum()
    directory = OUT / ('m2-' + args.checkpoint)
    m1 = json.loads((directory / 'm1.json').read_text())
    run = summarize(directory)
    write(directory / 'c4h-observed.json', run)
    sv = json.loads((OUT / 'sv-vectors.json').read_text())
    executable = m1['executable']
    assert sv['executable']['sha256'] == executable['sha256'], 'SV belongs to another build'
    write(directory / 'sv-vectors.json', sv)
    assert m1['vectors']['PASS'] == 707 and m1['vectors']['FAIL'] == 0 and m1['self_test_exit'] == 0
    assert len(m1['frames']) == 3 and all(f['sha256'] == BASELINE for f in m1['frames'])
    assert len(sv['vectors']) == 1068
    assert (sv['PASS'], sv['FAIL'], sv['NOT RUN']) == (915, 22, 131), 'SV regression differs from inherited C4i'
    inherited = json.loads((REPO / 'stand/evidence/c4i-m2.json').read_text())['stages']['final']
    old = {r['id'] for r in inherited['contexts']['ledger'] if r['complete']}
    actual = {r['manifest_id'] for r in run['contexts']['ledger'] if r['complete']}
    assert old <= actual, 'Inherited M2 context regression: ' + str(sorted(old - actual))
    assert len(old) == 93 and run['addins']['executed'] == 22
    record = dict(checkpoint=args.checkpoint, executable=executable, m1=m1,
        m2=dict(complete=len(actual), denominator=125, inherited_complete_preserved=sorted(old),
                addins_executed=run['addins']['executed'], addins_root_completed=run['addins']['completed']),
        sv={k: sv[k] for k in ('PASS', 'FAIL', 'NOT RUN')},
        ledger=identity(directory / 'c4h-observed.json'),
        frames=run['frames'], core=run['core'],
        m3_path=[dict(id=r['manifest_id'], context=r['instance'], complete=r['complete'],
                      failures=r.get('failures', []), diagnostics=r.get('diagnostic_details', []))
                 for r in run['contexts']['ledger']
                 if r['instance'].endswith(('/UnitPanel', '/ActionInfoPanel', '/NotificationPanel', '/ProductionPopup', '/CityView', '/TopPanel'))])
    target = REPO / 'stand/evidence/c5b-m3.json'
    evidence = json.loads(target.read_text()) if target.exists() else dict(
        schema='C5b-M3-UI-1', status='PARTIAL', branch='codex/C5b',
        launch_head='48ce06e329118a81682417c6c0c8a62407f0095b',
        started_utc='2026-10-12T03:57:18Z', deadline_utc='2026-10-12T10:57:18Z',
        checkpoints=[], real_game_reference='NOT RUN: elevated Steam; original game launch prohibited',
        role_boundary='IMPLEMENTER 14a: no host/work/analysis or Firaxis EXE/DLL inspection; no Computer Use, original game or x86 engine; game DATA only via own loaders.')
    assert not any(r['checkpoint'] == args.checkpoint for r in evidence['checkpoints']), 'checkpoint already retained'
    evidence['checkpoints'].append(record)
    evidence['recorded_utc'] = datetime.now(timezone.utc).isoformat()
    data = json.dumps(evidence, ensure_ascii=False, indent=2) + '\n'
    assert len(data.encode('utf-8')) <= 1 << 20
    target.write_text(data, encoding='utf-8')
    print('PASS', args.checkpoint, 'M1 707/707 + P2; M2', len(actual), '/125, 22 addins; SV 915/22/131 of 1068')


if __name__ == '__main__':
    main()
