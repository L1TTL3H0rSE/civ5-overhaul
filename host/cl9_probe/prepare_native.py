"""Stage the one CL9 native patch on a private source copy; preserve old objects."""
import argparse
from copy import deepcopy
from pathlib import Path
import shutil
import subprocess
from common import ROOT, WORK, BUNDLE, cl3, configure, memory_gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    args = parser.parse_args(); configure()
    memory_gate.disk_wait('CL9 native source staging', WORK/'disk-gates.jsonl')
    out = WORK/args.name; out.mkdir()
    recipe = cl3.read(BUNDLE/'build.json')
    source = Path(recipe['vp'])/'CvGameCoreDLL_Expansion2/CvCity.cpp'
    before = cl3.info(source)
    target = out/'CvGameCoreDLL_Expansion2/CvCity.cpp'
    target.parent.mkdir(); shutil.copy2(source, target)
    patch = ROOT/'host/vp_cl9_choice_read_cache.patch'
    subprocess.run(['git', 'init', '-q', str(out)], check=True)
    subprocess.run(['git', '-C', str(out), 'apply', '--check', str(patch)], check=True)
    subprocess.run(['git', '-C', str(out), 'apply', str(patch)], check=True)
    assert before == cl3.info(source)
    shutil.copy2(BUNDLE/'build.json', out/'build-before.json')
    shutil.copy2(BUNDLE/'vp-CvCity.obj', out/'vp-CvCity-before.obj')
    row = deepcopy(next(r for r in recipe['commands'] if r['name']=='cl4_native'))
    row['name'] = 'cl9_city'; row.pop('exit', None)
    row['argv'] = [str(target) if a.endswith('lua_bridge_native.cpp') else
                   '/Fo'+str(BUNDLE/'vp-CvCity.obj') if a.startswith('/Fo') else a
                   for a in row['argv']]
    recipe['commands'] = [r for r in recipe['commands'] if r['name']!='cl9_city']+[row]
    recipe['cl9_native_patch'] = dict(source_before=before, patch=cl3.info(patch),
                                    patched_source=cl3.info(target))
    cl3.write(BUNDLE/'build.json', recipe)
    cl3.write(out/'run.json', dict(status='STAGED', **recipe['cl9_native_patch']))
    print('STAGED; compiler/link and runtime checks remain NOT RUN')


if __name__ == '__main__': main()
