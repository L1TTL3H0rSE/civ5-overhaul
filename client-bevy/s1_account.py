"""Reproducible deterministic S1 accounting; never starts the paired campaign."""
import argparse
import json
import os
import shutil
from pathlib import Path
import statistics
import subprocess
import sys
import tomllib

from s1_vectors import HERE, ROOT, OUT, save, sha
import s1_build

AREAS = {'import/container': ['s1/codec.rs', 's1/granny.rs'],
         'mesh/skeleton/animation': ['s1/model.rs'],
         'terrain': ['s1/terrain.rs', 's1/scene_data.rs'],
         'material/shader': ['s1/scene.wesl', 's1/preview.wesl'],
         'renderer/platform': ['s1/main.rs', 's1/scene.rs'],
         'diagnostics/vector/build': ['s1/vectors.rs', 's1_vectors.py', 's1_build.py', 's1_account.py', 's1_audit.py', 's1_bv1.py', 'test_s1.py']}


def accounting():
    pin = json.loads((HERE/'s1-profile.json').read_text())
    baseline = tomllib.loads(subprocess.check_output(['git', 'show', pin['launch_commit']+':client-bevy/Cargo.lock'], cwd=ROOT).decode())
    current = tomllib.loads((HERE/'Cargo.lock').read_text())
    old = {(p['name'], p['version']):p for p in baseline['package']}
    new = {(p['name'], p['version']):p for p in current['package']}
    assert all(new[k].get('checksum')==p.get('checksum') for k,p in old.items() if k in new)
    removed = [old[k] for k in old.keys()-new.keys()]
    added = [new[k] for k in new.keys()-old.keys()]
    counts = {area:{name:sum(bool(line.strip()) for line in (HERE/name).read_text(encoding='utf-8').splitlines())
                    for name in names if (HERE/name).exists()} for area,names in AREAS.items()}
    archives = []
    checksums = {f"{p['name']}-{p['version']}":p['checksum'] for p in new.values() if 'checksum' in p}
    for path in sorted((HERE/'.cargo-home/registry/cache').glob('*/*.crate')):
        digest = sha(path)
        assert checksums[path.stem]==digest
        archives.append(dict(name=path.name, bytes=path.stat().st_size, sha256=digest))
    result = dict(lock=dict(sha256=sha(HERE/'Cargo.lock'), original_sha256=pin['bv1_lock_sha256'],
                           packages=len(new), added=sorted(added,key=lambda p:(p['name'],p['version'])), removed=removed),
                  source_lines=counts, new_source_total=sum(sum(files.values()) for files in counts.values()),
                  reused_files={name:sum(bool(line.strip()) for line in (HERE/name).read_text(encoding='utf-8').splitlines()) for name in ('src/assets.rs','build.rs','build.py','measure.py')},
                  reuse_scope='Whole modules counted: native assets.rs and build.rs; Python uses environment/memory from build.py and windows from measure.py. Only reachable native code survives the release link.',
                  source_count_scope='File categories; renderer/platform includes material and GPU-skin bridges plus render diagnostics. Declarative spec data, generated and third-party code excluded.',
                  feature_delta=json.loads((OUT/'feature-delta.json').read_text()) if (OUT/'feature-delta.json').exists() else None,
                  archives=archives, archive_bytes=sum(p['bytes'] for p in archives),
                  timing_campaign='NOT RUN: separate paired task S1d')
    native = sum(n for files in counts.values() for name,n in files.items() if Path(name).suffix in ('.rs','.wesl'))
    reused = result['reused_files']
    result['whole_target_lines'] = dict(new_native_and_shader=native, new_tools=result['new_source_total']-native,
                                      reused_native_and_build=reused['src/assets.rs']+reused['build.rs'],
                                      reused_tools=reused['build.py']+reused['measure.py'],
                                      total=result['new_source_total']+sum(reused.values()))
    result['reused_changes'] = subprocess.check_output(['git','diff',pin['launch_commit'],'--numstat','--',
                                                        *['client-bevy/'+name for name in reused]],cwd=ROOT,text=True)
    assert not result['reused_changes'], 'Reused BV1 modules changed; account for their diff explicitly'
    measurement = OUT/'build-measurement.json'
    series = json.loads(measurement.read_text(encoding='utf-8')) if measurement.exists() else None
    target = Path(series['runs'][-1]['environment']['CARGO_TARGET_DIR']) if series else HERE/'target'
    assert target.resolve().is_relative_to(HERE.resolve())
    if not (target/'release/civ5-s1.exe').exists():
        target = HERE/'target'
    generated = []
    for path in sorted((target/'release/build').glob('*/out/**/*')):
        if path.is_file() and path.suffix in ('.rs','.wesl','.wgsl','.h','.c','.cpp','.rc'):
            generated.append(dict(path=str(path.relative_to(ROOT)), bytes=path.stat().st_size, sha256=sha(path),
                                  nonblank_lines=sum(bool(line.strip()) for line in path.read_text(encoding='utf-8').splitlines()),
                                  owner='our resource build' if path.name=='manifest.rc' else 'dependency build output'))
    result['generated_source_artifacts'] = dict(files=generated, bytes=sum(p['bytes'] for p in generated),
                                               nonblank_lines=sum(p['nonblank_lines'] for p in generated),
                                               scope='Materialized source files under build-script out directories, including generated/copied dependency text. Macro expansions and runtime shader translations are not materialized/countable here; not included in own lines.')
    if series:
        units = {}
        for row in series['runs']:
            label = row['label']
            units[label] = [line.strip().removeprefix('Compiling ') for line in (OUT/f'{label}.log').read_text(encoding='utf-8').splitlines() if line.strip().startswith('Compiling ')]
            if label.startswith('warm-'):
                assert not units[label], 'A reported no-op rebuilt code'
            if label.startswith('incremental-'):
                assert len(units[label])==1 and units[label][0].startswith('civ5-client-bevy v0.1.0 '), 'Increment rebuilt an unexpected unit'
        result['rebuilt_units_by_run'] = units
    save(OUT/'accounting.json',result)
    return result


