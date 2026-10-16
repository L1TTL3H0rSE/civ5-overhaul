"""Apply-check the V3 baseline, unchanged R10 order, and R11 on private copies."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
STATE = ['vp_plot_init.patch', 'vp_state_init.patch', 'vp_team_flags.patch', 'vp_trait_yield_flags.patch']
X64 = ['vp_x64.patch', 'vp_x64_save_counts.patch', 'vp_x64_localization.patch', 'vp_trace.patch']
NAME = ['vp_unit_name_lifetime.patch']
R10 = ['vp_espionage_reader.patch', 'vp_trait_combat_improvement_init.patch', 'vp_team_counter_init.patch', 'vp_city_unhappiness_getters.patch']
R10_X64 = ['vp_x64_game_name_hashes.patch', 'vp_runtime_save_v2.patch']
R11 = ['vp_great_diplomat_notification.patch', 'vp_world_estimate_restore.patch']
R12 = ['vp_peace_notification.patch']
R12_X64 = ['vp_player_path_preview.patch', 'vp_player_path_zoc.patch']
CL9_X64 = ['vp_cl9_choice_read_cache.patch']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT/'host/work/v3')
    parser.add_argument('--r12', action='store_true', help='append R12 after the unchanged 11/17-patch baseline')
    parser.add_argument('--cl9', action='store_true', help='append the x64 CL9 read-cache patch after R12')
    args = parser.parse_args()
    if args.cl9: args.r12 = True
    work = args.out
    reference = ROOT.with_name('civ5')/'vp-src'
    files = set()
    for name in X64+STATE+NAME+R10+R10_X64+R11+(R12+R12_X64 if args.r12 else [])+(CL9_X64 if args.cl9 else []):
        files.update(re.findall(r'^(?:--- a|\+\+\+ b)/(.+)$', (ROOT/'host'/name).read_text(), re.M))
    report = {}
    for arch, patches in [('x86', STATE+NAME+R10+R11), ('x64', X64+STATE+NAME+R10+R10_X64+R11)]:
        if args.r12:
            patches += R12 + (R12_X64 if arch == 'x64' else [])
        if args.cl9 and arch == 'x64': patches += CL9_X64
        directory = work/('apply-'+arch)
        directory.mkdir(parents=True, exist_ok=False)
        for name in files:
            source = reference/name
            if source.is_file():
                target = directory/name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
        subprocess.run(['git', 'init', '-q', str(directory)], check=True)
        rows = []
        report[arch] = dict(status='RUNNING', checks=rows)
        for name in patches:
            patch = ROOT/'host'/name
            command = ['git', '-C', str(directory), 'apply', '--check', str(patch)]
            child = subprocess.run(command, capture_output=True, text=True)
            rows.append(dict(patch=name, sha256=hashlib.sha256(patch.read_bytes()).hexdigest(),
                command=command, exit_code=child.returncode, stderr=child.stderr))
            report[arch]['status'] = 'PASS' if all(r['exit_code']==0 for r in rows) else 'FAIL'
            (work/'apply-check.json').write_text(json.dumps(report, indent=2)+'\n')
            child.check_returncode()
            subprocess.run(['git', '-C', str(directory), 'apply', str(patch)], check=True)
            if arch == 'x86' and name == NAME[-1]:
                actual = ROOT.with_name('civ5-vp-v1')
                for filename in files:
                    candidate = directory/filename
                    if candidate.is_file():
                        assert candidate.read_text() == (actual/filename).read_text(), filename
        print(arch, 'PASS', len(patches), 'patches')


if __name__ == '__main__':
    main()
