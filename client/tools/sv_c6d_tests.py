"""Actual knowledge barriers and D3D11 readback checks; expectations stay in Python."""
import json
import math
import subprocess

from asset_inventory import GAME, MODS
from c4b_profile import OUT, REPO, identity, write
from sv_gate import disk_gate


def main():
    directory = OUT / 'sv-c6d-tests'
    directory.mkdir(exist_ok=True)
    executable = identity(OUT / 'client.exe')
    records = {}

    def run(family, vectors):
        doc = dict(family=family, vectors=vectors)
        assert 'expected' not in json.dumps(doc)
        source = directory / (family+'.json')
        write(source, doc)
        disk_gate(family)
        result = subprocess.run([str(OUT / 'client.exe'), '--sv-vectors', str(source), '--install', str(GAME),
            '--mods', str(MODS), '--profile', str(OUT / 'c3c-profile.json')], cwd=REPO, capture_output=True, text=True)
        (directory / (family+'.log')).write_text(result.stdout+result.stderr, encoding='utf-8')
        assert result.returncode == 0, result.stderr
        rows = json.loads(result.stdout.strip().splitlines()[-1])['results']
        assert [r['id'] for r in rows] == [v['id'] for v in vectors]
        assert all('actual' in row and 'error' not in row and 'not_run' not in row for row in rows), rows
        records[family] = dict(input=identity(source), log=identity(directory / (family+'.log')), results=rows)
        return rows

    fields = {'terrain': ['terrain'], 'ordinary-feature': ['feature'], 'natural-wonder': ['feature'],
              'relief': ['terrain', 'feature', 'plot_type'], 'resource': ['resource'], 'river': ['river']}
    plot = dict(terrain=0, feature=5, plot_type=1, resource=1, river=dict(ne=True, w=False, nw=False))
    vectors, answers = [], []
    for layer, required in fields.items():
        for revealed, visible in ((True, True), (True, False), (False, False), (False, True)):
            for fog in (True, False):
                p = dict(plot, revealed=revealed, visible=visible)
                vectors.append(dict(id=f'{layer}-{revealed}-{visible}-fog-{fog}', input=dict(layer=layer, plot=p, fog_drawing=fog)))
                answers.append(dict(qualified_current_facts=revealed and visible,
                    omission_reason='' if revealed and visible else 'revealed-hidden' if revealed else 'unexplored'))
        for field in required:
            p = dict(plot, revealed=True, visible=True)
            del p[field]
            vectors.append(dict(id=layer+'-missing-'+field, input=dict(layer=layer, plot=p, fog_drawing=False)))
            answers.append(dict(qualified_current_facts=False, omission_reason='visible-current-facts-unavailable'))
    for layer, field, value in [('terrain','terrain',.5),('terrain','terrain',-1),('relief','plot_type',4),
                                 ('resource','resource',True),('ordinary-feature','feature','5')]:
        p = dict(plot, revealed=True, visible=True)
        p[field] = value
        vectors.append(dict(id=f'{layer}-invalid-{value}', input=dict(layer=layer, plot=p, fog_drawing=False)))
        answers.append(dict(qualified_current_facts=False, omission_reason='visible-current-facts-unavailable'))
    knowledge = run('C6d-KNOWLEDGE', vectors)
    for row, answer in zip(knowledge, answers):
        assert row['actual'] == answer, (row, answer)

    def mip(size, color):
        return dict(width=size, height=size, rgba=color*(size*size))

    def case(name, points, **kwargs):
        return dict(id=name, center=[128,128], map_width=166, copy=0, grid=False, phase=0,
            pan=[256,256], background=[0,0,0,0], points=points, **kwargs)

    solid = [mip(2, [32,96,192,0])]
    cases = [case('opaque-hex-caps', [[128,2],[128,128],[128,253],[20,30],[235,30]], hex=True, mips=solid)]
    wanted = [[[32,96,192,255]]*3+[[0,0,0,0]]*2]
    grid = case('grid-inset', [[128,2],[128,6],[128,249],[128,253],[20,128],[22,128]], hex=True, mips=solid)
    grid['grid'] = True
    cases.append(grid)
    wanted.append([[0,0,0,0],[32,96,192,255],[32,96,192,255],[0,0,0,0],[0,0,0,0],[32,96,192,255]])
    alpha = case('sprite-alpha-add', [[128,128]], hex=False, mips=[mip(2,[32,96,192,128])])
    alpha['background'] = [20/255,40/255,60/255,64/255]
    cases.append(alpha)
    wanted.append([[26,68,126,192]])
    texels = [[0,0,0,255],[255,0,0,255],[0,255,0,255],[0,0,255,255]]
    texture = [dict(width=2, height=2, rgba=sum(texels, []))]
    cases.append(case('linear-repeat', [[0,0],[64,64],[192,64],[64,192],[192,192],[128,128]], hex=False,
        mips=texture, uv_origin=[2-.5/256,-3-.5/256], uv_scale=[1,1]))
    wanted.append([[64,64,64,255],*texels,[64,64,64,255]])
    cases.append(case('all-mips-uploaded', [[128,128],[2,2]], hex=False, uv_scale=[256,256],
        mips=[mip(8,[255,0,255,255]),mip(4,[0,255,0,255]),mip(2,[0,0,255,255]),mip(1,[255,255,255,255])]))
    wanted.append([[255,255,255,255]]*2)

    def sample(x, y):
        u, v = x/256*2-.5, y/256*2-.5
        ix, iy = math.floor(u), math.floor(v)
        fx, fy = u-ix, v-iy
        return [round(sum(texels[((iy+j)%2)*2+(ix+i)%2][c]*(fx if i else 1-fx)*(fy if j else 1-fy)
            for j in (0,1) for i in (0,1))) for c in range(4)]

    points = [[238,128],[239,128],[350,128]]
    cases.append(case('continuous-map-uv', points, hex=True, mips=texture, second_center=[350,128]))
    wanted.append([sample(x+.5,y+.5) for x,y in points])
    for strip in (-1, 1):
        wrap = case(f'wrap-uv-{strip}', [[128,128]], hex=True, mips=texture)
        wrap.update(map_width=3, copy=strip, pan=[256+strip*666,256])
        cases.append(wrap)
        wanted.append([sample(128.5+strip*666,128.5)])
    gpu = run('C6d-GPU', [dict(id='readback', input=dict(viewport=[512,512], cases=cases))])[0]['actual']
    assert len(gpu['cases']) == len(wanted)
    for row, inputs, answers in zip(gpu['cases'], cases, wanted):
        assert row['id'] == inputs['id'] and len(row['samples']) == len(answers)
        assert all(abs(a-b)<=1 for pixel, answer in zip(row['samples'],answers) for a,b in zip(pixel,answer)), (row, answers)
    assert identity(OUT / 'client.exe') == executable
    report = dict(status='PASS', executable=executable, knowledge_cases=len(knowledge), gpu_cases=len(cases),
                  gpu_pixels=sum(len(c['points']) for c in cases), scope='own synthetic boundary/GPU tests; native conformance NOT VERIFIED', records=records)
    write(OUT / 'sv-c6d-tests.json', report)
    print('PASS',len(knowledge),'knowledge cases;',len(cases),'GPU readback cases;',report['gpu_pixels'],'sampled pixels')


if __name__ == '__main__':
    main()
