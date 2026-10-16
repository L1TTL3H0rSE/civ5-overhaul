"""Copied profile -> actual native Tutorial service -> unmodified TutorialEngine."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from common import ROOT, WORK, BUNDLE, cl3, configure, memory_gate, gate
from host.cl5_probe.interactive import Core
from stand.save_registry import registry

GAME = Path("Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V")
SOURCE = GAME/'Assets/Tutorial/lua/TutorialEngine.lua'
VECTOR = GAME/'Assets/Gameplay/Lua/FLuaVector.lua'


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--name',required=True)
    args=parser.parse_args(); configure()
    memory_gate.disk_wait('CL9 tutorial preparation',WORK/'disk-gates.jsonl')
    out=WORK/args.name; out.mkdir()
    settings=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/UserSettings.ini"
    before=[cl3.info(p) for p in (settings,SOURCE,VECTOR,WORK/'inputs'/cl3.SAVE)]
    copied=out/'UserSettings.ini';shutil.copy2(settings,copied)
    shutil.copy2(SOURCE,out/'TutorialEngine.lua');shutil.copy2(VECTOR,out/'FLuaVector.lua')
    save=WORK/'inputs'/cl3.SAVE;mods=out/'mods.json';cl3.write(mods,registry(save))
    assert cl3.info(copied)['sha256']==before[0]['sha256']
    report=dict(status='RUNNING',inputs=before,setting_source='UserSettings.ini [TutorialSettings] TutorialLevel',refusals=[])
    core=Core(BUNDLE,out)
    cl3.signature(core.dll,'civ5core_set_tutorial_settings',c.c_int,[c.c_uint64,c.c_char_p])
    original_load=core.dll.civ5core_load_save
    def configured_load(handle,path):
        for label,content in [('missing','[TutorialSettings]\n'),('fraction','[TutorialSettings]\nTutorialLevel=0.5\n'),
            ('duplicate','[TutorialSettings]\nTutorialLevel=0\nTutorialLevel=1\n'),
            ('overflow','[TutorialSettings]\nTutorialLevel=2147483648\n')]:
            invalid=out/(label+'.ini');invalid.write_text(content)
            assert core.dll.civ5core_set_tutorial_settings(handle,cl3.encoded(invalid))==0
            report['refusals'].append(dict(kind=label,error=core.dll.civ5core_last_error().decode()))
        core.checked(core.dll.civ5core_set_tutorial_settings(handle,cl3.encoded(copied)))
        assert core.dll.civ5core_set_tutorial_settings(handle,cl3.encoded(copied))==0
        report['refusals'].append(dict(kind='repeat',error=core.dll.civ5core_last_error().decode()))
        return original_load(handle,path)
    core.dll.civ5core_load_save=configured_load
    try:
        cl3.WORK=WORK/'snapshot-04'
        report['load']=core.open(out/'core',save,mods)
        assert core.dll.civ5core_set_tutorial_settings(core.handle,cl3.encoded(copied))==0
        report['refusals'].append(dict(kind='after-load',error=core.dll.civ5core_last_error().decode()))
        # A recording client event bus stores the real source subscriptions, without firing unrequested tutorial UI.
        source='''local subscriptions={}
          local function event(name) return {Add=function(f) assert(type(f)=='function'); subscriptions[#subscriptions+1]=name end} end
          Events={SequenceGameInitComplete=event('SequenceGameInitComplete')}
          LuaEvents={TryQueueTutorial=event('TryQueueTutorial'),TryDismissTutorial=event('TryDismissTutorial')}
          include=function(name) assert(name=='FLuaVector'); return dofile(%s) end
          dofile(%s)
          assert(select('#',Game.GetTutorialLevel())==1)
          return {level=Game.GetTutorialLevel(),static=Game.IsStaticTutorialActive(),
            multiplayer=Game.IsGameMultiPlayer(),hotseat=Game.IsHotSeat(),
            no_tutorial=Game.IsOption('GAMEOPTION_NO_TUTORIAL'),enabled=TutorialSystemEverEnabled(),
            subscriptions=subscriptions}
        '''%(json.dumps(str(out/'FLuaVector.lua')),json.dumps(str(out/'TutorialEngine.lua')))
        report['original_lua']=core.execute(source,1)[0]
        assert report['original_lua']['level']==0
        core.close()
        directory=out/'host';cl3.copy_databases(directory)
        command=[str(BUNDLE/'civ5host64.exe'),'--mode','load','--out',str(directory),'--game',str(BUNDLE),
            '--db',str(directory/'gameplay.db'),'--text',str(directory/'localization.db'),'--save',str(save),
            '--mods',str(mods),'--session','stdio','--command','none','--diagnostics','full',
            '--observe-players','0','--observation-version','2','--tutorial-settings-copy',str(copied)]
        gate('CL9 tutorial standalone load')
        start=time.perf_counter()
        with (directory/'host.log').open('wb') as log:
            child=subprocess.Popen(command,cwd=directory,env=os.environ,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log)
            ready=json.loads(child.stdout.readline()); assert ready['status']=='ready',ready
            child.stdin.write(b'tutorial_level\n');child.stdin.flush()
            native=json.loads(child.stdout.readline());assert native==dict(available=True,level=0),native
            memory_gate.disk_wait('CL9 tutorial standalone close snapshots',WORK/'disk-gates.jsonl')
            child.stdin.write(b'1 1 close\n');child.stdin.flush()
            closed=json.loads(child.stdout.readline());assert closed['status']=='closed',closed
            assert child.wait()==0
        report['standalone']=dict(status='PASS',result=native,seconds=time.perf_counter()-start)
        report['inputs_after']=[cl3.info(p['path']) for p in before];assert report['inputs_after']==before
        assert cl3.info(copied)['sha256']==before[0]['sha256']
        report['binaries']=[cl3.info(BUNDLE/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
        report['status']='PASS'
    finally:
        core.close()
        if report['status']=='RUNNING':report['status']='FAIL'
        cl3.write(out/'run.json',report)
    print(json.dumps(report))


if __name__=='__main__':main()
