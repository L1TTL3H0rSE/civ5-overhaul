"""Nonzero native projection scenario; private inputs and generated probe, unchanged production host."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import build
from check_r5_native import compare
from stand.bench import run_episode as bench


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    base=args.base.resolve();out=args.out.resolve();binary=out/'bin';binary.mkdir(parents=True)
    source=(ROOT/'host/host.cpp').read_text()
    source=source.replace('#include "observation.h"','static bool r5ReadGetters(ICvGameContext1*, lua_State*, Database::Connection*, const char*);\n#include "observation.h"')
    source=source.replace('return writePlayerObservations(ctx, g_snapshotLua, g_snapshotDb, name);','return writePlayerObservations(ctx, g_snapshotLua, g_snapshotDb, name) && r5ReadGetters(ctx, g_snapshotLua, g_snapshotDb, name);')
    source=source.replace('#include "session.h"','#include "session.h"\n#include "r5_getter_probe.h"\n#include "r6_details_probe.h"')
    marker='    if (go && !actions.empty()) go = runActions(ctx, engine, actions, err);';assert source.count(marker)==1
    source=source.replace(marker,marker+'\n    if (go) go = stageEnd(r6DetailsScenario(ctx, engine, err), err);')
    (binary/'probe.cpp').write_text(source)
    for path in base.glob('*.dll'):shutil.copyfile(path,binary/path.name)
    recipe=json.loads((base/'build.json').read_text());compile=next(c['argv'] for c in recipe['commands'] if c['name']=='host')
    linked_base=Path(next(a[3:] for a in compile if a.startswith('/Fo'))).parent
    compile=[str(binary/'probe.cpp') if a.endswith('host.cpp') else '/Fo'+str(binary/'host.obj') if a.startswith('/Fo') else a for a in compile]
    env=dict(os.environ,INCLUDE=build.SDK+'/Include;'+build.VC+'/include',CIV5_R1_JOURNAL_SUMMARY='2')
    with (binary/'compile.log').open('wb') as log:subprocess.run(compile,env=env,stdout=log,stderr=log,check=True)
    rsp=(base/'civ5host64.rsp').read_text()
    assert rsp.count(str(linked_base/'host.obj'))==1 and rsp.count(str(linked_base/'civ5host64.exe'))==1
    rsp=rsp.replace(str(linked_base/'host.obj'),str(binary/'host.obj')).replace(str(linked_base/'civ5host64.exe'),str(binary/'civ5host64.exe'))
    (binary/'probe.rsp').write_text(rsp)
    link=[next(c['argv'][0] for c in recipe['commands'] if c['name']=='civ5host64-link-final'),'@'+str(binary/'probe.rsp'),str(base/'civ5host64-abort.obj')]
    with (binary/'link.log').open('wb') as log:subprocess.run(link,stdout=log,stderr=log,check=True)
    directory=out/'run';directory.mkdir()
    for a,b in [('modded.db','gameplay.db'),('localization.db','localization.db')]:bench.stand.sqlite_copy(str(ROOT/'host/work'/a),str(directory/b))
    shutil.copyfile(ROOT/'host/fixtures/tiny_map.lua',directory/'map.lua')
    (directory/'actions.txt').write_text('1 0 human_active 0 1001 found -1 -1 -\n')
    cmd=[str(binary/'civ5host64.exe'),'--dll',str(binary/'CvGameCore_Expansion2.dll'),'--game',str(binary),'--out',str(directory),
         '--db',str(directory/'gameplay.db'),'--text',str(directory/'localization.db'),'--mode','new','--map',str(directory/'map.lua'),
         '--actions',str(directory/'actions.txt'),'--command','none','--observe-players','0,1','--observation-version','2','--intro-greeting','close']
    with (directory/'host.log').open('wb') as log:child=subprocess.run(cmd,cwd=directory,stdout=log,stderr=log,env=env)
    assert child.returncode==0,directory
    result=compare(directory);samples=result['samples'];assert samples['economy/unhappiness']['value']>0
    rates=[r for k,r in samples.items() if k.startswith('cities/yields/')];assert len(rates)==17
    assert all(r['value']>0 for r in rates),rates
    result.update(compile=compile,link=link,command=cmd,setup=json.loads((directory/'r6-scenario.json').read_text()),
                  scope='Controlled native city/player scenario, not an ordinary B1 trajectory; no output values or caches assigned.')
    (out/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
