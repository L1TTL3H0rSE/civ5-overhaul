"""S1 deterministic burden/build accounting; never runs a frame timing campaign."""
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
from support import HERE, ROOT, OUT, owned, sha, write, check_profile

AREAS = {
    'import/container': ['data.h', 'data.cpp', 'granny.cpp'],
    'mesh/skeleton/animation': ['animation.h', 'animation.cpp', 'models.h'],
    'terrain': ['scene.h', 'terrain.cpp', 'geometry.cpp', 'scene_data.h', 'scene.cpp'],
    'material/shader': ['material.cpp', 'scene.hlsl'],
    'renderer/platform': ['render.h', 'render.cpp'],
    'diagnostics/vector runner/build': ['main.cpp', 'support.py', 'build.py', 'run_vectors.py',
                                        'test_runner.py', 'account.py', 'run_scene.py', 'audit.py', 'self_test.cpp', 'preflight.py'],
}


def lines(path):
    return sum(bool(line.strip()) for line in path.read_text(encoding='utf-8').splitlines())


def code_count():
    by_file = {name:dict(area=area, nonblank=lines(HERE / name), sha256=sha(HERE / name))
               for area, names in AREAS.items() for name in names if (HERE / name).is_file()}
    sources = {p.name for p in HERE.iterdir() if p.suffix in ('.cpp', '.h', '.py', '.hlsl')}
    if sources != set(by_file):
        raise ValueError('unaccounted source files: ' + str(sources ^ set(by_file)))
    reused = {str(p.relative_to(ROOT)):dict(nonblank=lines(p), sha256=sha(p), modified_lines=0)
              for p in [HERE.parent / 'src' / n for n in ('common.cpp', 'common.h', 'assets.cpp', 'assets.h')]}
    areas = {area:sum(v['nonblank'] for v in by_file.values() if v['area']==area) for area in AREAS}
    return dict(definition='Nonblank source lines including comments; whole compiled reused files, including unused facilities',
                own_by_file=by_file, own_by_area=areas, own_total=sum(areas.values()), reused_by_file=reused,
                reused_total=sum(v['nonblank'] for v in reused.values()), reused_modified_lines=0,
                reused_offline_tools={'client/tools/fpk_probe.py': dict(nonblank=lines(HERE.parent / 'tools/fpk_probe.py'),
                                        sha256=sha(HERE.parent / 'tools/fpk_probe.py'), modified_lines=0)},
                total_target_own_code=sum(areas.values())+sum(v['nonblank'] for v in reused.values()),
                generated_source_lines=0, excluded='Manifest/spec/vector JSON, docs, asset-derived logs/buffers; generated XML build manifest reported separately')


