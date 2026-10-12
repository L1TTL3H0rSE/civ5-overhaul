"""Retain a C4m build's M1/M2/SV regressions and unchanged C5b pending boundary."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess
import sys
import time

from c4b_profile import OUT, REPO, identity
from c4h_observe import summarize
from sv_gate import disk_gate
from sv_storage import STORAGE, copy_file, write


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def storage_usage():
    allocated_size = ctypes.WinDLL('kernel32', use_last_error=True).GetCompressedFileSizeW
    allocated_size.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)]
    allocated_size.restype = ctypes.c_uint32
    files = {}
    for path in STORAGE.parent.rglob('*'):
        if not path.is_file():
            continue
        stat = path.stat()
        key = (stat.st_dev, stat.st_ino)
        if key in files:
            continue
        high = ctypes.c_uint32()
        ctypes.set_last_error(0)
        low = allocated_size(str(path), ctypes.byref(high))
        if low == 0xffffffff and ctypes.get_last_error():
            raise ctypes.WinError(ctypes.get_last_error())
        size = (high.value << 32) | low
        assert stat.st_size == size or stat.st_file_attributes & (0x800 | 0x200), 'uncompressed file allocation mismatch'
        files[key] = (stat.st_size, size)
    return dict(unique_logical_bytes=sum(v[0] for v in files.values()),
                allocated_bytes=sum(v[1] for v in files.values()), unique_files=len(files))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--no-build', action='store_true')
    parser.add_argument('--existing', action='store_true', help='retain an already finished same-build M2 checkpoint')
    args = parser.parse_args()
    assert args.step.replace('-', '').isalnum()
    assert REPO.name == 'civ5-c4m'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C4m'
    storage = storage_usage()
    usage = storage['allocated_bytes']
    assert usage < 40 * 1024**3, 'C4m D: storage budget exceeded; preserve and stop'
    commands = []

    def run(name, argv, allowed=(0,)):
        disk_gate(name)
        start = time.time()
        log = OUT / ('c4m-' + args.step + '-' + name + '.log')
        with log.open('w', encoding='utf-8') as stream:
            result = subprocess.run(list(map(str, argv)), cwd=REPO, stdout=stream, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, argv=list(map(str, argv)), exit=result.returncode,
                             seconds=time.time()-start, log=identity(log)))
        print(name, result.returncode, flush=True)
        assert result.returncode in allowed, str(log)

    if not args.no_build:
        assert not args.existing
        run('build', [sys.executable, 'client/build.py', '--lua-dir', OUT / 'core', '--incremental'])
    if not args.existing:
        run('m2', [sys.executable, 'client/tools/c4b_check.py', args.step, '--no-build'])
    directory = OUT / ('m2-' + args.step)
    m1 = read(directory / 'm1.json')
    executable = identity(OUT / 'client.exe')
    assert m1['executable']['sha256'] == executable['sha256']
    run('sv', [sys.executable, 'client/tools/run_sv_vectors.py'], (0, 1))
    sv = read(OUT / 'sv-vectors.json')
    assert len(sv['vectors']) == 1068 and sv['executable']['sha256'] == executable['sha256']
    assert (sv['PASS'], sv['FAIL'], sv['NOT RUN']) == (915, 22, 131), 'inherited SV outcome changed'
    copy_file(OUT / 'sv-vectors.json', directory / 'sv-vectors.json')
    observed = summarize(directory)
    write(directory / 'c4m-observed.json', observed)
    complete = sorted(r['manifest_id'] for r in observed['contexts']['ledger'] if r['complete'])
    inherited = read(REPO / 'stand/evidence/c4i-m2.json')['stages']['final']['contexts']['ledger']
    old = {r['id'] for r in inherited if r['complete']} | {0, 15}
    assert old <= set(complete) and len(complete) >= 95 and observed['addins']['executed'] == 22
    m3name = args.step + '-m3'
    run('m3', [sys.executable, 'client/tools/c4b_check.py', m3name, '--no-build',
               '--reuse-m1', args.step, '--resume', '--m3'])
    m3dir = OUT / ('m2-' + m3name)
    m3 = read(m3dir / 'm3-ui-run.json')
    assert m3['status'] == 'BLOCKED' and m3['actions_completed'] == 0
    assert len(m3['commands']) == 1
    command = m3['commands'][0]
    original = read(REPO / 'stand/evidence/c5b-m3.json')['comparison']['clients'][0]
    assert {k: command['reply'][k] for k in original['loader_command']['reply']} == original['loader_command']['reply']
    assert command['after_legal']['diplomacy'] == original['loader_command']['diplomacy']
    runtime = STORAGE / 'core/runs' / m3name / 'client/out/run'
    observation = identity(runtime / 'obs_step_1_p0.json')
    assert observation['sha256'] == original['pending_observation']['sha256'], 'C5b pending observation changed'
    assert read(m3dir / 'm2-core.json')['close_success']
    record = dict(step=args.step, executable=executable, build=identity(OUT / 'build.json'),
        m1=dict(vectors=m1['vectors'], self_test_exit=m1['self_test_exit'], frames=m1['frames']),
        m2=dict(complete=complete, count=len(complete), target=125, addins_executed=observed['addins']['executed'],
                addins_completed=observed['addins']['completed'], ledger=identity(directory / 'c4m-observed.json')),
        sv={k: sv[k] for k in ('PASS', 'FAIL', 'NOT RUN')},
        m3=dict(boundary='kept', observation=observation, original=original['pending_observation'],
                reply=original['loader_command']['reply'], evidence=identity(m3dir / 'm3-ui-run.json')),
        frames=observed['frames'], commands=commands, storage_bytes_before=usage, storage_before=storage)
    copy_file(OUT / 'build.json', directory / 'build.json')
    write(directory / 'c4m-checkpoint.json', record)
    evidence_path = REPO / 'stand/evidence/c4m-m2.json'
    evidence = read(evidence_path) if evidence_path.exists() else dict(schema='C4m-M2-1', status='PARTIAL',
        branch='codex/C4m', launch_head='a80f77aa2a1ef01960312851316a7ae533d9087f',
        started_utc='2026-10-12T07:00:49Z', deadline_utc='2026-10-12T13:00:49Z', checkpoints=[])
    assert not any(c['step'] == args.step for c in evidence['checkpoints'])
    evidence['checkpoints'].append(record)
    data = json.dumps(evidence, ensure_ascii=False, indent=2) + '\n'
    assert len(data.encode('utf-8')) <= 1 << 20
    evidence_path.write_text(data, encoding='utf-8')
    print('PASS', args.step, 'M1 707/707 + P2; M2', len(complete), '/125; SV 1068 kept; M3 boundary kept')


if __name__ == '__main__':
    main()
