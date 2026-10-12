"""Loaded engine registry versus the owner's nine-mod catalogue; do not invent VFS winners."""
import argparse
from collections import defaultdict
import ctypes as c
import json
import os
from pathlib import Path
import sqlite3
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core,turn


def catalogue():
    profile=cl3.read(ROOT/'client/spec/m2-source-profile.json')
    base=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS"
    rows=[]; candidates=defaultdict(list)
    for mod in profile['mods']:
        path=base/Path(mod['path']).relative_to('mods'); descriptor=cl3.info(path)
        assert descriptor['sha256']==mod['sha256']
        xml=ET.parse(path).getroot(); assert xml.attrib['id'].lower()==mod['id'] and int(xml.attrib['version'])==mod['version']
        entries=[]
        for entry in xml.findall('EntryPoints/EntryPoint'):
            filename=entry.attrib['file']; source=path.parent/filename
            entries.append(dict(type=entry.attrib['type'],file=filename,name=entry.findtext('Name'),description=entry.findtext('Description'),
                source=cl3.info(source) if source.is_file() else None))
        for file in xml.findall('Files/File'):
            if file.attrib.get('import')=='1' and Path(file.text).suffix.lower()=='.lua':
                source=path.parent/file.text
                candidates[Path(file.text).stem.lower()].append(dict(mod=mod['id'],path=file.text,source=cl3.info(source) if source.is_file() else None))
        rows.append(dict(id=mod['id'],version=mod['version'],descriptor=descriptor,entries_in_descriptor_order=entries,
            relationships={k:[dict(kind=e.tag,**e.attrib) for e in xml.findall(k+'/*')] for k in ('Dependencies','References','Blocks')}))
    cache=base.parent/'cache/Civ5ModsDatabase.db'; before=cl3.info(cache)
    with sqlite3.connect(cache.as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        mods=[dict(r) for r in db.execute('SELECT RowID,ModID,Version,Enabled,Activated FROM Mods ORDER BY RowID')]
        active_entries=[dict(r) for r in db.execute('SELECT e.rowid,e.* FROM ModEntryPoints e JOIN Mods m ON m.ModID=e.ModID AND m.Version=e.Version WHERE m.Activated=1 ORDER BY e.rowid')]
    assert cl3.info(cache)==before
    return dict(catalogue=rows,persisted_cache=before,persisted_mods=mods,persisted_activated_entries=active_entries,
        include_candidates=dict(candidates),include_winners=None,
        missing_loader=not any(k=='vpui_loader' for k in candidates),
        limit='Descriptor order and persisted cache rows are not loaded-session Activated ModFiles order or include winners.')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl6')
    args=parser.parse_args();out=args.out.resolve()
    assert (ROOT/'host/work/cl6').resolve() in out.parents and not out.exists()
    out.mkdir();os.environ.update(cl3.ENVIRONMENT,CIV5_CL6_ROOT='D:/civ5-cl6-20261011',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save=(cl3.WORK/cl3.SAVE).resolve();mods=out/'mods.json'; supplied=cl3.registry(save);cl3.write(mods,supplied)
    report=dict(status='RUNNING',input=cl3.info(save),core=dict(commands=[],pending_dialogs=[]),source_audit=catalogue());cl3.write(out/'run.json',report)
    core=Core(args.bundle.resolve(),out);cl3.signature(core.dll,'civ5core_mod_registry',c.c_char_p,[c.c_uint64])
    try:
        report['unloaded_refused']=not core.dll.civ5core_mod_registry(0);assert report['unloaded_refused']
        report['load']=core.open(out/'core',save,mods)
        report['t128']=core.json('mod_registry')
        assert report['t128']['available'] and report['t128']['mods']==supplied['mods']
        assert not report['t128']['ui_registry_available'] and report['t128']['entry_points'] is None and report['t128']['include_winners'] is None
        cl3.write(out/'run.json',report);turn(core,out,report)
        report['t129']=core.json('mod_registry');assert report['t128']==report['t129']
        report['status']='PASS';report['full_ui_registry']='UNAVAILABLE CL6-03'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_unchanged']=cl3.info(save)==report['input'];cl3.write(out/'run.json',report)
    print('PASS engine registry; UI source order UNAVAILABLE',flush=True)


if __name__=='__main__':main()
