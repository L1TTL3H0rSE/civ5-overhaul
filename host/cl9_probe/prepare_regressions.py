"""Prepare verified regression copies through E: junctions; never run a native worker."""
import shutil
from common import ROOT,WORK,BASE,BUNDLE,cl3,configure,memory_gate
from host.cl7_probe.regressions import tasks
from host.cl8_probe.regressions import inputs,missing_inputs


def main():
    configure();receipt=WORK/'prepare-regressions.json';assert not receipt.exists()
    memory_gate.disk_wait('CL9 regression input copies',WORK/'disk-gates.jsonl')
    result=dict(status='RUNNING',copies=[],missing_sources=[])
    def copy(source,target):
        if not source.is_file():result['missing_sources'].append(str(source));return
        assert not target.exists();before=cl3.info(source)
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
        after=cl3.info(source);actual=cl3.info(target)
        assert before==after and actual['sha256']==before['sha256'] and actual['bytes']==before['bytes']
        result['copies'].append(dict(source_before=before,source_after=after,copy=actual))
    for family in ('cl3','cl4','r12/inputs'):
        source=BASE/('cl4' if family=='cl4' else 'cl3')
        for name in (cl3.SAVE,'astra-cl0-20261010.Civ5Save','modded.db','localization.db'):
            copy(source/name,ROOT/'host/work'/family/name)
    copy(BASE/'cl4/ui-inventory.json',ROOT/'host/work/cl4/ui-inventory.json')
    copy(BASE/'cl6/localization-audit.json',ROOT/'host/work/cl6/localization-audit.json')
    copy(BASE/'cl7/localization.db',ROOT/'host/work/cl7/localization.db')
    for name in ('cl2_probe.exe','civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll'):
        copy(BASE/'cl3/cl2-baseline'/name,ROOT/'host/work/cl3/cl2-baseline'/name)
    original=WORK/'r12-integration-tasks.json';copy(BASE/'cl8/r12-integration-tasks.json',original)
    copy(BASE/'cl8/r12-integration-tasks.json',ROOT/'host/work/cl8/r12-integration-tasks.json')
    matrix=tasks(BUNDLE,WORK/'final-regressions',cl3.read(original))
    result['rows']=[dict(name=task['name'],missing=missing_inputs(inputs(task))) for task in matrix]
    result['status']='PASS' if not result['missing_sources'] and not any(r['missing'] for r in result['rows']) else 'PARTIAL'
    result['scope']='Historical tests keep the frozen CL8 database pair. CL9 repaired snapshot is qualified separately. Referenced immutable D: Lua copies are read in place.'
    cl3.write(receipt,result)
    print(result['status'],len(result['copies']),'copies;',sum(bool(r['missing']) for r in result['rows']),'rows with missing inputs')


if __name__=='__main__':main()
