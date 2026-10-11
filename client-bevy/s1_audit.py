"""Single scene smokes and deterministic audit. Not the paired S1d campaign."""
import argparse
import collections
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import time

from PIL import Image
from build import process_memory
from measure import windows
from s1_build import gate
from s1_vectors import HERE, ROOT, OUT, save, sha

CELLS = {
    'small-1080-f0': ('small', 1920, 1080, 0, False, 'vulkan'),
    'heavy-1080-f0': ('heavy', 1920, 1080, 0, False, 'vulkan'),
    'small-p2-f0': ('small', 3834, 2120, 0, False, 'vulkan'),
    'small-p2-f90': ('small', 3834, 2120, 90, False, 'vulkan'),
    'small-p2-f180': ('small', 3834, 2120, 180, False, 'vulkan'),
    'heavy-p2-f0': ('heavy', 3834, 2120, 0, False, 'vulkan'),
    'heavy-advance-smoke': ('heavy', 1920, 1080, 0, True, 'vulkan'),
    'small-dx12-diagnostic': ('small', 1920, 1080, 0, False, 'dx12'),
}


def modules(pid):
    """Paths/sizes of modules loaded by our own child; no executable content is read."""
    from ctypes import wintypes as w
    kernel, psapi = ctypes.WinDLL('kernel32'), ctypes.WinDLL('psapi')
    kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    kernel.OpenProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    psapi.EnumProcessModulesEx.argtypes = [w.HANDLE, ctypes.POINTER(w.HMODULE), w.DWORD, ctypes.POINTER(w.DWORD), w.DWORD]
    psapi.GetModuleFileNameExW.argtypes = [w.HANDLE, w.HMODULE, w.LPWSTR, w.DWORD]
    handle = kernel.OpenProcess(0x410, False, pid)
    if not handle:
        return []
    try:
        array = (w.HMODULE*1024)()
        size = w.DWORD()
        if not psapi.EnumProcessModulesEx(handle, array, ctypes.sizeof(array), ctypes.byref(size), 3):
            return []
        assert size.value <= ctypes.sizeof(array)
        rows = []
        for module in array[:size.value//ctypes.sizeof(w.HMODULE)]:
            name = ctypes.create_unicode_buffer(32768)
            if psapi.GetModuleFileNameExW(handle, module, name, len(name)):
                path = Path(name.value)
                rows.append(dict(path=str(path), name=path.name, file_bytes=path.stat().st_size))
        return rows
    finally:
        kernel.CloseHandle(handle)


def audit(base, cell):
    workload, width, height, frame, advance, backend = cell
    data = json.loads(base.with_suffix('.json').read_text())
    launcher = json.loads(base.with_suffix('.launcher.json').read_text())
    observed_sizes = {tuple(w['client_size']) for sample in launcher['samples'] for w in sample['windows']}
    assert (width, height) in observed_sizes, 'Win32 client rectangle was not observed at prescribed size'
    manifest = json.loads((ROOT/'client/spec/3d/assets.json').read_text())
    payloads = manifest['files']
    expected_hashes = {p['path']: p['sha256'] for p in payloads if p['scene']}
    assert data['input_hashes'] == expected_hashes and len(expected_hashes) == 23
    assert data['payload_read_bytes'] == sum(p['bytes'] for p in payloads if p['scene'])
    assert data['asset_read_bytes'] > data['payload_read_bytes']
    assert data['capture_result'] == 'Some(Ok(()))'
    assert data['frame'] == frame and data['workload'] == workload
    assert data['window_physical'] == [width, height]
    assert data['render_state']['physical_target'] == [width, height]
    heavy = workload == 'heavy'
    n, trees, units, triangles = (40, 1368, 50, 2502244) if heavy else (7, 42, 1, 76274)
    placements = data['placements']
    assert placements == sorted(placements, key=lambda p: (p['plot'][1], p['plot'][0], p['kind'], p['ordinal']))
    assert len({(tuple(p['plot']), p['kind'], p['ordinal']) for p in placements}) == len(placements)
    counts = collections.Counter(p['kind'] for p in placements)
    assert counts['forest'] == trees and counts['warrior'] == units
    assert len(placements) == n*n+trees+units
    assert sum(data['terrain_kind_counts'].values()) == n*n
    assert data['bones'] == 23 and len(data['bindings']) == 20
    for kind, vertices, mesh_triangles in [('warrior', 863, 674), ('forest', 9, 8)]:
        assert data[kind]['vertices'] == vertices and data[kind]['triangles'] == mesh_triangles
    for ground in data['ground']:
        assert ground['vertices'] == 918 and ground['triangles'] == 1536
    assert len(data['ground']) == 5
    ground = {tuple(p['plot']): p for p in placements if p['kind'] not in ('forest','warrior')}
    forest_plots = {tuple(p['plot']) for p in placements if p['kind'] == 'forest'}
    eligible = sorted((plot for plot,p in ground.items() if p['kind'] in ('grass','plains') and plot not in forest_plots), key=lambda p:(p[1],p[0]))
    expected_unit_plots = [eligible[j*len(eligible)//50] for j in range(50)] if heavy else [(3,3)]
    if heavy:
        assert len(eligible) == 416 and len(forest_plots) == 456
    duration = json.loads((ROOT/'client/spec/3d/contract-vectors/S1-ANIMATION.json').read_text())['vectors'][0]['expected']['duration']
    assert len(data['units']) == units and len({json.dumps(u['palette']) for u in data['units']}) == units
    for i, unit in enumerate(data['units']):
        assert unit['instance'] == i and tuple(unit['plot']) == expected_unit_plots[i]
        assert abs(unit['phase']-i*duration/units) < 1e-9
        assert abs(unit['time_seconds']-(frame/60+i*duration/units)%duration) < 1e-9
    for p in placements:
        if p['kind'] == 'forest':
            assert p['yaw_degrees'] == 120*p['ordinal']
            origin = ground[tuple(p['plot'])]['translation']
            dx, dz = [(-.28,-.15),(.25,-.12),(0.,.27)][p['ordinal']]
            assert abs(p['translation'][0]-origin[0]-dx) < 1e-9
            assert abs(p['translation'][2]-origin[2]-dz) < 1e-9
    camera = data['camera']
    assert camera == dict(eye=[52.,70.,82.] if heavy else [9.,12.,14.], target=[0.,.2,0.], up=[0.,1.,0.], fov_degrees=50., near=.1, far=250.)
    render = data['render']
    assert render['expected_palettes'] == render['matched_palettes'] == units
    assert render['palette_max_abs_delta'] <= 2e-4
    assert render['submitted_instances'] == render['logical_instances'] == len(placements)
    assert render['submitted_triangles'] == triangles
    assert render['submitted_vertices'] == n*n*918 + trees*9 + units*863
    assert render['unsupported_bins'] == 0 and render['direct_draws'] == 7
    assert render['pipelines_waiting'] == 0
    assert {view['main_format'] for view in render['view_textures']} == {'Rgba8Unorm'}
    diagnostics = {d['path']: d['value'] for d in data['diagnostics']}
    gpu_triangles = diagnostics.get('render/main_opaque_pass_3d/clipper_invocations')
    if backend == 'vulkan' or gpu_triangles is not None:
        assert gpu_triangles == triangles, 'GPU primitive statistics differ from logical scene'
    for group in render['opaque_bins']:
        assert group['pipeline_ready'] and group['samples'] == 1
        assert 'format: Rgba8Unorm,' in group['targets'] and 'blend: None' in group['targets']
        assert 'GreaterEqual' in group['depth'] and 'depth_write_enabled: Some(true)' in group['depth']
        double = any(k in group['kinds'] for k in ('warrior', 'forest'))
        assert ('cull_mode: None' if double else 'cull_mode: Some(Back)') in group['primitive']
    by_path = {p['path']: p for p in payloads}
    bindings = data['material_bindings']
    expected_bindings = {
        'grass': ('euro_grassland_d.dds','euro_grassland_d.dds',0,False),
        'grass_hill': ('euro_grassland_d.dds','euro_mountain_base_d.dds',1,False),
        'plains': ('euro_plain_d.dds','euro_plain_d.dds',0,False),
        'plains_hill': ('euro_plain_d.dds','euro_mountain_base_d.dds',1,False),
        'mountain': ('euro_mountain_base_d.dds','euro_mountain_top_d.dds',2,False),
        'forest': ('forest_europe.dds','forest_europe.dds',3,True),
        'warrior': ('warrior_diff.dds','warrior_diff.dds',0,True),
    }
    assert bindings.keys() == expected_bindings.keys()
    for kind, expected in expected_bindings.items():
        assert tuple(bindings[kind][k] for k in ('base','top','mode','double_sided')) == expected
        assert bindings[kind]['alpha_cutoff'] == (128/255 if kind == 'forest' else None)
    assert len(data['textures']) == 6
    gpu_textures = {t['name']: t for t in render['gpu_textures']}
    assert len(gpu_textures) == 6
    for texture in data['textures']:
        source = by_path[texture['path']]
        assert texture['sha256'] == source['sha256']
        assert texture['mips'] == source['dds']['mip_count']
        assert [texture['width'], texture['height']] == [source['dds']['width'], source['dds']['height']]
        assert texture['format'] == 'BC3_UNORM' and texture['uploaded_bytes'] == source['bytes']-128
        uploaded = gpu_textures[texture['path'].split('::')[-1]]
        assert uploaded['format'] == 'Bc3RgbaUnorm' and uploaded['mips'] == texture['mips']
        assert uploaded['size'] == [texture['width'], texture['height']]
    history = [p for p in data['palette_history'] if p['matched'] == units]
    assert len(history) >= 10 and all(p['max_delta'] <= 2e-4 for p in history)
    if advance:
        assert len({p['frame'] for p in history}) >= 10
        assert len({p['staging_sha256'] for p in history}) >= 10
    with Image.open(base.with_suffix('.png')) as image:
        image.load()
        assert image.size == (width, height)
        pixels = image.convert('RGBA')
        assert hashlib.sha256(pixels.tobytes()).hexdigest() == data['readback']['raw_rgba_sha256']
        corners = [pixels.getpixel(p) for p in ((0,0),(width-1,0),(0,height-1),(width-1,height-1))]
        assert all(all(abs(a-b)<=1 for a,b in zip(c,(20,26,36,255))) for c in corners), corners
        histogram = collections.Counter(pixels.get_flattened_data())
        background = sum(v for c,v in histogram.items() if all(abs(a-b)<=1 for a,b in zip(c,(20,26,36,255))))
        assert .05 < 1-background/(width*height) < .9, 'empty or overfull patch'
        image_info = dict(dimensions=[width,height], unique_colors=len(histogram), background_pixels=background, sha256=sha(base.with_suffix('.png')))
    return dict(status='PASS', workload=workload, frame=frame, backend=backend,
                semantic_instances=len(placements), logical_triangles=triangles, submitted_triangles=render['submitted_triangles'],
                direct_draws=render['direct_draws'], palette_checks=len(history), palette_max_abs_delta=render['palette_max_abs_delta'],
                gpu_triangles=gpu_triangles, gpu_vertex_invocations=diagnostics.get('render/main_opaque_pass_3d/vertex_shader_invocations'),
                image=image_info, audit_sha256=sha(base.with_suffix('.json')),
                visual_acceptance='Separate human/agent image inspection required; these are deterministic checks.')


def run(label, cell, exe, install):
    base = OUT/'scenes'/label
    base.parent.mkdir(parents=True, exist_ok=True)
    if base.with_suffix('.json').exists():
        raise ValueError('Retain prior attempt; choose a new --suffix')
    workload, width, height, frame, advance, backend = cell
    command = [str(exe), '--scene', str(base), '--install', install, '--workload', workload,
               '--width', str(width), '--height', str(height), '--frame', str(frame), '--backend', backend]
    if advance:
        command += ['--advance', '1']
    gate('scene '+label, 6144)
    ctypes.WinDLL('user32').SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    samples = []
    loaded_modules = {}
    with base.with_suffix('.stdout.log').open('w') as stdout, base.with_suffix('.stderr.log').open('w') as stderr:
        started = time.perf_counter()
        process = subprocess.Popen(command, cwd=ROOT, stdout=stdout, stderr=stderr)
        while process.poll() is None:
            samples.append(dict(seconds=time.perf_counter()-started, memory=process_memory(process.pid), windows=windows(process.pid)))
            if samples[-1]['windows'] and len(samples)%5 == 0:
                for module in modules(process.pid):
                    loaded_modules[module['path']] = module
            time.sleep(.1)
    result = dict(command=command, exit=process.returncode, seconds=time.perf_counter()-started, binary_sha256=sha(exe),
                  samples=samples, modules=list(loaded_modules.values()),
                  sampler='Win32 process memory/client rectangle at 100 ms; loaded-module metadata each fifth sample; bounded by child lifetime',
                  timing='NOT VALID — interference; single instrumentation smoke, no campaign')
    save(base.with_suffix('.launcher.json'), result)
    assert process.returncode == 0, f'{label}: exit {process.returncode}; inspect retained stderr'
    result = audit(base, cell)
    save(base.with_suffix('.verification.json'), result)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cell', choices=[*CELLS, 'all'], default='all')
    parser.add_argument('--suffix', default='')
    parser.add_argument('--exe', type=Path, default=HERE/'target/release/civ5-s1.exe')
    parser.add_argument('--install', default="Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V")
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    for name, cell in CELLS.items():
        if args.cell in ('all', name):
            label = name+args.suffix
            if args.verify_only:
                print(json.dumps(audit(OUT/'scenes'/label, cell)))
            else:
                run(label, cell, args.exe.resolve(), args.install)
