"""Verify the four delivered own-build PDB GUID/age pairs against their PE CodeView records."""
import struct
from common import ROOT, WORK, cl3, configure
from binary_identity import pe


def identity(path):
    data=path.read_bytes()
    assert data[:32]==b'Microsoft C/C++ MSF 7.00\r\n\x1aDS\0\0\0'
    block_size,_,block_count,directory_bytes,_,block_map=struct.unpack_from('<6I',data,32)
    assert block_size in (512,1024,2048,4096) and len(data)==block_size*block_count
    count=(directory_bytes+block_size-1)//block_size
    blocks=struct.unpack_from('<'+str(count)+'I',data,block_map*block_size)
    directory=b''.join(data[b*block_size:(b+1)*block_size] for b in blocks)[:directory_bytes]
    streams=struct.unpack_from('<I',directory)[0]
    sizes=struct.unpack_from('<'+str(streams)+'I',directory,4);offset=4+4*streams
    for index,size in enumerate(sizes):
        count=0 if size==0xffffffff else (size+block_size-1)//block_size
        blocks=struct.unpack_from('<'+str(count)+'I',directory,offset);offset+=4*count
        if index==1:
            info=b''.join(data[b*block_size:(b+1)*block_size] for b in blocks)[:size]
            version,signature,age=struct.unpack_from('<III',info)
            assert len(info)>=28
            return dict(file=cl3.info(path),version=version,signature=signature,age=age,guid=info[12:28].hex())
    raise AssertionError('PDB info stream missing')


def main():
    configure();bundle=ROOT/'host/out/cl12';rows=[]
    for name in ('civ5core64.dll','r1_lua.dll','r1_sqlite.dll','civ5host64.exe'):
        image=pe(bundle/name);pdb=identity((bundle/name).with_suffix('.pdb'))
        assert len(image['codeview'])==1
        expected=image['codeview'][0]
        assert (expected['guid'],expected['age'])==(pdb['guid'],pdb['age']),name
        rows.append(dict(binary=image['file'],codeview=expected,pdb=pdb,status='PASS'))
    target=WORK/'final-pdb-identities.json';assert not target.exists()
    cl3.write(target,dict(status='PASS',rows=rows,missing='Accepted CL11 GameCore matching PDB is unavailable; not substituted'))
    print('PASS four exact PDB GUID/age matches')


if __name__=='__main__':main()
