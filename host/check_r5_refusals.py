"""Exercise native structured refusals without a client filtering illegal choices first."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'stand'))
from stand import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    host, out = args.host.resolve(), args.out.resolve(); out.mkdir(parents=True)
    for source, name in [('modded.db', 'gameplay.db'), ('localization.db', 'localization.db')]:
        run.sqlite_copy(str(ROOT/'host/work'/source), str(out/name))
    shutil.copyfile(ROOT/'host/fixtures/tiny_map.lua', out/'map.lua')
    cmd = [str(host), '--dll', str(host.parent/'CvGameCore_Expansion2.dll'), '--out', str(out),
        '--db', str(out/'gameplay.db'), '--text', str(out/'localization.db'), '--mode', 'new', '--map', str(out/'map.lua'),
        '--command', 'none', '--session', 'stdio', '--intro-greeting', 'close', '--observe-players', '0,1',
        '--observation-version', '2', '--save-out', str(out/'checkpoint.c5rt')]
    requests = [
        ('1 1 0 human_active 0 1001 found -1 -1 -', 'ok'),
        ('1 2 0 human_active 0 -1 research -1 -1 TECH_POTTERY', 'ok'),
        ('1 3 0 human_active 0 1007 production 3 3 BUILDING_MONUMENT', 'ok'),
        ('1 4 0 human_active 0 -1 research -1 -1 TECH_ROBOTICS', 'rejected'),
        ('1 5 0 human_active 0 1007 project 3 3 PROJECT_APOLLO_PROGRAM', 'rejected'),
        ('1 6 0 human_active 0 1007 process 3 3 PROCESS_RESEARCH', 'rejected'),
        ('1 7 0 human_active 0 -1 policy -1 -1 POLICY_LEGALISM', 'rejected'),
        ('1 8 0 human_active 0 1002 promotion -1 -1 PROMOTION_SHOCK_2', 'rejected'),
        ('1 9 0 human_active 0 1002 ranged_attack 3 5 63:99999', 'rejected'),
        ('1 10 0 human_active 0 1002 skip -1 -1 -', 'ok'),
        ('1 11 close', 'closed')]
    with (out/'host.log').open('wb') as log:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
            env=dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='1'))
        ready = json.loads(proc.stdout.readline()); assert ready['status'] == 'ready', ready
        replies = [ready]
        for request, expected in requests:
            proc.stdin.write((request+'\n').encode()); proc.stdin.flush()
            reply = json.loads(proc.stdout.readline()); replies.append(reply)
            assert reply['status'] == expected, (request, reply)
            if expected == 'rejected':
                for player in (0,1):
                    def observation(r): return (out / ('obs_'+Path(r['snapshot']).stem.removeprefix('snap_')+f'_p{player}.json')).read_bytes()
                    assert observation(replies[-2]) == observation(reply)
        proc.stdin.close(); code = proc.wait(); assert code == 0, code
    assert not run.check_observation_run(str(out), [0,1])
    report = dict(status='PASS', command=cmd, requests=[r for r,_ in requests], replies=replies,
        audit='PASS', exit=code, save=run.file_info(out/'checkpoint.c5rt'))
    (out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
