"""Generate bounded full-case tables from hashed, already recorded official UCD files.

No Python Unicode casing/category functions are used. Earlier UCDs predate the
Cased/Case_Ignorable derived properties; derive those from their own categories,
Lowercase/Uppercase and word-break properties (Unicode 5.x definition).
"""
import argparse
import hashlib
import json
from pathlib import Path
from common import ROOT, STORAGE, STATUS, cl3
from download_ucd import VERSIONS, FILES


def records(path):
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        value = line.split('#',1)[0].strip()
        if value: yield [field.strip() for field in value.split(';')]


def properties(path):
    result = {}
    for row in records(path):
        bounds = [int(value,16) for value in row[0].split('..')]
        result.setdefault(row[1],set()).update(range(bounds[0],bounds[-1]+1))
    return result


def read(version):
    directory = STORAGE/'ucd'/version
    manifest = {r['path']:r for r in cl3.read(STORAGE/'ucd/downloads.json')}
    status = STATUS.read_text(encoding='utf8')
    for name in FILES:
        path = directory/name
        row = manifest[str(path)]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
        assert row['url'] in status and row['sha256'] in status, 'unrecorded download'
    chars, categories, classes = {}, {}, {}
    for row in records(directory/'UnicodeData.txt'):
        cp = int(row[0],16)
        # Range records are uncased, ccc=0, and irrelevant to these properties.
        categories[cp] = row[2]
        if int(row[3]): classes[cp] = int(row[3])
        lower = (int(row[13],16),) if row[13] else (cp,)
        upper = (int(row[12],16),) if row[12] else (cp,)
        if lower != (cp,) or upper != (cp,): chars[cp] = [lower,upper]
    special = []
    for row in records(directory/'SpecialCasing.txt'):
        cp = int(row[0],16)
        lower,upper = [tuple(int(v,16) for v in row[index].split()) for index in (1,3)]
        conditions = row[4].split() if len(row)>4 else []
        if conditions: special.append((cp,lower,upper,conditions))
        else: chars[cp] = [lower,upper]
    derived = properties(directory/'DerivedCoreProperties.txt')
    prop = properties(directory/'PropList.txt')
    word = properties(directory/'auxiliary/WordBreakProperty.txt')
    cased = derived.get('Cased',derived['Lowercase']|derived['Uppercase']|
                        {cp for cp,cat in categories.items() if cat=='Lt'})
    ignorable = derived.get('Case_Ignorable',
        {cp for cp,cat in categories.items() if cat in ('Mn','Me','Cf','Lm','Sk')}|
        word.get('MidLetter',set())|word.get('MidNumLet',set()))
    return dict(version=version,chars=chars,special=special,classes=classes,
                cased=cased,ignorable=ignorable,soft=prop['Soft_Dotted'])


def language(locale):
    code = locale.replace('-','_').split('_')[0].split('@')[0].split('.')[0].lower()
    return {'tur':'tr','aze':'az','lit':'lt'}.get(code,code)


def condition(data,text,index,name):
    def previous(predicate):
        for cp in reversed(text[:index]):
            if predicate(cp): return True
            if data['classes'].get(cp,0) in (0,230): return False
        return False
    if name=='Final_Sigma':
        before = next((cp in data['cased'] for cp in reversed(text[:index]) if cp not in data['ignorable']),False)
        after = next((cp in data['cased'] for cp in text[index+1:] if cp not in data['ignorable']),False)
        return before and not after
    if name=='After_Soft_Dotted': return previous(lambda cp:cp in data['soft'])
    if name=='After_I': return previous(lambda cp:cp==0x49)
    if name in ('More_Above','Before_Dot','Not_Before_Dot'):
        found = False
        for cp in text[index+1:]:
            ccc = data['classes'].get(cp,0)
            if (name=='More_Above' and ccc==230) or (name!='More_Above' and cp==0x307):
                found = True; break
            if ccc==0 or (name!='More_Above' and ccc==230): break
        return not found if name=='Not_Before_Dot' else found
    raise ValueError(name)


def convert(data,text,mode,locale):
    values = list(map(ord,text)); result = []
    for i,cp in enumerate(values):
        mapping = data['chars'].get(cp,[(cp,),(cp,)])[mode=='upper']
        for point,lower,upper,conditions in data['special']:
            if point!=cp: continue
            if all(language(locale)==c if c in ('tr','az','lt') else condition(data,values,i,c) for c in conditions):
                mapping = upper if mode=='upper' else lower; break
        result.extend(mapping)
    return ''.join(map(chr,result))