def dependencies(exe, build, scene_run):
    run = json.loads(scene_run.read_text(encoding='utf-8'))
    modules = [Path(p) for p in run['loaded_module_paths']]
    crt = [p for p in modules if p.name.lower() in ('msvcp90.dll', 'msvcr90.dll')]
    assert len(crt) == 2 and crt[0].parent == crt[1].parent
    assembly = crt[0].parent
    manifest = assembly.parent / 'Manifests' / (assembly.name + '.manifest')
    compiler = Path(build['configuration']['toolchain']) / 'llvm19/bin'

    def identity(path):
        return dict(path=str(path), bytes=path.stat().st_size, sha256=sha(path))

    own = [exe, HERE / 'scene.hlsl', HERE.parent / 'spec/3d/assets.json']
    assembly_files = [assembly / 'msvcr90.dll', assembly / 'msvcp90.dll', assembly / 'msvcm90.dll', manifest]
    loaded_non_os = [identity(p) for p in crt]
    full_crt = [identity(p) for p in assembly_files]
    own_files = [identity(p) for p in own]
    return dict(new_dependencies_beyond_existing_cpp_spike=0,
        build_components=[dict(name='LLVM clang-cl/lld-link', version='19.1.7',
                               executables=[identity(compiler / name) for name in ('clang-cl.exe','lld-link.exe')]),
                          dict(name='Windows SDK', version='7.0', path=build['configuration']['toolchain']+'/sdk7.0'),
                          dict(name='VC9 headers/libraries and runtime', runtime_version='9.0.30729.9635'),
                          dict(name='Python standard library build/verification tools', version=sys.version)],
        build_component_count=4, linked_libraries=build['configuration']['libs'],
        runtime_non_os_module_count=len(crt), runtime_non_os_modules=loaded_non_os,
        platform_gpu_driver_modules=[dict(path=str(p),bytes=p.stat().st_size) for p in modules if p.name.lower().startswith('nv')],
        system_shader_compiler=identity(Path(run['renderer']['shader_compiler'])),
        loaded_module_names=[p.name for p in modules],
        own_deployable_files=own_files, own_deployable_bytes=sum(p['bytes'] for p in own_files),
        required_loaded_non_os_dll_bytes=sum(p['bytes'] for p in loaded_non_os),
        full_vc90_assembly_files=full_crt, full_vc90_assembly_bytes=sum(p['bytes'] for p in full_crt),
        total_with_full_vc90_assembly_bytes=sum(p['bytes'] for p in own_files+full_crt),
        packaging='Byte accounting, not an installer: installed VC90 assembly prerequisite. Full assembly includes unused managed CRT DLL. OS/GPU driver and owner game data excluded; metadata manifest contains hashes, no assets.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT / 'accounting')
    parser.add_argument('--code-only', action='store_true')
    parser.add_argument('--scene-run', type=Path, default=OUT / 'final-scene/small-p2/run.json')
    args = parser.parse_args()
    out = owned(args.out)
    out.mkdir(parents=True, exist_ok=True)
    check_profile()
    report = dict(code=code_count(), build_runs=[], timing_campaign='NOT RUN; S1d',
                  downloads=[], configuration='Release /O2 /MD; no fast math, no LTO, no debug symbols; jobs=1',
                  timing_scope='Unpaired builds on concurrent-session machine. Includes mandatory gate queries/waits; empty outputs, warm OS file cache possible.')
    if args.code_only:
        write(out / 'accounting.json', report)
        return
    if any((out / f'cold-{i}').exists() for i in range(3)):
        raise ValueError('cold outputs must be new empty owned directories; use a fresh --out')

    def build(kind, index, directory):
        started = time.perf_counter()
        started_wall = time.time()
        command = [sys.executable, str(HERE / 'build.py'), '--out', str(directory)]
        with (out / f'{kind}-{index}.log').open('w', encoding='utf-8') as log:
            result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        elapsed = time.perf_counter()-started
        details = json.loads((directory / 'build.json').read_text()) if (directory / 'build.json').exists() else {}
        record = dict(kind=kind, index=index, command=command, launcher_seconds=elapsed,
                      exit=result.returncode, build=details)
        record['compiler_linker_seconds'] = sum(c['seconds'] for c in details.get('commands', []))
        gates = [json.loads(row) for row in (OUT / 'memory-gates.jsonl').read_text().splitlines()]
        record['gate_wait_decisions'] = sum(g['wait_seconds'] > 0 for g in gates if g['time'] >= started_wall)
        report['build_runs'].append(record)
        write(out / 'accounting.json', report)
        if result.returncode or not details.get('completed'):
            raise RuntimeError(f'{kind}-{index} failed; see {out}')
        if kind == 'warm-noop':
            assert details['commands'] == [], 'no-op unexpectedly rebuilt a unit'
        print(kind, index, f'{elapsed:.3f}s', flush=True)

    for i in range(3):
        build('cold', i, out / f'cold-{i}')
    directory = out / 'cold-2'
    for i in range(5):
        build('warm-noop', i, directory)
    source = HERE / 'scene.cpp'
    before = source.stat()
    original_hash = sha(source)
    try:
        for i in range(5):
            os.utime(source, None)
            build('warm-incremental', i, directory)
            commands = [v['name'] for v in report['build_runs'][-1]['build']['commands']]
            if commands != ['scene', 'link']:
                raise ValueError('unexpected incremental rebuild units: ' + str(commands))
    finally:
        os.utime(source, ns=(before.st_atime_ns, before.st_mtime_ns))
        assert sha(source) == original_hash
    report['incremental_source'] = dict(file=str(source.relative_to(ROOT)), sha256=original_hash, timestamp_restored=True)
    report['summary'] = {}
    for kind in ('cold', 'warm-noop', 'warm-incremental'):
        values = [r['launcher_seconds'] for r in report['build_runs'] if r['kind']==kind]
        report['summary'][kind] = dict(seconds=values, median=statistics.median(values), min=min(values), max=max(values))
    exe = directory / 's1.exe'
    report['binary'] = dict(path=str(exe.relative_to(ROOT)), bytes=exe.stat().st_size, sha256=sha(exe), debug_symbol_bytes=0,
                            generated_manifest_bytes=(directory / 's1.manifest').stat().st_size,
                            generated_manifest_nonblank_lines=lines(directory / 's1.manifest'))
    report['dependencies'] = dependencies(exe, report['build_runs'][-1]['build'], args.scene_run)
    report['code'] = code_count()
    write(out / 'accounting.json', report)


if __name__ == '__main__':
    main()
