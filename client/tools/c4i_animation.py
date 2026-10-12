"""Check diagnostic containment of an uncontracted animation; no native semantics inferred."""
import json
import subprocess

from asset_inventory import GAME, MODS
from c4b_profile import OUT, REPO, identity, write


def main():
    path = OUT / 'c4i-animation-input.json'
    write(path, dict(family='C4-ANIMATION', vectors=[dict(id='C4i.OneBounce-unsupported', input=dict(
        cycle='OneBounce', progress=0.25, alpha=0.4, alpha_start=0, alpha_end=1,
        stopped=False, delta=2, speed=1, callback='cb', child_progress=0))]))
    command = [str(OUT / 'client.exe'), '--c4-vectors', str(path), '--install', str(GAME),
               '--mods', str(MODS), '--profile', str(OUT / 'c3c-profile.json')]
    result = subprocess.run(command, cwd=REPO, capture_output=True, text=True, encoding='utf-8', check=True)
    row = json.loads(result.stdout)['results'][0]['actual']
    assert row['animation_failure'] == 'MEASURE-C4G-MOTION: unsupported animation cycle OneBounce'
    assert row['progress'] == 0.25 and abs(row['alpha'] - 0.4) < 1e-6 and not row['state_changed']
    assert row['callbacks'] == [] and row['child_delta'] == 2 and row['draw_items'] == 0
    write(OUT / 'c4i-animation-check.json', dict(status='PASS', executable=identity(OUT / 'client.exe'),
        stimulus=identity(path), actual=row,
        scope='Unsupported animation neither advances nor draws its branch; other update traversal continues. OneBounce remains NOT RUN.'))
    print('PASS unsupported-animation containment; native OneBounce remains NOT RUN')


if __name__ == '__main__':
    main()
