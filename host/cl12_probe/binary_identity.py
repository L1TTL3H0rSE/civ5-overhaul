"""Read only our own PE headers/exports to record x64, debug identity and ABI additions."""
import argparse
from pathlib import Path
import struct
from common import ROOT,WORK,CL11,cl3,configure


def pe(path):
    data=path.read_bytes();offset=struct.unpack_from('<I',data,0x3c)[0]
    assert data[offset:offset+4]==b'PE\0\0'
    machine,sections,stamp=struct.unpack_from('<HHI',data,offset+4)
    opt=offset+24;size=struct.unpack_from('<H',data,offset+20)[0]
    assert machine==0x8664 and struct.unpack_from('<H',data,opt)[0]==0x20b
    def address(rva):
        for index in range(sections):
            start=opt+size+40*index
            virtual,base,raw,position=struct.unpack_from('<IIII',data,start+8)
            if base<=rva<base+max(virtual,raw):return position+rva-base
        raise ValueError('unmapped RVA '+str(rva))
    def string(start):return data[start:data.index(b'\0',start)].decode('utf-8',errors='replace')
    exported=[];rva=struct.unpack_from('<I',data,opt+112)[0]
    if rva:
        table=address(rva);count=struct.unpack_from('<I',data,table+24)[0]
        names=address(struct.unpack_from('<I',data,table+32)[0])
        exported=[string(address(struct.unpack_from('<I',data,names+4*i)[0])) for i in range(count)]
    debug=[];rva,length=struct.unpack_from('<II',data,opt+112+6*8)
    if rva:
        for at in range(address(rva),address(rva)+length,28):
            kind,size,_,raw=struct.unpack_from('<IIII',data,at+12)
            if kind==2 and data[raw:raw+4]==b'RSDS':
                debug.append(dict(guid=data[raw+4:raw+20].hex(),age=struct.unpack_from('<I',data,raw+20)[0],pdb=string(raw+24)))
    return dict(file=cl3.info(path),machine='AMD64',timestamp=stamp,codeview=debug,exports=exported)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--name',required=True);args=parser.parse_args();configure()
    assert args.bundle.resolve().is_relative_to((ROOT/'host/out').resolve())
    rows=[]
    for name in ('civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe'):
        row=dict(name=name,current=pe(args.bundle/name))
        if (CL11/name).is_file():
            previous=pe(CL11/name);row['cl11']=previous
            row['bit_identical']=row['current']['file']['sha256']==previous['file']['sha256']
            row['removed_exports']=sorted(set(previous['exports'])-set(row['current']['exports']))
            row['added_exports']=sorted(set(row['current']['exports'])-set(previous['exports']))
            assert not row['removed_exports'],name
        else:row['cl11']='Accepted CL11 host executable is missing; historical hash only'
        rows.append(row)
    cl3.write(WORK/(args.name+'.json'),dict(status='PASS',rows=rows,
        scope='Our open-engine bundle and accepted own CL11 DLLs only; no Firaxis binaries'))


if __name__=='__main__':main()
