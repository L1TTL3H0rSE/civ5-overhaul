"""Place ignored client output in a physical E:/.../client/out, retaining every file."""
import ctypes as c
import os
from pathlib import Path
import shutil
import struct
import subprocess
from common import ROOT,STORAGE,WORK,cl3,configure,disk_wait


def main():
    configure();link=ROOT/'client/out';source=STORAGE/'client-out'
    runtime=STORAGE/'client-runtime';target=runtime/'client/out'
    assert link.is_junction() and link.resolve()==source and source.is_dir() and not target.exists()
    assert source.parent==STORAGE and STORAGE in target.parents
    disk_wait('physical client runtime layout',WORK/'disk-gates.jsonl')
    files=[]
    for directory,folders,names in os.walk(source):
        folders[:]=[n for n in folders if not (Path(directory)/n).is_junction()]
        files += [Path(directory)/n for n in names]
    before={p.relative_to(source).as_posix():cl3.info(p)['sha256'] for p in files}
    target.parent.mkdir(parents=True,exist_ok=True)
    # Same-volume rename; no tree deletion or recursive shell composition.
    source.rename(target)
    # Replace the mount-point payload in place. Never delete the junction.
    kernel=c.WinDLL('kernel32',use_last_error=True)
    kernel.CreateFileW.restype=c.c_void_p
    kernel.CreateFileW.argtypes=[c.c_wchar_p,c.c_uint32,c.c_uint32,c.c_void_p,c.c_uint32,c.c_uint32,c.c_void_p]
    kernel.DeviceIoControl.argtypes=[c.c_void_p,c.c_uint32,c.c_void_p,c.c_uint32,c.c_void_p,c.c_uint32,c.POINTER(c.c_uint32),c.c_void_p]
    kernel.CloseHandle.argtypes=[c.c_void_p]
    substitute=('\\??\\'+str(target)).encode('utf-16-le');display=str(target).encode('utf-16-le')
    paths=substitute+b'\0\0'+display+b'\0\0'
    raw=struct.pack('<LHHHHHH',0xA0000003,len(paths)+8,0,0,len(substitute),len(substitute)+2,len(display))+paths
    handle=kernel.CreateFileW(str(link),0x40000000,7,None,3,0x02200000,None)
    assert handle!=c.c_void_p(-1).value,c.get_last_error()
    try:
        count=c.c_uint32();data=c.create_string_buffer(raw)
        assert kernel.DeviceIoControl(handle,0x000900A4,data,len(raw),None,0,c.byref(count),None),c.get_last_error()
    finally:kernel.CloseHandle(handle)
    assert link.resolve()==target
    assert before=={relative:cl3.info(target/relative)['sha256'] for relative in before}
    copies=[]
    for relative in subprocess.check_output(['git','ls-files','client'],cwd=ROOT).decode().splitlines():
        original=ROOT/relative;copy=runtime/relative
        if not original.is_file():continue
        identity=cl3.info(original);copy.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original,copy)
        assert cl3.info(original)==identity and cl3.info(copy)['sha256']==identity['sha256']
        copies.append(dict(source=identity,copy=cl3.info(copy)))
    cl3.write(WORK/'client-layout.json',dict(status='PASS',source=str(source),target=str(target),
        junction=str(link),retained_files=len(before),no_deletions=True,copies=copies))
    print('PASS physical client layout',target)


if __name__=='__main__':main()
