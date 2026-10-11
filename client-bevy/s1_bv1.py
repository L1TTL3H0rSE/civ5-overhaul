"""Recheck the unchanged BV1 target against its frozen original checks."""
import collections
import json
from pathlib import Path
import subprocess
import sys

from s1_build import gate
from s1_vectors import HERE, ROOT, OUT, save, sha

REVISION = 'cddeb5c'
INSTALL = "Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V"
MODS = "C:/Users/Maks/Documents/My Games/Sid Meier's Civilization 5/MODS"


def main():
    directory = OUT/'bv1-baseline'
    files = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', REVISION, 'client/spec/contract-vectors'], cwd=ROOT).decode().splitlines()
    files = [p for p in files if Path(p).name.startswith('C2-') and p.endswith('.json')]
    files += ['client/tools/run_vectors.py', 'client/spec/m1-main-menu-assets.json',
              'client/spec/fpk-test-vectors.json', 'client/spec/texture-font-test-vectors.json']
    rows = []
    for name in files:
        data = subprocess.check_output(['git', 'show', REVISION+':'+name], cwd=ROOT)
        path = directory/name
        if path.exists():
            assert path.read_bytes() == data, 'retain changed local copy; never replace it'
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        rows.append(dict(path=name, sha256=sha(path)))
    save(directory/'source-manifest.json', dict(revision=REVISION, files=rows))
    assert not subprocess.check_output(['git', 'diff', REVISION, '--', 'client-bevy/src'], cwd=ROOT)
    exe = HERE/'target/release/civ5-client-bevy.exe'
    outputs = directory/'client-bevy/out'
    outputs.mkdir(parents=True, exist_ok=True)
    commands = []
    def execute(label, command):
        gate('BV1 '+label, 6144)
        with (outputs/(label+'.stdout.log')).open('w', encoding='utf-8') as stdout, (outputs/(label+'.stderr.log')).open('w', encoding='utf-8') as stderr:
            result = subprocess.run(command, cwd=directory, stdout=stdout, stderr=stderr)
        commands.append(dict(label=label, command=command, exit=result.returncode))
        return result.returncode
    assert execute('self-test', [str(exe), '--self-test']) == 0
    execute('vectors', [sys.executable, str(directory/'client/tools/run_vectors.py'), '--exe', str(exe), '--install', INSTALL, '--mods', MODS])
    vectors = json.loads((directory/'client/out/vectors/summary.json').read_text())
    failures = [r for r in vectors['vectors'] if r['status'] != 'PASS']
    assert (vectors['PASS'], vectors['FAIL'], len(vectors['vectors'])) == (189, 1, 190)
    assert [r['id'] for r in failures] == ['C2-TIME.promotions-expired']
    assert execute('loaders', [str(exe), '--loader-tests', '--install', INSTALL, '--mods', MODS]) == 0
    loaders = json.loads((outputs/'loaders.stdout.log').read_text())
    assert len(loaders['tests']) == 728 and all(r['status'] == 'PASS' for r in loaders['tests'])
    pixels = collections.Counter(r['pixel_decode'] for r in loaders['tests'] if 'pixel_decode' in r)
    assert pixels == dict(PASS=104, UNSUPPORTED=13)
    menu_exit = execute('menu', [str(exe), '--m1', '--install', INSTALL, '--mods', MODS,
                                  '--dump-tree', str(outputs/'m1-tree.json'), '--screenshot', str(outputs/'m1.png')])
    assert menu_exit == 2, 'BV1 partial provider boundary must remain explicit'
    tree = json.loads((outputs/'m1-tree.json').read_text())
    def nodes(node):
        yield node
        for child in node['children']:
            yield from nodes(child)
    all_nodes = list(nodes(tree))
    lua = json.loads((outputs/'m1-lua.json').read_text())
    missing = json.loads((outputs/'m1-missing.json').read_text())
    assert len(all_nodes) == 2282 and len(lua) == 95 and sum(r['completed'] for r in lua) == 30
    assert len(missing) == 575 and len({r['api'] for r in missing}) == 27
    profile = json.loads((outputs/'m1-profile.json').read_text())
    assert profile['screenshot_result'] == 'Some(Ok(()))' and profile['physical_size'] == [3840,2160]
    summary = dict(status='KEPT; original known limits reproduced', binary_sha256=sha(exe),
                   source_unchanged_from=REVISION, vector_counts=dict(PASS=189, FAIL=1), known_failures=failures,
                   loader_pass=728, pixel_decode=pixels, tree_nodes=len(all_nodes), lua_chunks=len(lua),
                   lua_completed=30, diagnostic_count=len(missing), diagnostic_labels=27,
                   screenshot_sha256=sha(outputs/'m1.png'), commands=commands,
                   limits='Full M1/native pixel acceptance NOT RUN; original BV1 partial scene only. Timing NOT VALID — interference.')
    save(OUT/'bv1-regression-summary.json', summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
