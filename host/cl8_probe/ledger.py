"""Verify completed CL8 row receipts and combine sequential relaunch batches."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl3_probe import run as cl3
from host.cl7_probe.regressions import result


def verify_row(row, directory, verify_file):
    """A stopped parent may retain completed children, never its in-flight row."""
    if row['status'] == 'RUNNING':
        return dict(name=row['name'], status='NOT RUN',
                    reason='Interrupted before a final row receipt; native execution is unqualified',
                    target=row.get('target'), started_utc=row.get('started_utc'))
    if 'started_utc' not in row:
        if row.get('admission_expired'):
            verify_file(row['admission_expired'])
            return dict(name=row['name'], status='NOT RUN', reason=row['reason'],
                        admission_expired=row['admission_expired'])
        return None
    receipt = directory / (row['name'] + '-receipt.json')
    cl3.require(receipt.is_file(), 'Missing finalized row receipt: ' + str(receipt))
    cl3.require(cl3.read(receipt) == row, 'Parent and row receipt disagree: ' + row['name'])
    cl3.require(row['input_before'] == row['input_after'], 'Input changed: ' + row['name'])
    for artifact in row['input_after'] + row['reports']:
        verify_file(artifact)
    checked = result(row['name'], Path(row['target']), row['exit'])
    expected = row['status']
    if row.get('admission_expired'):
        verify_file(row['admission_expired'])
        cl3.require(row['status'] == 'NOT RUN' and checked['status'] != 'PASS', 'Expired row cannot pass')
        expected = row['incomplete_result']['status']
    cl3.require(checked['status'] == expected, 'Historical validator disagrees: ' + row['name'])
    return dict(name=row['name'], status=row['status'], reason=row.get('reason') or row.get('error'),
                seconds=row['seconds'], started_utc=row['started_utc'], exit=row['exit'],
                receipt=cl3.info(receipt), reports=row['reports'],
                admission_expired=row.get('admission_expired'),
                deadline_records=row.get('deadline_records', []))


def combine(paths, manifest_path):
    verified = {}

    def verify_file(artifact):
        path = artifact['path']
        if path not in verified:
            verified[path] = cl3.info(path)
        cl3.require(verified[path] == artifact, 'Artifact changed: ' + path)

    manifest = cl3.read(manifest_path)
    cl3.require(manifest['status'] == 'PASS', 'Unqualified final source manifest')
    for artifact in manifest['sources'] + manifest['binaries']:
        verify_file(artifact)
    expected = {Path(r['path']).name: r for r in manifest['binaries']}
    rows, batches = {}, []
    for path in paths:
        batch = cl3.read(path)
        cl3.require(batch['workers'] == 1, 'Batch did not use one native slot')
        cl3.require({Path(r['path']).name for r in batch['binaries']} ==
                    {'civ5core64.dll', 'civ5host64.exe', 'CvGameCore_Expansion2.dll', 'r1_lua.dll'},
                    'Batch lacks complete native binary identities')
        for binary in batch['binaries']:
            cl3.require(expected[Path(binary['path']).name] == binary, 'Batch binary differs')
        if batch.get('binaries_after'):
            cl3.require(batch['binaries_after'] == batch['binaries'], 'Batch changed its binaries')
        names = [r['name'] for r in batch['results']]
        cl3.require(len(names) == len(set(names)), 'Duplicate batch row')
        if rows:
            cl3.require(set(rows) == set(names), 'Relaunch matrix differs')
        for row in batch['results']:
            merged = rows.setdefault(row['name'], dict(name=row['name'], status='NOT RUN',
                reason='Not admitted within the launch budgets', attempts=[]))
            checked = verify_row(row, path.parent, verify_file)
            if checked is not None:
                merged['attempts'].append(checked)
                merged.update({k: v for k, v in checked.items() if k != 'name'})
            elif row.get('missing_inputs'):
                merged.update(status='NOT RUN', reason=row['reason'])
        batches.append(dict(receipt=cl3.info(path), recorded_status=batch['status']))
    counts = {s: sum(r['status'] == s for r in rows.values()) for s in ('PASS', 'FAIL', 'NOT RUN')}
    return dict(status='PASS' if counts['PASS'] == len(rows) else 'PARTIAL',
        assembled_utc=datetime.now(timezone.utc).isoformat(), workers=1, counts=counts,
        source_manifest=cl3.info(manifest_path), binaries=manifest['binaries'], batches=batches,
        verified_artifact_count=len(verified), results=list(rows.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batch', action='append', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    cl3.require((ROOT/'host/work/cl8').resolve() in out.parents and not out.exists(), 'Fresh CL8 output required')
    report = combine([p.resolve() for p in args.batch], ROOT/'host/work/cl8/final-source-manifest.json')
    cl3.write(out, report)
    print(report['status'], report['counts'], 'verified artifacts:', report['verified_artifact_count'])


if __name__ == '__main__':
    main()
