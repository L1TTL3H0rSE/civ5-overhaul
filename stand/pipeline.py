"""Serial Codex pipeline: implement task -> independent Codex review -> ff-merge+push on PASS -> next.

    python stand/pipeline.py                # run the queue until a stop signal or the batch limit
    python stand/pipeline.py --dry-run      # print what would run

Queue and policy: stand/pipeline_queue.json (owner-approved task ids, in order). Per-task artifacts:
host/work/pipeline/<id>/ (impl.log, review.log, review.md, fix.log). State: host/work/pipeline/state.json.
The driver, not an agent, merges and pushes; Codex runs with the user's own ~/.codex/config.toml and never
with --dangerously-bypass-approvals-and-sandbox. Stop signals are checked by the driver deterministically.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'host' / 'work' / 'pipeline'
QUEUE = ROOT / 'stand' / 'pipeline_queue.json'
DOCS = Path(os.environ.get('USERPROFILE', '')) / 'Documents' / 'My Games' / "Sid Meier's Civilization 5"
# Owner decision (в), 2026-10-08: any change outside these prefixes stops the pipeline.
ALLOWED = ('host/', 'stand/', 'runtime/', 'HANDOFF.md', 'civ5-plan.md', '.gitignore', 'README.md')
FROZEN = ('host/fixtures/', 'stand/runs/p15-reference-bundle', 'runtime/tests/fake_host.py')
FROZEN_RE = re.compile(r'^stand/scenarios/.*\.pins\.json$|^host/engine_policy\.txt$')
MAX_NEW_FILE = 1 << 20
BATCH = 3                      # tasks merged between two Fable reviews (owner decision (б) delegated)
IMPL_TIMEOUT = 5 * 3600
REVIEW_TIMEOUT = 2 * 3600
PROTECTED = [DOCS / 'MODS' / '(1) Community Patch' / 'CvGameCore_Expansion2.dll', DOCS / 'config.ini',
             DOCS / 'ModdedSaves' / 'single']
ENGINE_PROCESSES = ('civ5host.exe', 'civ5-runtime.exe', 'CivilizationV.exe', 'CivilizationV_DX11.exe')

IMPL_PROMPT = """You are the lead implementer for task {id} of the Civ5 overhaul repository at {root}.
Read HANDOFF.md (rules and state) and the section "## Задача {id}" of civ5-plan.md: it is the full specification,
acceptance and boundaries. The owner has approved this task in advance (pipeline run); do not wait for confirmation.
Work on branch codex/{id} created from main (HEAD {head}); local commits only; never push, never merge, never
rewrite main. Never run the game yourself; real engine processes strictly one at a time. Do not touch the installed
game, user saves, host/fixtures, stand/scenarios/*.pins.json, the original-client reference or engine_policy.txt.
Run the acceptance that produces the evidence only from a clean committed checkout (commit all code first, `git status`
empty), so every recorded source hash equals the committed bytes; evidence made from edited working files is a FAIL.
Finish with: acceptance command PASS (or an honest BLOCKED with the exact symbol/behaviour), updated host/REPORT.md
(top), HANDOFF.md, host/CONTRACT.md where relevant, stand/evidence/<id>.json, and the regression required by the task.
Write the final one-paragraph status to {work}/impl-status.md (first line: STATUS: DONE or STATUS: BLOCKED)."""

REVIEW_PROMPT = """You are an independent adversarial reviewer. Repository worktree: {worktree} (branch codex/{id},
read it from here), main checkout for reference only: {root}. Review the branch against the section "## Задача {id}"
of civ5-plan.md and the rules in HANDOFF.md. You had no part in the implementation; assume nothing it claims.
Mandatory: (1) reproduce the task's acceptance command yourself into a fresh output directory under {worktree}/host/work/
and run the unit tests it names; (2) verify stand/evidence/<id>.json hashes against the local artifacts and the manifest
source hashes against the committed files; (3) add at least five probes OUTSIDE the task's fixed corpus (new inputs,
edge values, lifecycle orders, negative controls) and run them on both sides where a comparison exists; (4) check for
false success, lifecycle leaks, shared mutable inputs, unjustified stubs or success defaults, self-confirming checks,
and claims not backed by a run; (5) if the task changed the x86 host (host/*.cpp, host/build.py), run
`python -m unittest stand.test_real -v` with CIV5_REAL=1, CIV5_DLLS and CIV5_AUSTRIA_REFERENCE_DIR from HANDOFF.md
(serial, ~13 min) and report its outcome; the known stock FAIL on state_hash.map only is expected.
Never run the game, never push, never modify the branch; real engine processes one at a time.
Write {work}/review.md: first line exactly `VERDICT: PASS`, `VERDICT: FAIL` or `VERDICT: BLOCKED`; then findings
ordered by severity with exact paths/commands/outputs, what you reproduced, and the probes with their results.
PASS only if everything reproduced, no finding would mislead the owner, and no required check was skipped."""

FIX_PROMPT = """Task {id}, branch codex/{id} in {root}. An independent review returned FAIL; its findings are in
{work}/review.md. Address every finding at the root cause (no masking, no loosened gates, no excluded paths), rerun
the acceptance and the tests from a clean committed checkout (commit code first), update REPORT/HANDOFF/evidence, commit locally.
Never push or merge.
Write {work}/impl-status.md (first line STATUS: DONE or STATUS: BLOCKED) with what changed and why."""


def sh(args, cwd=ROOT, check=True, **kw):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=check, **kw)


def git(*args, check=True):
    return sh(['git', *args], check=check).stdout.strip()


def codex_command():
    # npm installs a .cmd shim on Windows; CreateProcess needs the node entry point behind it.
    exe = shutil.which('codex')
    if exe and exe.lower().endswith('.cmd'):
        return [shutil.which('node'), str(Path(exe).parent / 'node_modules' / '@openai' / 'codex' / 'bin' / 'codex.js')]
    return [exe or 'codex']


def codex(prompt, cwd, log, timeout):
    # The user's own config (model, sandbox) applies; the driver adds nothing dangerous.
    with log.open('w', encoding='utf-8') as stream:
        process = subprocess.Popen([*codex_command(), 'exec', '-C', str(cwd), '--skip-git-repo-check', prompt],
                                   stdout=stream, stderr=subprocess.STDOUT, cwd=cwd)
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            return 'TIMEOUT'
    return process.returncode


def snapshot(paths):
    digest = {}
    for path in paths:
        files = sorted(p for p in path.rglob('*') if p.is_file()) if path.is_dir() else [path]
        for file in files:
            if file.exists():
                digest[str(file)] = hashlib.sha256(file.read_bytes()).hexdigest()
    return digest


def engines_running():
    out = sh(['tasklist', '/FO', 'CSV', '/NH'], check=False).stdout.lower()
    return [name for name in ENGINE_PROCESSES if name.lower() in out]


def stop_signals(branch):
    problems = []
    for line in git('diff', '--name-status', f'main..{branch}').splitlines():
        status, path = line.split('\t')[0], line.split('\t')[-1]
        if not path.startswith(ALLOWED):
            problems.append(f'outside allowed paths: {path}')
        if path.startswith(FROZEN) or FROZEN_RE.match(path):
            problems.append(f'frozen path changed: {path}')
        if status.startswith('A'):
            size = int(git('cat-file', '-s', f'{branch}:{path}'))
            if size > MAX_NEW_FILE:
                problems.append(f'new file over 1 MiB: {path} ({size} bytes)')
    return problems


def verdict(path):
    if not path.exists():
        return 'MISSING'
    first = path.read_text(encoding='utf-8', errors='replace').splitlines()[:1]
    match = re.match(r'VERDICT:\s*(PASS|FAIL|BLOCKED)', first[0] if first else '')
    return match.group(1) if match else 'INVALID'


def push():
    for attempt in range(5):
        if sh(['git', 'push', 'origin', 'main'], check=False).returncode == 0:
            return True
        time.sleep(10 * (attempt + 1))
    return False


def run_task(task, dry):
    tid = task['id']
    work = WORK / tid
    work.mkdir(parents=True, exist_ok=True)
    branch = f'codex/{tid}'
    print(f'== {tid}')
    if dry:
        print('  would run implement -> review -> merge for', branch)
        return 'DRY'
    protected = snapshot(PROTECTED)
    head = git('rev-parse', '--short', 'HEAD')
    if git('rev-parse', '--verify', '--quiet', branch, check=False):
        print('  branch exists; reviewing it as is')
    else:
        status = codex(IMPL_PROMPT.format(id=tid, root=ROOT, head=head, work=work), ROOT, work / 'impl.log', IMPL_TIMEOUT)
        if status != 0:
            return f'IMPL_EXIT_{status}'
    for cycle in ('review', 'fix'):
        if git('rev-parse', '--verify', '--quiet', branch, check=False) == '':
            return 'NO_BRANCH'
        if git('status', '--porcelain'):
            return 'DIRTY_TREE'
        git('checkout', 'main')
        signals = stop_signals(branch)
        if signals:
            (work / 'stop.txt').write_text('\n'.join(signals), encoding='utf-8')
            return 'STOP_SIGNAL'
        worktree = ROOT.parent / f'civ5-review-{tid}'
        if not worktree.exists():
            git('worktree', 'add', '--detach', str(worktree), branch)
        else:
            sh(['git', 'checkout', '--detach', branch], cwd=worktree)
        status = codex(REVIEW_PROMPT.format(id=tid, worktree=worktree, root=ROOT, work=work), worktree,
                       work / f'{cycle}-review.log', REVIEW_TIMEOUT)
        result = verdict(work / 'review.md')
        print(f'  {cycle}: codex exit {status}, verdict {result}')
        if snapshot(PROTECTED) != protected:
            return 'PROTECTED_CHANGED'
        if result == 'PASS':
            break
        if result == 'BLOCKED' or cycle == 'fix':
            return f'REVIEW_{result}'
        (work / 'review-1.md').write_bytes((work / 'review.md').read_bytes())
        fix = codex(FIX_PROMPT.format(id=tid, root=ROOT, work=work), ROOT, work / 'fix.log', IMPL_TIMEOUT)
        if fix != 0:
            return f'FIX_EXIT_{fix}'
    if sh(['git', 'merge-base', '--is-ancestor', 'main', branch], check=False).returncode != 0:
        return 'NOT_FAST_FORWARD'
    git('checkout', 'main')
    git('merge', '--ff-only', branch)
    merged = git('rev-parse', '--short', 'HEAD')
    print(f'  merged main -> {merged}')
    if not push():
        return 'PUSH_FAILED'
    return 'MERGED'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--batch', type=int, default=BATCH)
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    state_path = WORK / 'state.json'
    state = json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {}
    queue = json.loads(QUEUE.read_text(encoding='utf-8'))
    merged = 0
    for task in queue['tasks']:
        if state.get(task['id'], {}).get('result') == 'MERGED':
            continue
        if engines_running():
            print('engine/game process running; refusing to start:', engines_running())
            return 2
        if git('status', '--porcelain') and not args.dry_run:
            print('working tree not clean; refusing to start')
            return 2
        # SSH/DNS to github flaps on this machine; refuse only after several attempts.
        if not any(sh(['git', 'fetch', 'origin'], check=False).returncode == 0 or time.sleep(15) for _ in range(6)):
            print('git fetch origin failed repeatedly; refusing to start')
            return 2
        if git('rev-parse', 'main') != git('rev-parse', 'origin/main'):
            print('main differs from origin/main; refusing to start')
            return 2
        result = run_task(task, args.dry_run)
        state[task['id']] = {'result': result, 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'main': git('rev-parse', '--short', 'HEAD')}
        state_path.write_text(json.dumps(state, indent=2) + '\n', encoding='utf-8')
        print(f'  result: {result}')
        if result == 'DRY':
            continue
        if result != 'MERGED':
            print('pipeline stopped; owner/Fable attention needed:', result)
            return 1
        merged += 1
        if merged >= args.batch:
            print(f'batch of {merged} merged; stopping for the Fable review')
            return 0
    print('queue exhausted')
    return 0


if __name__ == '__main__':
    sys.exit(main())
