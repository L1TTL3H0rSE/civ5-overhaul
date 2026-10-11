"""Exercise actual C6f GPU materials and boundaries; all expectations stay here."""
import json
import subprocess

from asset_inventory import GAME, MODS
from c4b_profile import OUT, REPO, identity, write
from sv_gate import disk_gate


def main():
    directory = OUT / 'sv-c6f-tests'
    directory.mkdir(exist_ok=True)
    executable = identity(OUT / 'client.exe')
    cases, answers = [], []
    for name, alpha, color in [('hidden', .6000000238418579, [40, 60, 80, 255]),
                               ('unexplored', 1, [0, 0, 0, 255])]:
        cases.append(dict(id=name, center=[128, 128], map_width=166, copy=0, grid=False,
            phase=0, pan=[256, 256], background=[100/255, 150/255, 200/255, 1],
            points=[[128, 2], [128, 128], [128, 253], [20, 30]], hex=True,
            mips=[dict(width=1, height=1, rgba=[255, 255, 255, 255])],
            material='solid', color=[0, 0, 0, alpha]))
        answers.append([color]*3+[[100, 150, 200, 255]])
    sample = [128/255, 64/255, 0, 128/255]
    a, b = [.2, .4, .8, 1], [.8, .3, .1, 1]
    for material in ['unit-icon', 'unit-backdrop', 'unit-highlight', 'unit-health', 'city-health']:
        c = dict(id=material, center=[128,128], map_width=166, copy=0, grid=False, phase=0,
            pan=[256,256], background=[0,0,0,0], points=[[128,64],[64,192]], hex=False,
            mips=[dict(width=1,height=1,rgba=[128,64,0,128])], material=material,
            color=a, secondary=b, opacity=.75, pulse=.5, health=.5)
        cases.append(c)
        if material in ('unit-health', 'city-health'):
            answers.append([[0,0,0,255],[255,255,0,255]])
        else:
            alpha = sample[3]*.75*(.5 if material=='unit-icon' else 1)
            rgb = ([a[k]*sample[0] for k in range(3)] if material=='unit-icon' else
                   [a[k]*sample[0]+b[k]*sample[1] for k in range(3)] if material=='unit-backdrop' else [1,1,1])
            answers.append([[round(x*alpha*255) for x in rgb]+[round(alpha*255)]]*2)
    doc = dict(family='C6d-GPU', vectors=[dict(id='c6f-materials', input=dict(viewport=[512, 512], cases=cases))])
    assert 'expected' not in json.dumps(doc)
    source = directory / 'gpu.json'
    write(source, doc)
    disk_gate('C6f GPU tests')
    result = subprocess.run([str(OUT / 'client.exe'), '--sv-vectors', str(source), '--install', str(GAME),
        '--mods', str(MODS), '--profile', str(OUT / 'c3c-profile.json')], cwd=REPO, capture_output=True, text=True)
    (directory / 'gpu.log').write_text(result.stdout+result.stderr, encoding='utf-8')
    assert result.returncode == 0, result.stderr
    rows = json.loads(result.stdout.strip().splitlines()[-1])['results']
    assert len(rows) == 1 and 'actual' in rows[0], rows
    for row, wanted in zip(rows[0]['actual']['cases'], answers):
        assert len(row['samples']) == len(wanted)
        assert all(abs(a-b)<=1 for pixel, answer in zip(row['samples'],wanted) for a,b in zip(pixel,answer)), (row,wanted)
    assert identity(OUT / 'client.exe') == executable
    write(OUT / 'sv-c6f-tests.json', dict(status='PASS', executable=executable,
        input=identity(source), log=identity(directory / 'gpu.log'), cases=len(cases), pixels=sum(map(len,answers)),
        results=rows, scope='own D3D11 material readback; native conformance NOT VERIFIED'))
    print('PASS C6f GPU:', len(cases), 'cases;', sum(map(len,answers)), 'pixels')


if __name__ == '__main__':
    main()
