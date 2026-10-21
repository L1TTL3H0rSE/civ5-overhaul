"""CL31 item 4 (row 77): standalone replay of the CityView commands. The standalone host (civ5host64.exe, --session stdio)
loads the long game's input save and receives the core's requests in sequence order (core_requests.jsonl of a state20 run)
up to the last CityView command; every reply status must equal the core's, and the host's per-step state dump must be
byte-equal to the core's for every CityView command step (state_step_<sequence>.bin)."""
import argparse
import json
import subprocess
import time
from pathlib import Path
from common import BUNDLE, WORK, cl3, configure, disk_wait, gate

CITYVIEW = ('city_focus', 'city_avoid_growth', 'city_purchase', 'city_buy_plot', 'city_sell_building')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, help='state20 run directory name under the work directory')
    parser.add_argument('--name', required=True)
    args = parser.parse_args(); configure()
    run = (WORK / args.run).resolve(); out = (WORK / args.name).resolve(); out.mkdir()
    rows = [json.loads(l) for l in (run / 'core/core_requests.jsonl').read_text().splitlines()]
    rows.sort(key=lambda r: int(r['request'].split()[1]))
    steps = [int(r['request'].split()[1]) for r in rows if r['request'].split()[6] in CITYVIEW and r['reply']['status'] == 'ok']
    assert steps, 'no CityView command in the run'
    last = max(steps); rows = [r for r in rows if int(r['request'].split()[1]) <= last]
    save = (WORK / 'inputs' / cl3.SAVE).resolve(); mods = run / 'mods.json'
    report = dict(status='RUNNING', run=str(run), input=cl3.info(save), cityview_steps=steps, requests=len(rows), replies=[], compared=[],
                  binaries=[cl3.info(BUNDLE / n) for n in ('civ5host64.exe', 'CvGameCore_Expansion2.dll')], started=time.time())
    directory = out / 'host'; disk_wait('CL31 standalone inputs', out / 'disk-gates.jsonl'); cl3.copy_databases(directory)
    command = [str(BUNDLE.resolve() / 'civ5host64.exe'), '--mode', 'load', '--out', str(directory), '--game', str(BUNDLE.resolve()),
               '--dll', str(BUNDLE.resolve() / 'CvGameCore_Expansion2.dll'), '--db', str(directory / 'gameplay.db'),
               '--text', str(directory / 'localization.db'), '--save', str(save), '--turns', '0', '--command', 'none',
               '--diagnostics', 'full', '--observe-players', '0', '--observation-version', '2', '--mods', str(mods),
               '--session', 'stdio', '--profile', 'owner-game', '--tutorial-settings-copy', str(run / 'UserSettings.ini')]
    gate('CL31 standalone load'); closed = False; sequence = 0
    with (directory / 'host.log').open('wb') as log:
        child = subprocess.Popen(command, cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
        def receive():
            data = child.stdout.readline(32 * 1024 * 1024); assert data.endswith(b'\n'), data[-1000:]
            return json.loads(data)
        def send(line):
            disk_wait('CL31 standalone command', out / 'disk-gates.jsonl')
            child.stdin.write((line + '\n').encode()); child.stdin.flush(); return receive()
        try:
            assert receive()['status'] == 'ready'
            for row in rows:
                request = row['request']; sequence = int(request.split()[1]); began = time.perf_counter()
                reply = send(request)
                # end_turn returns pending while its returned decisions are answered by the next requests (core's final reply is ok).
                expected = row['reply']['status']
                # An end turn or an answer that leaves another returned decision replies pending in the host.
                same = reply.get('status') == expected or (expected == 'ok' and reply.get('status') == 'pending')
                report['replies'].append(dict(request=request, core=expected, host=reply.get('status'), turn=reply.get('turn'),
                                              equal=same, seconds=time.perf_counter() - began))
                assert same, (request, reply)
                if sequence in steps:
                    name = 'state_step_%d.bin' % sequence
                    a, b = run / 'core' / name, directory / name
                    equal = a.is_file() and b.is_file() and a.read_bytes() == b.read_bytes()
                    report['compared'].append(dict(step=sequence, request=request, core=cl3.info(a) if a.is_file() else None,
                                                   host=cl3.info(b) if b.is_file() else None, equal=equal))
                    print('CL31 replay77', request, 'state equal', equal, flush=True)
            reply = send('1 %d close' % (sequence + 1)); closed = True; assert reply['status'] == 'closed'
            report['status'] = 'PASS' if report['compared'] and all(c['equal'] for c in report['compared']) else 'FAIL'
        except Exception as error:
            report.update(status='FAIL', error=str(error)[:1500]); raise
        finally:
            if not closed and child.poll() is None:
                child.stdin.write(('1 %d close\n' % (sequence + 1)).encode()); child.stdin.flush()
            child.wait(600); report['exit'] = child.returncode; report['finished'] = time.time()
            report['input_unchanged'] = cl3.info(save) == report['input']
            cl3.write(out / 'run.json', report)
    print(report['status'], args.name)


if __name__ == '__main__': main()
