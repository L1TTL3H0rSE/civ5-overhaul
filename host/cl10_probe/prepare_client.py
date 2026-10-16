"""Prepare ignored inputs for the unchanged C5d driver, using the CL10 bundle."""
import json
import os
from pathlib import Path
import shutil
import sys
from common import ROOT, STORAGE, WORK, BUNDLE, cl3, configure, disk_wait


def main(client_root=None):
    configure()
    client_root=client_root or ROOT
    out=client_root/'client/out';assert STORAGE in out.resolve().parents
    os.environ.update(CIV5_CLIENT_DISK_POLICY='C4p-E',CIV5_CLIENT_RUNS_ROOT=str(STORAGE/'client-runs'))
    sys.path.insert(0,str(client_root/'client/tools'))
    import c4b_profile,c4i_profile
    from asset_inventory import Corpus,GAME,MODS,parse_xml
    from c3c_profile import ini,options_from_ini
    import fpk_probe
    receipts=[]
    def copy(source,target):
        before=cl3.info(source)
        if target.exists() and source.parent==BUNDLE and cl3.info(target)['sha256']!=before['sha256']:
            disk_wait('refresh private client bundle '+source.name,WORK/'disk-gates.jsonl')
            old=cl3.info(target);archive=STORAGE/'client-deploy-history'/old['sha256']/target.name
            archive.parent.mkdir(parents=True,exist_ok=True)
            if not archive.exists():shutil.copy2(target,archive)
            assert cl3.info(archive)['sha256']==old['sha256'];shutil.copy2(source,target)
        if target.exists():assert cl3.info(target)['sha256']==before['sha256'],target
        else:
            if before['bytes']>=1024*1024:disk_wait('client input '+source.name,WORK/'disk-gates.jsonl')
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
        assert cl3.info(source)==before and cl3.info(target)['sha256']==before['sha256']
        receipts.append(dict(source_before=before,source_after=cl3.info(source),copy=cl3.info(target)))
    base=ROOT.with_name('civ5')/'client/out'
    for folder in ('data','userdata'):
        for source in (base/folder).rglob('*'):
            if source.is_file():copy(source,out/source.relative_to(base))
    profile=json.loads((base/'c3c-profile.json').read_text())
    def relocate(value):
        if isinstance(value,str):return value.replace(str(base),str(out.resolve())).replace(base.as_posix(),out.resolve().as_posix())
        if isinstance(value,list):return [relocate(v) for v in value]
        if isinstance(value,dict):return {k:relocate(v) for k,v in value.items()}
        return value
    c4b_profile.write(out/'c3c-profile.json',relocate(profile))
    def deploy():
        core=out/'core';core.mkdir(exist_ok=True)
        for name in ('civ5core64.dll','civ5core64.lib','CvGameCore_Expansion2.dll','r1_lua.dll','r1_lua.lib',
            'r1_sqlite.dll','zlib1.dll','host-amd64.manifest'):
            copy(BUNDLE/name,core/name)
        for name in ('modded.db','localization.db'):
            copy(WORK/'inputs'/name,core/name)
        save=ROOT/'host/work/cl3'/cl3.SAVE;copy(save,core/save.name)
        cl3.write(core/'probe-mods.json',cl3.registry(save))
        c4b_profile.write(out/'m2-deployment.json',receipts)
        return core
    disk_wait('unchanged client profile preparation',WORK/'disk-gates.jsonl')
    c4b_profile.deploy=deploy
    c4b_profile.freeze()
    from client_vfs import prepare
    prepare()
    profile=json.loads((out/'m2-profile.json').read_text())
    corpus=Corpus(dict(game=GAME,mods=MODS,user=MODS.parent))
    user=ini(corpus,MODS.parent/'UserSettings.ini');graphics=ini(corpus,MODS.parent/'GraphicsSettingsDX11.ini')
    current=options_from_ini(user,graphics)
    for name in ('ResourceOn','ShowTradeOn','GridOn','YieldOn','HideTouchHelp'):
        assert user['GameSettings'][name] in ('0','1');current['Get'+name]=bool(int(user['GameSettings'][name]))
    current['GetResolution']=profile['provider_state']['committed_options']['GetResolution']
    profile['provider_state']['current_options']=current
    profile['provenance']['cl10_current_options']='whitelisted persisted DATA; initialized client values, not measured native state'
    # Seven source identities are independent of the repaired CL9 gameplay DB.
    import subprocess,hashlib
    contract=json.loads(subprocess.check_output(['git','show','0f3ae4b:client/spec/art-registries.json'],cwd=ROOT))
    files=[];identities=[]
    for row in contract['wonder_files']:
        key=row['path']
        if '!' in key:
            package,entry=key.split('!',1);path=GAME/package.removeprefix('game/');corpus.record(path)
            entries=[e for e in fpk_probe.inspect(path)['entries'] if e['name']==entry];assert len(entries)==1
            data=fpk_probe.payload(path,entries[0])
        else:data=corpus.read(GAME/key.removeprefix('game/'))
        assert hashlib.sha256(data).hexdigest()==row['sha256']
        records=[]
        for element in parse_xml(data).iter('WonderArtInfo'):
            records.append(dict(Type=element.findtext('Type'),WonderArtStates=[dict(fScale=s.findtext('fScale'),Granny=s.findtext('Granny')) for s in element.iter('WonderArtState')]))
        assert len(records)==row['rows'];files.append(records)
        identities.append(dict(path=key,bytes=len(data),sha256=row['sha256'],records=len(records)))
    assert not (MODS.parent/'UnitVisConfig.ini').exists()
    profile['c4p_wonder_data']=dict(files=identities,rows=files,loader=cl3.info(Path(__file__)),
        scope='same seven qualified raw XML sources, loaded with the repaired CL9 database; client constructs registries')
    def pending_copy_paths(value):
        if isinstance(value,str):return value.replace(str(out.resolve()),str(out)).replace(out.resolve().as_posix(),out.as_posix())
        if isinstance(value,list):return [pending_copy_paths(v) for v in value]
        if isinstance(value,dict):return {k:pending_copy_paths(v) for k,v in value.items()}
        return value
    # The unchanged M2 driver collects and relocates lexical client/out inputs.
    # Its returned runtime profile is physical; M1 uses its separate physical profile.
    profile=pending_copy_paths(profile)
    corpus.check_unchanged();c4b_profile.write(out/'m2-profile.json',profile)
    cl3.write(WORK/'client-preparation.json',dict(status='PASS',copies=receipts,original_profile=cl3.info(base/'c3c-profile.json'),
        profile=cl3.info(out/'m2-profile.json'),owner_reads=corpus.reads,wonder_files=identities))
    print('PASS unchanged client inputs',out.resolve())


if __name__=='__main__':main()
