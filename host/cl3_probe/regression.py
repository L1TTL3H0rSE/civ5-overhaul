"""Run the unchanged CL2 caller against current DLLs and compare both host load cases."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'stand')]
from host import memory_gate
from host.cl2_probe.run import SAVES
from host.cl2_probe.run_host import info
from stand import run as stand
from stand.bench.run_episode import is_x64
from stand.cl2_compare import FIELDS, cell, host_values
from stand.save_registry import registry

WORK = (ROOT / 'host/work/cl3').resolve()
ENVIRONMENT = dict(CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compare_files(left, right):
    rows = []
    for boundary in ('initial', 'final'):
        for name in (f'snap_{boundary}.json', f'obs_{boundary}_p0.json'):
            a, b = left / name, right / name
            rows.append(dict(name=name, left=info(a), right=info(b), bytes_equal=a.read_bytes() == b.read_bytes()))
    return dict(status='PASS' if all(row['bytes_equal'] for row in rows) else 'FAIL', tolerance=0, files=rows)


def compare_hud(probe, reference):
    require(probe.get('status') == reference.get('status') == 'PASS', 'both CL2 probes must pass')
    actual, expected = probe['cycles'], reference['cycles']
    require([row['turn'] for row in actual] == [128, 139] == [row['turn'] for row in expected],
            'exact T128 then T139 cycles required')
    rows = []
    for left, right in zip(actual, expected):
        fields = {name: dict(actual=left['values'].get(name), **cell(left['values'], right['values'], name)) for name in FIELDS}
        rows.append(dict(turn=left['turn'], fields=fields))
    return dict(status='PASS' if all(value['status'] == 'PASS' for row in rows for value in row['fields'].values()) else 'FAIL',
                tolerance=0, compared=len(FIELDS) * len(rows), cycles=rows)


def launch(command, directory, gate_log):
    record = dict(command=list(map(str, command)), status='RUNNING')
    memory_gate.disk_wait('cl3-regression-' + directory.name, directory / 'disk-gates.jsonl')
    memory_gate.wait('cl3-regression-' + directory.name, gate_log)
    started = time.perf_counter()
    with (directory / 'process.log').open('wb') as log:
        child = subprocess.Popen(record['command'], cwd=directory, env=dict(os.environ, **ENVIRONMENT),
                                 stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        record['pid'] = child.pid
        record['exit'] = child.wait()  # No timeout termination; only owned processes are awaited.
    record['seconds'] = time.perf_counter() - started
    record['unsupported'] = []
    for path in directory.rglob('calls.jsonl'):
        with path.open(encoding='utf-8') as source:
            record['unsupported'] += [dict(path=str(path), event=json.loads(line)) for line in source
                                      if '"event":"unsupported"' in line]
    record['status'] = 'PASS' if record['exit'] == 0 and not record['unsupported'] else 'FAIL'
    return record


def host_load(host, save, directory, mods, gate_log):
    directory.mkdir()
    for name in ('modded.db', 'localization.db'):
        shutil.copy2(WORK / name, directory / name)
    command = [host, '--mode', 'load', '--out', directory, '--game', host.parent,
        '--dll', host.parent / 'CvGameCore_Expansion2.dll', '--db', directory / 'modded.db',
        '--text', directory / 'localization.db', '--save', save, '--turns', '0', '--command', 'none',
        '--diagnostics', 'full', '--observe-players', '0', '--observation-version', '2', '--mods', mods]
    record = launch(command, directory, gate_log)
    result = json.loads((directory / 'result.json').read_text(encoding='utf-8'))
    verdict, reasons = stand.judge(result, record['exit'], False, 'load', 0, 'none', run_dir=str(directory))
    record.update(result=result, judge=verdict, reasons=reasons)
    if verdict != 'PASS':
        record['status'] = 'FAIL'
    write(directory / 'regression-run.json', record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=ROOT / 'host/out/x64-43')
    parser.add_argument('--baseline', type=Path, default=WORK / 'cl2-baseline')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    bundle, baseline, out = args.bundle.resolve(), args.baseline.resolve(), args.out.resolve()
    require(os.name == 'nt', 'Windows native regression required')
    require((ROOT/'host/out').resolve() in bundle.parents and WORK in baseline.parents, 'bundles must be private to this worktree')
    require(WORK in out.parents and not out.exists(), 'output must be new under host/work/cl3')
    evidence_path = ROOT / 'stand/evidence/cl2-core-in-process.json'
    evidence = json.loads(evidence_path.read_text(encoding='utf-8'))
    expected = {Path(row['path']).name: row for row in evidence['binaries']}
    before = [info(WORK / name) for name, _ in SAVES] + [info(WORK / name) for name in ('modded.db', 'localization.db')]
    require([row['sha256'] for row in before[:2]] == [sha for _, sha in SAVES], 'owner save hashes differ')
    sources = [baseline / name for name in ('cl2_probe.exe', 'civ5host64.exe', *sorted(p.name for p in baseline.glob('*.dll')))]
    baseline_info = [info(path) for path in sources]
    for row in baseline_info:
        name = Path(row['path']).name
        require(name in expected and row['sha256'] == expected[name]['sha256'], 'CL2 baseline binary changed: ' + name)
    current_info = [info(bundle / 'civ5host64.exe'), *[info(p) for p in sorted(bundle.glob('*.dll'))]]
    for path in (baseline / 'cl2_probe.exe', baseline / 'civ5host64.exe', bundle / 'civ5host64.exe',
                 baseline / 'CvGameCore_Expansion2.dll', bundle / 'CvGameCore_Expansion2.dll', bundle / 'civ5core64.dll'):
        require(is_x64(path), 'x64 binary required: ' + str(path))
    mods_data = registry(WORK / SAVES[0][0])
    require(mods_data == registry(WORK / SAVES[1][0]), 'owner saves have different mod registries')
    out.mkdir(parents=True)
    mods, gates = out / 'mods.json', out / 'memory-gates.jsonl'
    write(mods, mods_data)
    report = dict(status='RUNNING', evidence=info(evidence_path), environment=ENVIRONMENT, inputs_before=before,
                  binaries=dict(current=current_info, baseline=baseline_info), hosts={}, comparisons={})
    write(out / 'regression.json', report)
    started = time.perf_counter()
    try:
        deployment = out / 'current-cl2-caller'
        deployment.mkdir()
        # The loader searches beside the unchanged caller EXE before PATH.
        shutil.copy2(baseline / 'cl2_probe.exe', deployment / 'cl2_probe.exe')
        for path in bundle.glob('*.dll'):
            shutil.copy2(path, deployment / path.name)
        probe_out = out / 'cl2-cycles'
        command = [deployment / 'cl2_probe.exe', deployment, WORK / 'modded.db', WORK / 'localization.db',
                   *[WORK / name for name, _ in SAVES], probe_out, ROOT / 'host/cl2_probe/hud.lua',
                   ROOT / 'host/memory_gate.py', mods]
        report['probe'] = launch(command, out, gates)
        probe = json.loads((probe_out / 'probe.json').read_text(encoding='utf-8'))
        report['probe']['measurement'] = probe
        report['probe']['deployed_binaries'] = [info(path) for path in sorted(deployment.glob('*.dll'))]
        report['hud_vs_cl2'] = compare_hud(probe, evidence['probe']['probe'])
        for turn, (name, _) in zip((128, 139), SAVES):
            for label, source in (('current', bundle), ('baseline', baseline)):
                key = f'{label}-t{turn}'
                report['hosts'][key] = host_load(source / 'civ5host64.exe', WORK / name, out / key, mods, gates)
                write(out / 'regression.json', report)
            report['comparisons'][str(turn)] = compare_files(out / f'current-t{turn}', out / f'baseline-t{turn}')
            artifacts = []
            values = host_values(out / f'current-t{turn}', artifacts, turn)
            caller = next(row['values'] for row in probe['cycles'] if row['turn'] == turn)
            report['comparisons'][str(turn)]['hud_vs_current_host'] = {
                name: dict(actual=caller.get(name), **cell(caller, values, name)) for name in values}
            require(values and all(row['status'] == 'PASS' for row in report['comparisons'][str(turn)]['hud_vs_current_host'].values()),
                    f'T{turn} caller HUD differs from current host')
        statuses = [report['probe']['status'], probe['status'], report['hud_vs_cl2']['status'],
                    *[row['status'] for row in report['hosts'].values()], *[row['status'] for row in report['comparisons'].values()]]
        require(all(status == 'PASS' for status in statuses), 'one or more regression gates failed')
        report['status'] = 'PASS'
    except Exception as error:
        report.update(status='FAIL', error=f'{type(error).__name__}: {error}')
    finally:
        report.update(seconds=time.perf_counter() - started, inputs_after=[info(row['path']) for row in before])
        report['binaries_after'] = {kind: [info(row['path']) for row in rows] for kind, rows in report['binaries'].items()}
        if before != report['inputs_after'] or report['binaries_after'] != report['binaries']:
            report.update(status='FAIL', preservation_error='input copies or source binaries changed')
        report['memory_gates'] = [dict(path=str(path), samples=[json.loads(line) for line in path.read_text().splitlines()])
                                  for path in out.rglob('memory-gates.jsonl')]
        write(out / 'regression.json', report)
    print(report['status'], round(report['seconds'], 3), report.get('error', ''), flush=True)
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
