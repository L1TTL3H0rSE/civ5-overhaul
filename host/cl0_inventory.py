"""Read-only CL0 reverse-interface inventory: static upper bound / already implemented.

python -m host.cl0_inventory --source ../civ5-vp-cl0 --out host/work/cl0/reverse-surface.json
No vtable proxies are installed. Method names/overloads are declarations, not measured calls.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from host import gen_stubs


def virtual_declarations(body):
    # Inline destructors must not swallow the following pure virtual declaration.
    return [' '.join(m[1].split()) for m in re.finditer(r'virtual\s+([^;{}]*?)\s*=\s*0\s*;',body,re.S)]


def inventory(source):
    include = source/'CvGameCoreDLLUtil/include'
    specs = [(prefix, header, classes) for _, prefix, header, classes in gen_stubs.STUBS]
    specs += [('args','ICvDLLScriptSystem.h',['ICvEngineScriptSystemArgs1']),
              ('legacy_ui','ICvDLLUserInterface.h',['CvDLLInterfaceIFaceBase'])]
    implemented = gen_stubs.overrides()
    host_source = (Path(__file__).parent/'host.cpp').read_text(encoding='utf-8')
    args_body = re.search(r'struct Args : ICvEngineScriptSystemArgs1 \{(.*?)^};',host_source,re.S|re.M)[1]
    implemented |= {'args.'+name for name in re.findall(r'\b(\w+)\([^{};]*?\)\s*override',args_body)}
    noops, _ = gen_stubs.policy()
    methods = []
    inputs = {}
    for prefix, header, classes in specs:
        path = include/header
        inputs[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        text = re.sub(r'//[^\n]*|/\*[\s\S]*?\*/','',path.read_text(encoding='utf-8-sig'))
        for cls in classes:
            body = re.search(r'^class '+cls+r'\b.*?^};',text,re.S|re.M)[0]
            for declaration in virtual_declarations(body):
                name = re.search(r'\b(\w+)\s*\(',declaration)[1]
                key = prefix+'.'+name
                status = 'already implemented' if key in implemented else 'policy noop' if key in noops else 'unsupported'
                methods.append(dict(interface=cls,name=key,declaration=declaration,host_status=status))
    return dict(status='STATIC ONLY', label='static upper bound / already implemented',
                method_slots=len(methods), unique_host_names=len({m['name'] for m in methods}),
                by_status=dict(Counter(m['host_status'] for m in methods)),
                by_family={prefix: dict(Counter(m['host_status'] for m in methods if m['name'].startswith(prefix+'.')))
                           for prefix,_,_ in specs},
                methods=methods, input_sha256=inputs,
                direction_notes=[
                    'EngineUtility is received through SetDLLIFace; UI through SetEngineUserInterface; script/args through engine callbacks.',
                    'ICvDLLDatabaseUtility1 and ICvNetMessageHandler1/2 are returned BY the gamecore (GetDatabaseLoadUtility/GetNetMessageHandler); their wrappers are in the measured exe->DLL catalog.',
                    'No ICvLocalizationUtility declaration exists in this source. Localization uses the separate imported CvLocalization library, not a received ICv vtable.',
                    'Inherited ICvUnknown QueryInterface/Destroy for engine/UI are identity/lifetime methods; listed separately below. Script and args do not inherit ICvUnknown.',
                    'legacy_ui is the deprecated CvDLLInterfaceIFaceBase returned by getInterfaceIFace; it is not supplied by this host and is separate from the current UI surface.',
                    'C++ Database/Localization/FireWorks/Lua imports are outside this vtable list; P3.4 is their historical inventory, not a client call measurement.'],
                inherited_unknown=[dict(name=prefix+'.'+name,host_status='already implemented' if prefix+'.'+name in implemented else 'unsupported')
                                   for prefix in ('engine','ui') for name in ('QueryInterface','Destroy')],
                inline_destructors=['ICvEngineScriptSystemArgs1::~ICvEngineScriptSystemArgs1; implicit host Args destructor'],
                limits=['No dynamic DLL->exe counts; no proxy or client implementation.',
                        'Host status is source implementation coverage by method name, including overloads, not proof all argument values/modes work.',
                        'Policy noops are not counted as implemented; reasons and fail-closed unsupported behavior remain unchanged.'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    result=inventory(a.source.resolve())
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(result['method_slots'], result['by_status'],result['by_family'])


if __name__=='__main__':
    main()
