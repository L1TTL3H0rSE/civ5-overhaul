"""Read-only final scope, source, package and Python-syntax checks."""
import argparse
import ast
from datetime import datetime, timezone
import subprocess
from common import ROOT, WORK, STORAGE, cl3, configure


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, encoding='utf-8').strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    args = parser.parse_args()
    configure()
    assert args.name.replace('-', '').isalnum()
    assert git('branch', '--show-current') == 'codex/CL12'
    base = '20f6b22cf86bce75f91d94e5676d8a5dfcdc8b42'
    changes = set(git('diff', '--name-only', base).splitlines())
    changes.update(git('ls-files', '--others', '--exclude-standard').splitlines())
    assert all(p == 'HANDOFF.md' or p.startswith(('host/', 'stand/')) for p in changes), changes
    assert not git('diff', '--name-only', base, '--', 'client', 'client-bevy', 'vp-src')
    client_sources = git('ls-files', 'client').splitlines()
    for name in client_sources:
        assert cl3.info(ROOT/name)['sha256'] == cl3.info(STORAGE/'client-runtime'/name)['sha256'], name
    assert (ROOT/'HANDOFF.md').read_text(encoding='utf-8').splitlines()[0] == git('show', base+':HANDOFF.md').splitlines()[0]
    python = []
    for name in sorted(changes):
        path = ROOT/name
        if path.is_file():
            assert path.stat().st_size <= 1024**2, path
            if path.suffix == '.py':
                ast.parse(path.read_text(encoding='utf-8-sig'), filename=name)
                python.append(name)
    manifest = cl3.read(WORK/'final-source-manifest.json')
    for row in manifest['sources'] + manifest['binaries']:
        assert cl3.info(row['path']) == row, row['path']
    audited = {row['file']['path']: row['file'] for row in cl3.read(WORK/'source-audit.json')['methods']}
    for row in audited.values():
        assert cl3.info(row['path']) == row, row['path']
    bundle = ROOT/'host/out/cl12'
    verified = []
    for line in (bundle/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        assert name == name.replace('\\', '/').split('/')[-1]
        row = cl3.info(bundle/name)
        assert row['sha256'] == digest, name
        verified.append(row)
    assert {p.name for p in bundle.iterdir()} == {row['path'].replace('\\', '/').split('/')[-1] for row in verified} | {'SHA256SUMS'}
    assert len(verified) == 15
    from ledger_selftest import main as check_ledger_classification
    check_ledger_classification()
    subprocess.run(['git', '-c', 'core.safecrlf=false', 'diff', '--check', base], cwd=ROOT, check=True)
    target = WORK/(args.name+'.json')
    assert not target.exists()
    cl3.write(target, dict(status='PASS', observed_utc=datetime.now(timezone.utc).isoformat(),
        scope='Static scope/package checks; no native regression or independent review claim',
        source_files=len(manifest['sources']), unchanged_binaries=len(manifest['binaries']),
        unchanged_audited_source_files=len(audited),
        ledger_classification_selftest='PASS',
        python_syntax=python, package_files=verified, changed_paths=sorted(changes),
        forbidden_trees_unchanged=True, handoff_h1_unchanged=True,
        unchanged_client_source_copies=len(client_sources)))
    print('PASS:', len(manifest['sources']), 'frozen sources;', len(python), 'Python files; 15 package hashes; scope and sizes')


if __name__ == '__main__':
    main()
