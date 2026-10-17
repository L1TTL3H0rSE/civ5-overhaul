"""Compare completed CL11-line rebuild outputs with the accepted own-binary hashes."""
from pathlib import Path
from common import ROOT,WORK,CL11,cl3,configure
from binary_identity import pe


def main():
    configure();base=ROOT/'host/out/build-cl12'
    expected={Path(r['path']).name:r for r in cl3.read(ROOT/'stand/evidence/cl11-case-opinion.json')['binaries']}
    build=cl3.read(WORK/'baseline-build.json');assert build['status']=='PASS'
    rows=[]
    for name in ('civ5core64.dll','civ5host64.exe','r1_lua.dll','r1_sqlite.dll'):
        actual=pe(base/name)
        row=dict(name=name,status='BUILT',actual=actual,historical=expected[name],
            bit_identical=actual['file']['sha256']==expected[name]['sha256'])
        if (CL11/name).is_file():row['accepted_codeview']=pe(CL11/name)['codeview']
        else:row['comparison']='Recorded CL11 SHA256 only; lost executable is not available for a bytewise diff'
        rows.append(row)
    links=WORK/'baseline-links.json'
    linked=links.is_file() and any(r['name']=='CvGameCore_Expansion2-link-final' and r['exit']==0
        for r in cl3.read(links)['commands'])
    if linked:
        actual=pe(base/'CvGameCore_Expansion2.dll')
        rows.append(dict(name='CvGameCore_Expansion2.dll',status='BUILT',actual=actual,
            bit_identical=actual['file']['sha256']==expected['CvGameCore_Expansion2.dll']['sha256']))
    else:rows.append(dict(name='CvGameCore_Expansion2.dll',status='NOT RUN',reason='8192 MiB link admission remains unavailable'))
    rows.append(dict(name='zlib1.dll',status='COPIED',rebuilt=False,
        bit_identical=cl3.info(base/'zlib1.dll')['sha256']==expected['zlib1.dll']['sha256']))
    cl3.write(WORK/'baseline-identities.json',dict(status='PASS' if linked else 'PARTIAL',rows=rows,
        source_build=cl3.info(WORK/'baseline-build.json'),abort_refresh=cl3.info(WORK/'refresh-aborts.json'),
        scope='Incremental retained-object rebuild; timestamp and CodeView differences are recorded, not a fresh full VP compile'))


if __name__=='__main__':main()
