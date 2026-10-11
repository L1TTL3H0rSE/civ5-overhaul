"""Inventory localization grammar in the owner's hashed C4g sources and loaded text DB."""
from collections import defaultdict
import json
from pathlib import Path
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl2_probe.run_host import info


def tokens(text):
    stack = []
    for index, char in enumerate(text):
        if char == '{': stack.append(index)
        elif char == '}' and stack:
            yield text[stack.pop()+1:index]


def disposition(transform):
    if transform in ('textkey', 'number', 'number #'):
        return 'implemented; number arguments are int32 only'
    if transform in ('plural 1?has; 2?have;', 'plural 1?is; 2?are;') or re.fullmatch(r'plural 1\?.*; other\?.*;', transform):
        return 'implemented for int32 or form-1 string plurality'
    if transform in ('gender *:an?an {1}; *:the?the {1}; *:no_article?{1}; other?a {1};',
                     'gender *:an?An {1}; *:the?The {1}; *:no_article?{1}; other?A {1};'):
        return 'implemented article traits on form-1 string'
    return 'CL6-01: unsupported core transform; retained exit 78, client Locale is a separate provider'


def main():
    assert list(tokens('{1:gender other?{2};}')) == ['2', '1:gender other?{2};']
    assert disposition('number #').startswith('implemented')
    assert disposition('number #.#').startswith('CL6-01')
    manifest = ROOT/'client/spec/m2-ui-surface-sources.json'
    mounts = dict(game=Path("Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V"),
        mods=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS", **{'vp-src':ROOT.with_name('civ5')/'vp-src'})
    sources = []; direct_keys = set(); raw_transforms = defaultdict(list)
    for row in json.loads(manifest.read_text())['files']:
        mount, relative = row['path'].split('/', 1); path = mounts[mount]/relative
        actual = info(path)
        assert actual['sha256'] == row['sha256'], row['path']
        # Grammar and text keys are ASCII; Latin-1 preserves bytes in legacy comment text.
        text = path.read_bytes().decode('latin-1')
        sources.append(dict(path=row['path'], sha256=actual['sha256'], scan_encoding='latin-1 byte preserving'))
        direct_keys.update(re.findall(r'TXT_KEY_[A-Za-z0-9_]+', text))
        for token in tokens(text):
            if re.match(r'@?\d', token) and ':' in token:
                raw_transforms[token.split(':',1)[1].strip()].append(row['path'])
    db = ROOT/'host/work/cl6/localization.db'
    with sqlite3.connect(db.resolve().as_uri()+'?mode=ro', uri=True) as connection:
        rows = {row[0]: row[1:] for row in connection.execute('SELECT Tag,Text,Plurality,Gender FROM Language_en_US')}
    reached = set(direct_keys); pending = list(reached)
    while pending:
        key = pending.pop()
        for child in re.findall(r'TXT_KEY_[A-Za-z0-9_]+', rows.get(key, ('',))[0] or ''):
            if child not in reached: reached.add(child); pending.append(child)
    transforms = defaultdict(list)
    for key,(text,_,_) in rows.items():
        for token in tokens(text or ''):
            if re.match(r'@?\d',token) and ':' in token:
                transforms[token.split(':',1)[1].strip()].append(key)
    report = dict(status='PASS', scope='static source keys plus recursive text-key references; dynamic keys and execution coverage are not inferred',
        manifest=info(manifest), database=info(db), sources=sources, source_count=len(sources),
        direct_key_count=len(direct_keys), transitive_key_count=len(reached),
        transforms=[dict(transform=t, disposition=disposition(t), database_tags=sorted(set(keys)),
            source_reachable_tags=sorted(set(keys)&reached), source_literals=sorted(set(raw_transforms.get(t,[]))))
            for t,keys in sorted(transforms.items())],
        plurals=sorted({str(p) for _,p,_ in rows.values() if p}), genders=sorted({str(g) for _,_,g in rows.values() if g}),
        limits=['Only en_US initialized by the core.', 'Forms beyond 1, decimal/int64 arguments, non-article genders and other number patterns remain named unsupported.',
                'Source identity does not establish selected import winner or executed reachability.'])
    output=ROOT/'host/work/cl6/localization-audit.json'
    output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('PASS',len(sources),'source identities;',len(transforms),'transform forms;',output)


if __name__ == '__main__': main()
