"""Fresh C4j DATA profile variant: verify current selected SQL rows, not an old DB hash."""
import copy
import ctypes as c
import hashlib
import json
from pathlib import Path
import re
from common import ROOT,WORK,BUNDLE,gate,cl3


def query(database,sql):
    gate('CL10 private SQLite DATA query')
    dll=c.CDLL(str(BUNDLE.resolve()/'r1_sqlite.dll'))
    cl3.signature(dll,'sqlite3_initialize',c.c_int,[])
    cl3.signature(dll,'sqlite3_libversion',c.c_char_p,[])
    assert dll.sqlite3_libversion()==b'3.7.17' and dll.sqlite3_initialize()==0
    for name,result,args in [('open_v2',c.c_int,[c.c_char_p,c.POINTER(c.c_void_p),c.c_int,c.c_char_p]),
        ('prepare_v2',c.c_int,[c.c_void_p,c.c_char_p,c.c_int,c.POINTER(c.c_void_p),c.c_void_p]),
        ('step',c.c_int,[c.c_void_p]),('column_count',c.c_int,[c.c_void_p]),
        ('column_text',c.c_char_p,[c.c_void_p,c.c_int]),('finalize',c.c_int,[c.c_void_p]),('close',c.c_int,[c.c_void_p])]:
        cl3.signature(dll,'sqlite3_'+name,result,args)
    handle=c.c_void_p();statement=c.c_void_p()
    assert dll.sqlite3_open_v2(str(database.resolve()).encode(),c.byref(handle),1,None)==0
    try:
        assert dll.sqlite3_prepare_v2(handle,sql.encode(),-1,c.byref(statement),None)==0
        rows=[]
        while True:
            status=dll.sqlite3_step(statement)
            if status==101:break
            assert status==100,status
            rows.append([dll.sqlite3_column_text(statement,i).decode() for i in range(dll.sqlite3_column_count(statement))])
        return rows
    finally:
        if statement:dll.sqlite3_finalize(statement)
        assert dll.sqlite3_close(handle)==0