def vectors(data):
    rows = []
    for v in cl3.read(ROOT/'client/spec/contract-vectors/c7c-case.json')['vectors']:
        inp,expected = v['input'],v['expected']
        text = inp.get('matching_translation') or inp.get('input',inp.get('text'))
        mode = inp.get('mode', 'upper' if inp.get('api')=='Locale.ToUpper' else 'lower')
        locale = inp.get('locale',inp.get('formatter_locale'))
        actual = convert(data,text,mode,locale)
        want = expected.get('text',expected.get('result'))
        rows.append(dict(id=v['id'],mode=mode,locale=locale,input_utf8=text.encode().hex(),
                         actual_utf8=actual.encode().hex(),expected_utf8=want.encode().hex(),
                         status='PASS' if actual==want else 'FAIL'))
    return rows


def generate(data,path):
    def array(values): return '{'+','.join('0x%X'%v for v in tuple(values)+(0,)*(3-len(values)))+'}'
    lines = ['// Generated by host/cl11_probe/generate_case.py; do not edit.',
             '// Official Unicode '+data['version']+'; hashes in host/cl11_probe/ucd-manifest.json.',
             '// Unicode data copyright Unicode, Inc.; https://www.unicode.org/license.txt',
             'static const char version[] = "'+data['version']+'";',
             'struct Mapping { unsigned cp, lower[3], upper[3]; unsigned char lowerSize, upperSize; };',
             'static const Mapping mappings[] = {']
    for cp,(lower,upper) in sorted(data['chars'].items()):
        assert len(lower)<=3 and len(upper)<=3
        lines.append('{0x%X,%s,%s,%d,%d},'%(cp,array(lower),array(upper),len(lower),len(upper)))
    lines += ['};','struct Property { unsigned first,last; unsigned char ccc,flags; };','static const Property properties[] = {']
    props = {}
    for cp in data['classes'].keys()|data['cased']|data['ignorable']|data['soft']:
        props[cp] = (data['classes'].get(cp,0),int(cp in data['cased'])|2*int(cp in data['ignorable'])|4*int(cp in data['soft']))
    ranges = []
    for cp,value in sorted(props.items()):
        if ranges and ranges[-1][1]+1==cp and ranges[-1][2]==value: ranges[-1][1] = cp
        else: ranges.append([cp,cp,value])
    lines += ['{0x%X,0x%X,%d,%d},'%(a,b,*value) for a,b,value in ranges]
    lines += ['};','struct Special { unsigned cp,lower[3],upper[3]; unsigned char lowerSize,upperSize,locale,condition; };','static const Special specials[] = {']
    contexts = {'Final_Sigma':1,'After_Soft_Dotted':2,'More_Above':3,'Before_Dot':4,'After_I':5,'Not_Before_Dot':6}
    for cp,lower,upper,conditions in data['special']:
        locale = 0; context = 0
        for c in conditions:
            if c in ('tr','az','lt'): locale = {'tr':1,'az':1,'lt':2}[c]
            else: context = contexts[c]
        lines.append('{0x%X,%s,%s,%d,%d,%d,%d},'%(cp,array(lower),array(upper),len(lower),len(upper),locale,context))
    lines += ['};','']
    content = '\n'.join(lines)
    assert len(content.encode())<=1024*1024
    path.write_text(content,encoding='ascii')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--select',default='5.1.0')
    args = parser.parse_args()
    results = []
    for version in VERSIONS:
        data = read(version); rows = vectors(data)
        results.append(dict(version=version,passed=sum(r['status']=='PASS' for r in rows),total=len(rows),vectors=rows))
    selected = next(r for r in results if r['version']==args.select)
    assert selected['passed']==selected['total']
    data = read(args.select)
    generate(data,ROOT/'host/cl11_case_data.h')
    manifest = cl3.read(STORAGE/'ucd/downloads.json')
    cl3.write(ROOT/'host/cl11_probe/ucd-manifest.json',manifest)
    cl3.write(STORAGE/'ucd/candidates.json',dict(selected=args.select,candidates=results,
        rationale='Earliest tested version satisfying all 33 vectors; capital sharp-s excludes 5.0. '
                  'Later fitting releases are not proof of the embedded version. No current Unicode substitution.'))
    print([(r['version'],r['passed'],r['total']) for r in results])


if __name__ == '__main__': main()
