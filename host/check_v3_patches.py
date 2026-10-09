"""Apply-check V3's five x86/nine x64 patches on private copies of vp-src."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
STATE = ['vp_plot_init.patch', 'vp_state_init.patch', 'vp_team_flags.patch', 'vp_trait_yield_flags.patch']
X64 = ['vp_x64.patch', 'vp_x64_save_counts.patch', 'vp_x64_localization.patch', 'vp_trace.patch']
NAME = ['vp_unit_name_lifetime.patch']


def main():
    work = ROOT/'host/work/v3'
    reference = ROOT.with_name('civ5')/'vp-src'
    files = set()
    for name in X64+STATE+NAME:
        files.update(re.findall(r'^(?:--- a|\+\+\+ b)/(.+)$', (ROOT/'host'/name).read_text(), re.M))
    report = {}
    for arch, patches in [('x86', STATE+NAME), ('x64', X64+STATE+NAME)]:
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
        if arch == 'x86':
            actual = ROOT.with_name('civ5-vp-v1')
            for name in files:
                candidate = directory/name
                if candidate.is_file():
                    assert candidate.read_text() == (actual/name).read_text(), name
        print(arch, 'PASS', len(patches), 'patches')


if __name__ == '__main__':
    main()