def prepare():
    from asset_inventory import Corpus,GAME,MODS,tree_files
    from c4b_profile import OUT,identity,write
    from c4i_profile import bucket
    from m1_profile import DATA
    contract=json.loads((ROOT/'client/spec/vfs-winners.json').read_text())
    profile=json.loads((OUT/'m2-profile.json').read_text())
    database=Path(profile['provider_state']['mods_database'])
    queries=contract['native_queries']
    active=query(database,queries[0]['sql'])
    assert [(r[0].lower(),int(r[1])) for r in active]==[(m['id'],m['version']) for m in contract['mods']]
    imports=query(database,queries[2]['sql'])
    actual=['mods/'+Path(r[0]).relative_to(MODS).as_posix() for r in imports]
    assert actual==[r['path'] for r in contract['import_rows']],'current native import-query rows/order differ'
    corpus=Corpus(dict(game=GAME,mods=MODS))
    def physical(key):
        root,relative=key.split('/',1);assert root in corpus.roots and '..' not in Path(relative).parts
        return corpus.roots[root]/relative
    def verify(row):
        key=row['path'];assert Path(key).suffix.lower() in DATA|{'.civ5pkg','.modinfo'}
        digest=hashlib.sha256(corpus.read(physical(key))).hexdigest();assert digest==row['sha256'],key
        profile['source_hashes'][key]=digest
    for row in contract['mods']:verify(row)
    imports=[];winners={}
    for row in contract['import_rows']:
        if Path(row['path']).suffix.lower() not in DATA:continue
        assert physical(row['path']).is_file()==row['exists']
        if row['exists']:verify(row);winners[Path(row['path']).name.lower()]=row['path']
        imports.append(dict(evaluated_path=row['path'],exists=row['exists'],query_index=row['query_index']))
    lua_mounts=[];roots=[];indexed=[];additional=[]
    for mount in contract['mount_inputs']:
        if mount['name']=='Modding':continue
        source=mount['source']
        if isinstance(source,dict) and 'sha256' in source:verify(source)
        entries=[]
        for root in mount['roots']:
            indexed.append(root)
            for path in tree_files(physical(root)):
                key=corpus.key(path)
                if any(key==x or key.startswith(x+'/') for x in mount['excludes']):continue
                if any(p.lower() in {'speech','scenarios'} for p in path.relative_to(physical(root)).parts):continue
                if path.suffix.lower() in DATA:entries.append(key)
        entries=list(dict.fromkeys(entries));lua=[p for p in entries if p.lower().endswith('.lua')]
        for path in lua:profile['source_hashes'][path]=hashlib.sha256(corpus.read(physical(path))).hexdigest()
        item=dict(name=mount['name'],entries=lua,qualified_include_order=sorted(lua,key=bucket))
        if isinstance(source,dict) and 'priority' in source:item.update(ui_priority=source['priority'],submount=int(source['group']=='GameplaySkin'))
        if mount['name']=='Assets':roots=sorted(lua,key=bucket)
        else:
            lua_mounts.append(item)
            if mount['name'].endswith((':Common',':Gameplay')):additional.append(dict(name=mount['name'],active=True,override=True,entries=entries))
    imported_lua=[p for p in winners.values() if p.lower().endswith('.lua')]
    modding=dict(name='Modding',active=True,override=True,entries=list(winners.values()),qualified_import_rows=imports,qualified_include_order=sorted(imported_lua,key=bucket))
    lua_mounts.append(copy.deepcopy(modding));ordered=[]
    for mount in lua_mounts:
        at=len(ordered)
        if 'ui_priority' in mount:
            mount['rank']=2*mount['ui_priority']+mount['submount'];at=next((i for i,m in enumerate(ordered) if m.get('rank',-1)>mount['rank']),at)
        ordered.insert(at,mount)
    include_list=[p for m in reversed(ordered) for p in m['qualified_include_order']]+roots
    checked=[]
    for request in contract['include_requests']:
        if request['status']=='UNKNOWN':continue
        pattern=request['runtime_pattern'];regex=pattern.replace('%w','[A-Za-z0-9_]').replace('\\','\\\\')
        matches=[p for p in include_list if re.search(regex,p.replace('/','\\')) or re.search(regex,p)]
        if request['all']:assert matches==[r['path'] for r in request['matched_candidates']]
        else:assert matches and matches[0]==request['winner']['path'],pattern
        checked.append(pattern)
    for row in contract['shared_sources']:verify(row)
    profile['mounts_in_registration_order']=additional+[m for m in profile['mounts_in_registration_order'] if m['name']!='Modding']+[modding]
    profile['root_entries']=[p for p in profile['root_entries'] if not p.lower().endswith('.lua')]+roots
    profile['source_conflicts']=[]
    profile['c4j_vfs']=dict(revision='CL10-current-DATA-query-equivalence',sha256=identity(ROOT/'client/spec/vfs-winners.json')['sha256'],
        qualification='Current private Mods DB matches all selected native SQLite 3.7.17 import rows/order and retained source hashes; original frozen DB blob unavailable.',
        lua_mounts=lua_mounts,root_lua=roots,indexed_roots=list(dict.fromkeys(indexed)),additional_include_index='UNKNOWN MEASURE-C4J-INCLUDE-SECOND-PASS',action_order=contract['action_order'],limits=contract['limits'])
    profile['source_order_status']='CL10 current-DATA variant of C4j; native activation chronology and extra include index remain UNKNOWN'
    corpus.check_unchanged();write(OUT/'m2-profile.json',profile)
    cl3.write(WORK/'client-vfs-equivalence.json',dict(status='PASS',frozen_blob='NOT RUN: historical blob absent',
        database=identity(database),sqlite=identity(BUNDLE/'r1_sqlite.dll'),selected_mods=active,import_query_rows=len(actual),
        import_rows_sha256=hashlib.sha256(json.dumps(actual).encode()).hexdigest(),checked_patterns=checked,source_reads=corpus.reads))
