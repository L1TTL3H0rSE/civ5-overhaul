"""Independent acceptance checks against S1 conventions and hashed DATA inputs."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import struct
from support import ROOT, SPEC, GAME, owned, sha, write, check_profile
from run_vectors import compare


def close(actual, expected, tolerance=1e-9):
    assert math.isfinite(actual) and abs(actual-expected) <= tolerance, (actual, expected, tolerance)


def center(x, y, size):
    all_x = [math.sqrt(3)*(col+((55+row) % 2)/2) for col in (0, size-1) for row in range(size)]
    return [math.sqrt(3)*(x+((55+y) % 2)/2) - (min(all_x)+max(all_x))/2, 0, -1.5*y + .75*(size-1)]


def relief(red, amplitude, x, z):
    radius = max(2*abs(x)/math.sqrt(3), abs(z+x/math.sqrt(3)), abs(z-x/math.sqrt(3)))
    low, high = min(red), max(red)
    if radius >= 1 or high == low:
        return 0
    u, v = 127*max(0, min(1, x/math.sqrt(3)+.5)), 127*max(0, min(1, z/2+.5))
    ix, iy = math.floor(u), math.floor(v)
    fx, fy = u-ix, v-iy
    a = red[iy*128+ix]*(1-fx) + red[iy*128+min(ix+1,127)]*fx
    b = red[min(iy+1,127)*128+ix]*(1-fx) + red[min(iy+1,127)*128+min(ix+1,127)]*fx
    return amplitude*((a*(1-fy)+b*fy)-low)/(high-low)*(1-radius**4)


def expected(family, operation):
    vectors = json.loads((SPEC / 'contract-vectors' / (family+'.json')).read_text())['vectors']
    return [v for v in vectors if v['input']['operation'] == operation]


def audit(directory, install):
    profile = check_profile(); manifest = {a['path']:a for a in profile['assets']['files']}
    directory = owned(directory)
    summary = json.loads((directory / 'capture-summary.json').read_text())
    run = json.loads((directory / 'run.json').read_text())
    assert sha(directory / 'run.json') == summary['run_sha256']
    heavy = summary['workload'] == 'heavy'; size = 40 if heavy else 7
    population = expected('S1-HEX', 'workload_population')[int(heavy)]['expected']
    crop_expected = expected('S1-PLOT', 'crop')[0]['expected']

    def data(name):
        asset = manifest[name]
        assert 'container' not in asset and name.startswith('game/')
        path = (install / name[5:]).resolve()
        assert install in path.parents
        content = path.read_bytes()
        assert len(content) == asset['bytes'] and hashlib.sha256(content).hexdigest() == asset['sha256']
        return content

    # This small independent DATA check verifies the native crop/placement audit, not a replacement renderer.
    raw_map = data('game/Assets/Maps/Mediterranean.Civ5Map')
    assert raw_map[0] & 127 == 7
    width, height = struct.unpack_from('<II', raw_map, 1); assert (width, height) == (104, 64)
    lengths = struct.unpack_from('<7I', raw_map, 14); assert sum(lengths) <= 1048576
    offset, tables = 42, []
    for length in lengths:
        assert offset+length <= len(raw_map)
        tables.append(raw_map[offset:offset+length].rstrip(b'\0').decode('utf-8').split('\0'))
        offset += length
    assert offset+width*height*8 <= len(raw_map)
    crop = [list(raw_map[offset+((55+y)*width+44+x)*8:offset+((55+y)*width+44+x)*8+8]) for y in range(7) for x in range(7)]
    assert hashlib.sha256(bytes(v for p in crop for v in p)).hexdigest() == crop_expected['sha256']
    pieces = ['Grass/Europe/Grass 01', 'Grass Hill/Europe/Grass_Hill_01', 'Plains/Europe/Plains 01',
              'Plains Hill/Europe/Plains Hill 01', 'Mountain/Europe/Euro_Moun_1_1']
    kinds = ['grass', 'grass_hill', 'plains', 'plains_hill', 'mountain']
    heights = {}
    for kind, piece in zip(kinds, pieces):
        content = data('game/Assets/terrain/pieces/'+piece+'_H.dds')
        assert content[:4] == b'DDS ' and struct.unpack_from('<II', content, 12) == (128, 128)
        assert struct.unpack_from('<I', content, 84)[0] == 36
        heights[kind] = ([struct.unpack_from('<H', content, 128+8*i)[0] for i in range(128*128)],
                         .95 if kind == 'mountain' else .35 if 'hill' in kind else .025)

    def ground_kind(x, y):
        p = crop[y%7*7+x%7]
        if p[4] == 2:
            return 'mountain'
        terrain = tables[0][p[0]]
        assert terrain in ('TERRAIN_GRASS', 'TERRAIN_PLAINS')
        return terrain[8:].lower() + ('_hill' if p[4] else '')

    eligible = [(x,y) for y in range(size) for x in range(size) if crop[y%7*7+x%7][4] == 0 and crop[y%7*7+x%7][2] == 255]
    units = [eligible[j*len(eligible)//50] for j in range(50)] if heavy else [(3,3)]
    frame_reports = []
    first_pixels = None
    renderer = run['renderer']; assert renderer['physical_client'] == summary['physical']
    assert renderer['backend'] == 'D3D11 hardware' and renderer['feature_level'] == 0xb000
    assert renderer['maximum_frame_latency'] == 2
    states = renderer['states']
    required_states = dict(output='RGBA8_UNORM', samples=1, depth='D32_FLOAT, LESS, write ALL, clear 1', blend='disabled',
                           ground_cull='BACK, front CCW', art_cull='NONE', sampler='bilinear repeat, explicit LOD 0',
                           srgb=False, clear=[.08,.1,.14,1], postprocess='none')
    assert compare(states, required_states)[0] == []
    textures = renderer['textures']; assert len(textures) == 6
    colors = {a['path'] for a in manifest.values() if a['scene'] and a.get('container','').endswith(('TerrainTextures.fpk','UnitsTextures.fpk'))}
    assert {t['asset'] for t in textures} == colors
    for t in textures:
        assert t['uploaded_format'] == 'BC3_UNORM' and t['uploaded_mips'] == t['mip_count']
        assert t['uploaded_mips'] == int(math.log2(max(t['width'],t['height'])))+1
        assert t['uploaded_bytes'] == manifest[t['asset']]['bytes']-128
    frames = renderer['frames']; assert [f['frame'] for f in frames] == list(range(2 if heavy else 181))
    assert len({f['uploaded_palette_sha256'] for f in frames}) == len(frames)
    for f in frames:
        assert f['draws'] == size*size+population['trees']+population['units']
        assert f['triangles'] == population['logical_triangles'] and f['vertices'] == population['logical_vertices']
        assert f['palettes_evaluated'] == f['palettes_uploaded'] == population['units']
        assert f['palette_bytes'] == population['units']*20*64 and f['culled_instances'] == 0
        assert f['timing_status'].startswith('NOT VALID')
    for capture in summary['captures']:
        assert sha(ROOT / capture['png']) == capture['png_sha256']
        assert sha(ROOT / capture['audit']) == capture['audit_sha256']
        pixels = (ROOT / capture['png']).with_suffix('.rgba').read_bytes()
        assert hashlib.sha256(pixels).hexdigest() == capture['rgba_sha256']
        vw, vh = summary['physical']; assert len(pixels) == vw*vh*4
        background = pixels[:4]
        assert all(abs(a-b) <= 1 for a,b in zip(background, (20,26,36,255)))
        occupied = [p for p in range(vw*vh) if pixels[p*4:p*4+4] != background]
        assert len(occupied) > vw*vh*.05 and all(pixels[p*4+3] == 255 for p in range(vw*vh))
        box = [min(p%vw for p in occupied), min(p//vw for p in occupied),
               max(p%vw for p in occupied), max(p//vw for p in occupied)]
        assert box[0] > 0 and box[1] > 0 and box[2] < vw-1 and box[3] < vh-1, 'patch clipped at image edge'
        changed = [] if first_pixels is None else [p for p in range(vw*vh) if first_pixels[p*4:p*4+4] != pixels[p*4:p*4+4]]
        if first_pixels is None: first_pixels = pixels
        else: assert 0 < len(changed) < vw*vh*.01, 'idle should change only a bounded unit region'
        scene = json.loads((ROOT / capture['audit']).read_text())
        assert scene['viewport'] == summary['physical'] and scene['workload'] == summary['workload']
        assert scene['profile'] == 'S1-3D-v1' and scene['frame'] == capture['frame']
        assert scene['inputs'] == [a for a in profile['assets']['files'] if a['scene']]
        assert compare(scene['crop'], crop_expected)[0] == []
        assert [p['raw'] for p in scene['crop_plots']] == crop
        assert scene['population'] == population
        assert scene['unit_mesh']['name'] == 'Warrior' and scene['unit_mesh']['vertices'] == 863 and scene['unit_mesh']['triangles'] == 674
        assert scene['forest_model'] == scene['forest_mesh']['name'] == 'Object11'
        assert scene['forest_mesh']['vertices'] == 9 and scene['forest_mesh']['triangles'] == 8
        assert scene['bones'] == 23 and scene['bindings'] == 20
        close(scene['unit_scale'], 1.6/(117.9019546508789+.037816017866134644))
        assert scene['unit_anchor'] == [0,0,-.037816017866134644]
        camera = scene['camera']
        assert camera['eye'] == ([52,70,82] if heavy else [9,12,14]) and camera['target'] == [0,.2,0]
        assert camera['up'] == [0,1,0] and camera['vertical_fov_degrees'] == 50 and camera['near'] == .1 and camera['far'] == 250
        duration = scene['animation']['duration']; close(duration, 6.000000476837158)
        assert compare(scene['animation'], expected('S1-ANIMATION','animation_metadata')[0]['expected'])[0] == []
        placements = []
        census = Counter()
        for y in range(size):
            for x in range(size):
                kind = ground_kind(x,y); census[kind] += 1; position = center(x,y,size)
                heights_for_plot = heights[kind]
                p = crop[y%7*7+x%7]
                if p[2] != 255:
                    assert tables[1][p[2]] == 'FEATURE_FOREST'
                    for ordinal,(dx,dz) in enumerate([(-.28,-.15),(.25,-.12),(0,.27)]):
                        placements.append(dict(plot=[x,y], kind='forest', ordinal=ordinal, position=[position[0]+dx,relief(*heights_for_plot,dx,dz),position[2]+dz],
                                               yaw_degrees=ordinal*120, phase_seconds=0))
                placements.append(dict(plot=[x,y], kind='terrain', terrain_kind=kind, ordinal=0, position=position, yaw_degrees=0, phase_seconds=0))
                if (x,y) in units:
                    ordinal=units.index((x,y))
                    placements.append(dict(plot=[x,y], kind='warrior', ordinal=ordinal, position=[position[0],relief(*heights_for_plot,0,0),position[2]],
                                           yaw_degrees=0, phase_seconds=ordinal*duration/len(units)))
        assert scene['terrain_kind_counts'] == dict(census)
        assert len(scene['instances']) == len(placements)
        error = 0
        for actual, wanted in zip(scene['instances'], placements):
            for key in ('plot','kind','ordinal','yaw_degrees'):
                assert actual[key] == wanted[key], (key,actual,wanted)
            if wanted['kind'] == 'terrain': assert actual['terrain_kind'] == wanted['terrain_kind']
            for a,e in zip(actual['position'],wanted['position']): close(a,e); error=max(error,abs(a-e))
            close(actual['phase_seconds'],wanted['phase_seconds'])
        assert len(scene['poses']) == len(units)
        assert len({json.dumps(p['palette']) for p in scene['poses']}) == len(units)
        palette_bytes = b''
        for i,pose in enumerate(scene['poses']):
            close(pose['time_seconds'], (scene['frame']/60+i*duration/len(units))%duration)
            assert len(pose['world_matrices']) == 23 and len(pose['palette']) == 20
            palette_bytes += struct.pack('<320f', *(value for matrix in pose['palette'] for row in matrix for value in row))
            if i == 0:
                oracle = next(v['expected'] for v in expected('S1-ANIMATION','sample_pose') if v['input']['time_seconds'] == pose['time_seconds'])
                assert compare({'world_matrices':pose['world_matrices']},
                               {'world_matrices':oracle['world_matrices'], 'absolute_tolerance':oracle['matrix_absolute_tolerance']})[0] == []
        frame = frames[scene['frame']]
        assert hashlib.sha256(palette_bytes).hexdigest() == frame['uploaded_palette_sha256']
        skin = scene['gpu_skin_check']; assert skin['status'] == 'PASS' and skin['vertices_checked'] == 863*len(units)
        assert skin['world_position_max_error'] <= .00005 and skin['world_normal_max_error'] <= .0001
        bindings = scene['source_material_bindings']
        assert bindings['unit']['shader'] == 'UnitShader_Skinned' and bindings['forest']['shader'] == 'SimpleShader'
        assert bindings['unit']['maps']['BaseTextureMap'].endswith('::warrior_diff.dds')
        assert bindings['forest']['maps']['BaseSampler'].endswith('::forest_europe.dds')
        frame_reports.append(dict(frame=scene['frame'], instances=len(placements), placement_max_error=error, gpu_skin=skin,
                                  camera=scene['camera'], population=population, terrain_kind_counts=dict(census),
                                  occupied_pixels=len(occupied), content_bounds_xyxy=box, changed_pixels_from_frame0=len(changed),
                                  png_sha256=capture['png_sha256'], audit_sha256=capture['audit_sha256']))
    assert [f['frame'] for f in frame_reports] == ([0] if heavy else [0,90,180])
    if not heavy: assert len({f['png_sha256'] for f in frame_reports}) == 3
    result = dict(status='PASS', workload=summary['workload'], viewport=summary['physical'], frames=frame_reports,
                  all_frame_palettes_advanced=True, submitted_draws=frames[0]['draws'], logical_triangles=population['logical_triangles'],
                  textures=textures, states=states, resources=renderer['resources'],
                  scope='Independent crop bytes, census, every placement, palette upload bytes, actual VS GPU readback; visual review separate')
    write(directory / 'audit-summary.json', result)
    print(f"PASS {summary['workload']} {summary['physical']}: scene semantic audit and GPU skin readback")
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--install', type=Path, default=Path(GAME))
    args = parser.parse_args()
    audit(args.directory, args.install.resolve())