def builds():
    """3 empty artifact directories, 5 no-op and 5 timestamp-only increments."""
    directory=OUT/'build-measurement'
    directory.mkdir(parents=True,exist_ok=True)
    assert directory.resolve().is_relative_to(HERE.resolve()/'out'/'s1')
    command=[sys.executable,str(HERE/'s1_build.py'),'build','--bin','civ5-s1']
    rows=[]
    for i in range(3):
        target=directory/f'cold-{i+1}'
        if target.exists():
            raise RuntimeError(f'Cold target already exists: {target}; retained, never deleted')
        label=f'cold-{i+1}'
        subprocess.run(command+['--target',str(target),'--label',label],check=True)
        rows.append(json.loads((OUT/f'{label}.json').read_text()))
        if i<2:
            # Keep outputs/hashes; release owned disposable artifacts so three cold builds fit the disk.
            retained=directory/f'{label}-artifacts'
            retained.mkdir()
            for path in (target/'release').glob('*.exe'):
                shutil.copyfile(path,retained/path.name)
            resolved=target.resolve()
            assert resolved.is_relative_to(directory.resolve()) and resolved.name==f'cold-{i+1}'
            shutil.rmtree(resolved)
    for i in range(5):
        label=f'warm-{i+1}'
        subprocess.run(command+['--target',str(target),'--label',label],check=True)
        rows.append(json.loads((OUT/f'{label}.json').read_text()))
    source=HERE/'s1/scene.rs'
    stat=source.stat(); original=sha(source)
    try:
        for i in range(5):
            os.utime(source,None)
            label=f'incremental-{i+1}'
            subprocess.run(command+['--target',str(target),'--label',label],check=True)
            rows.append(json.loads((OUT/f'{label}.json').read_text()))
            assert sha(source)==original
    finally:
        os.utime(source,ns=(stat.st_atime_ns,stat.st_mtime_ns))
    result=dict(runs=rows, incremental_source=str(source.relative_to(ROOT)), incremental_source_sha256=original,
                groups={kind:dict(median=statistics.median(values),minimum=min(values),maximum=max(values))
                        for kind in ('cold','warm','incremental')
                        if (values:=[r['seconds'] for r in rows if r['label'].startswith(kind+'-')])},
                cache='Sources and packages already present; empty owned target directories; OS file cache not cleared.',
                interference='NOT VALID — interference for performance ranking; deterministic build procedure retained.')
    save(OUT/'build-measurement.json',result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--builds',action='store_true')
    args=parser.parse_args()
    if args.builds:
        builds()
    data=accounting()
    print(json.dumps({k:v for k,v in data.items() if k!='archives'},indent=2))
