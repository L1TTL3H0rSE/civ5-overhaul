"""Conservative open-source call closure; inventory is not automatic permission."""
import hashlib
import re
from common import ROOT,WORK,cl3


def strip(text):
    return re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
                  lambda m: ''.join('\n' if c=='\n' else ' ' for c in m[0]),text)


def body(text,start):
    clean=strip(text);opening=clean.index('{',start);depth=1;end=opening+1
    while depth:
        depth+=(clean[end]=='{')-(clean[end]=='}');end+=1
    return text[start:end],clean[start:end],opening,end


def main():
    vp=WORK/'vp-x64/CvGameCoreDLL_Expansion2'
    source=vp/'Lua/CvLuaPlayer.cpp';text=source.read_text()
    start=text.index('int CvLuaPlayer::lGetOpinionTable(')
    native,clean,_,end=body(text,start)
    roots=sorted(set(re.findall(r'pDiplo->(\w+)\s*\(',clean)))
    methods={}
    for filename in ('CvDiplomacyAI.cpp','CvDiplomacyAI.h'):
        path=vp/filename;s=path.read_text();c=strip(s)
        pattern=(r'\bCvDiplomacyAI::(\w+)\s*\([^;{}]*\)\s*(?:const\s*)?\{' if filename.endswith('.cpp')
                 else r'\b(\w+)\s*\([^;{}]*\)\s*(?:const\s*)?\{')
        for m in re.finditer(pattern,c):
            value,code,_,finish=body(s,m.start())
            methods.setdefault(m[1],[]).append(dict(name=m[1],file=filename,line=s[:m.start()].count('\n')+1,
                end_line=s[:finish].count('\n')+1,sha256=hashlib.sha256(value.encode()).hexdigest(),code=code,body=value))
    reached=set();todo=list(roots);rows=[];bodies=[]
    while todo:
        name=todo.pop()
        if name in reached:continue
        reached.add(name)
        for method in methods.get(name,[]):
            code=method['code'];calls=sorted(set(re.findall(r'\b(\w+)\s*\(',code))&methods.keys()-{name})
            hints=[line.strip() for line in code.splitlines() if
                   re.search(r'\b(?:Update|Change|Set|Do)[A-Z]\w*\s*\(|\b(?:const_cast|GAMEEVENTINVOKE_VALUE)\b|\bm_\w+(?:\[[^\]]+\])?\s*(?:\+\+|--|[+*/-]?=(?!=))',line)]
            rows.append({k:v for k,v in method.items() if k not in ('code','body')}|dict(calls=calls,effect_hints=hints))
            bodies.append(method['file']+':'+str(method['line'])+'\n'+method['body'])
            todo+=calls
    report=dict(native_source=cl3.info(source),native_lines=[text[:start].count('\n')+1,text[:end].count('\n')+1],
                roots=roots,methods=sorted(rows,key=lambda r:(r['file'],r['line'])),
                unresolved=sorted(reached-methods.keys()),
                scope='Conservative same-class closure plus separate manual external-owner and callback audit; not a proof from method names')
    cl3.write(WORK/'opinion-source-inventory.json',report)
    (WORK/'opinion-source-bodies.txt').write_text('\n\n'.join(bodies))
    print('direct',len(roots),'closure',len(reached),'definitions',len(rows),'unresolved',report['unresolved'])
    print('effect hints',[(r['name'],r['line'],r['effect_hints']) for r in rows if r['effect_hints']])


if __name__=='__main__':main()
