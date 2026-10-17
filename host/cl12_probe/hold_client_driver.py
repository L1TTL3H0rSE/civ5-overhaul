"""Hold only our waiting Python driver before M3, while one engine regression runs.

M1 has no GameCore. The driver resumes automatically after the admission deadline,
or on an explicit private release receipt. No client or engine thread is suspended.
"""
import ctypes as c
import argparse
import json
import subprocess
import time
from common import WORK, DEADLINE, cl3, configure, gate


def query(pid, parent):
    script=r'''$d=Get-CimInstance Win32_Process -Filter 'ProcessId=2256';
$p=Get-CimInstance Win32_Process -Filter 'ProcessId=3456';
$clients=@(Get-CimInstance Win32_Process -Filter "Name='client.exe'" | Where-Object { $_.ExecutablePath -like 'E:\civ5-cl12-20261017\*' });
[pscustomobject]@{driver=$d | Select-Object ProcessId,ParentProcessId,CreationDate,ExecutablePath,CommandLine;
parent=$p | Select-Object ProcessId,CommandLine;
threads=@((Get-Process -Id 2256).Threads | ForEach-Object Id);
driver_engine_modules=@((Get-Process -Id 2256).Modules | Where-Object ModuleName -in @('civ5core64.dll','CvGameCore_Expansion2.dll') | ForEach-Object ModuleName);
clients=@($clients | Select-Object ProcessId,CommandLine);
client_engine_modules=@($clients | ForEach-Object { (Get-Process -Id $_.ProcessId).Modules | Where-Object ModuleName -in @('civ5core64.dll','CvGameCore_Expansion2.dll') | ForEach-Object ModuleName })} | ConvertTo-Json -Depth 6'''
    script=script.replace('ProcessId=2256',f'ProcessId={pid}').replace('ProcessId=3456',f'ProcessId={parent}').replace('-Id 2256',f'-Id {pid}')
    return json.loads(subprocess.check_output(['powershell','-NoProfile','-Command',script],text=True))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retry-worker',action='store_true');args=parser.parse_args()
    configure();stem='retry-worker' if args.retry_worker else 'client-driver'
    path=WORK/(stem+'-hold.json');assert not path.exists()
    pid,parent,thread=(19928,23520,3536) if args.retry_worker else (2256,3456,32684)
    release=DEADLINE-197 if args.retry_worker else DEADLINE+1
    assert (WORK/'native-slot-pause.json').exists()
    gate('CL12 driver scheduling controller',4096)
    before=query(pid,parent);driver=before['driver']
    assert driver['ParentProcessId']==parent and driver['ExecutablePath']==r'C:\Python313\python.exe'
    if args.retry_worker:
        command=driver['CommandLine'].replace('\\','/')
        assert 'C:/Dev/_Personal/_Mods/civ5-cl12/host/cl5_probe/cases.py' in command
        assert 'E:/civ5-cl12-20261017/historical/cl5/cl12-retry-01-cl5-case-build_append/build_append' in command
        assert command.endswith(' --case build_append --worker')
        assert 'cl12-retry-01-cl5-case-build_append' in before['parent']['CommandLine']
    else:
        assert driver['CommandLine']=='C:\\Python313\\python.exe -B client/tools/c4b_check.py cl12-integration-02-final --no-build --resume --m3'
        assert 'host/cl12_probe/client.py m3 --name cl12-integration-02-final' in before['parent']['CommandLine']
    # The retained gate uses subprocess.communicate pipe-reader threads. Only
    # its known main thread can return from that gate and enter the DLL load.
    assert (thread in before['threads'] if args.retry_worker else before['threads']==[thread])
    assert not before['driver_engine_modules']
    kernel=c.WinDLL('kernel32',use_last_error=True)
    kernel.OpenThread.argtypes=[c.c_uint32,c.c_int,c.c_uint32];kernel.OpenThread.restype=c.c_void_p
    kernel.GetProcessIdOfThread.argtypes=[c.c_void_p];kernel.GetProcessIdOfThread.restype=c.c_uint32
    for name in ('SuspendThread','ResumeThread'):
        getattr(kernel,name).argtypes=[c.c_void_p];getattr(kernel,name).restype=c.c_uint32
    kernel.CloseHandle.argtypes=[c.c_void_p]
    handle=kernel.OpenThread(0x42,False,thread);assert handle,c.get_last_error()
    held=False;report=dict(status='PREPARING',before=before,started=time.time(),
        scope='Only an owned Python thread before engine admission; no loaded engine/client thread and no process termination',
        automatic_release_after=release)
    try:
        assert kernel.GetProcessIdOfThread(handle)==pid
        previous=kernel.SuspendThread(handle);assert previous!=0xffffffff,c.get_last_error()
        held=True;assert previous==0,'Driver was already externally suspended'
        after=query(pid,parent);assert after['driver']['CreationDate']==driver['CreationDate']
        assert not after['driver_engine_modules'] and not after['client_engine_modules']
        assert all(' --m1 ' in row['CommandLine'] and 'cl12-integration-02-final' in row['CommandLine'] for row in after['clients'])
        report.update(status='HELD BEFORE DLL LOAD' if args.retry_worker else 'HELD BEFORE M3',after=after,previous_suspend_count=previous)
        cl3.write(path,report);print(report['status'],pid,thread,flush=True)
        while time.time()<release and not (WORK/('release-'+stem+'.json')).exists():
            time.sleep(min(60,max(1,release-time.time())))
    finally:
        if held:
            count=kernel.ResumeThread(handle)
            report.update(status='RELEASED',resume_previous_count=count,resumed=time.time())
            if count!=1:report['resume_note']='Unexpected count or externally exited driver; no other thread touched'
        kernel.CloseHandle(handle);cl3.write(path,report)
    print(report['status'],flush=True)


if __name__=='__main__':main()
