"""Prepare CL13 inputs for the unchanged client; no private-save root outside CL13."""
import json
import os
from pathlib import Path
import subprocess
import sys
from common import ROOT, STORAGE, WORK, BUNDLE, cl3, configure, copy
from client import RUNTIME


def main():
    configure();out=RUNTIME/'client/out';source=Path('E:/civ5-cl10-20261016/client-runtime/client/out')
    receipts=[];profile=cl3.read(source/'m2-profile.json')
    for folder in ('data','userdata','core/userdata'):
        for path in sorted((source/folder).glob('*.db')):copy(path,out/folder/path.name,receipts)
    names=('civ5core64.dll','civ5core64.lib','CvGameCore_Expansion2.dll','r1_lua.dll','r1_lua.lib',
           'r1_sqlite.dll','zlib1.dll','host-amd64.manifest')
    for name in names:copy(BUNDLE/name,out/'core'/name,receipts)
    for key in ('database','localization','registry_identity'):
        row=profile['core'][key];path=source/'core'/Path(row['path']).name
        assert cl3.info(path)['sha256']==row['sha256'];copy(path,out/'core'/path.name,receipts)
    for key in ('persisted_input','session'):
        row=profile['m2_mod_registry'][key];path=source/'core'/Path(row['path']).name
        assert cl3.info(path)['sha256']==row['sha256'];copy(path,out/'core'/path.name,receipts)
    copy(WORK/'inputs'/cl3.SAVE,out/'core'/cl3.SAVE,receipts)
    settings=ROOT/'host/work/historical/r12/tutorial-02/UserSettings.ini'
    copy(settings,out/'core'/settings.name,receipts)
    copy(source/'m2-source-freeze.json',out/'m2-source-freeze.json',receipts)
    old=Path('C:/Dev/_Personal/_Mods/civ5-cl10/client/out')
    def relocate(value):
        if isinstance(value,str):
            for before in (old,source):
                value=value.replace(str(before),str(out)).replace(before.as_posix(),out.as_posix())
            return value
        if isinstance(value,list):return [relocate(v) for v in value]
        if isinstance(value,dict):return {k:relocate(v) for k,v in value.items()}
        return value
    for name in ('c3c-profile.json','m2-profile.json'):
        item=relocate(cl3.read(source/name))
        if 'core' in item:
            assert 'private_saves' not in item,'historical profile unexpectedly enables another task save root'
            item['core']['abi']='CL13; unchanged worktree client on private inputs'
            item['core']['bundle_files']={n:cl3.info(out/'core'/n) for n in names}
            item['core']['tutorial_settings']=cl3.info(out/'core'/settings.name)
        cl3.write(out/name,item)
    item['sv']=True;item['sv_assets']=str(RUNTIME/'client/spec/sv-assets.json');cl3.write(out/'sv-profile.json',item)
    camera=cl3.read(ROOT/'stand/evidence/c4t-m2.json')['strategic_capture']['camera']
    for name in ('sv-camera.json','sv-c4f-camera.json'):cl3.write(out/name,camera)
    cl3.write(out/'m2-deployment.json',receipts)
    cl3.write(WORK/'client-preparation.json',dict(status='PASS',copies=receipts,
        profile_source=cl3.info(source/'m2-profile.json'),
        private_saves='Not configured: unchanged client hardcodes C7d/C5g roots outside authorized CL13 storage'))
    env=dict(os.environ,CIV5_CLIENT_DISK_POLICY='C4p-E',CIV5_CLIENT_RUNS_ROOT=str(STORAGE/'client-runs'))
    for extra in ([],['--mongol-tail']):
        subprocess.run([sys.executable,'-B','client/tools/c4p_paks.py',*extra],cwd=RUNTIME,env=env,check=True)


if __name__=='__main__':main()
