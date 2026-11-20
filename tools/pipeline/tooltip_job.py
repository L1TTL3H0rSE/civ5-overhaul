"""Windows Job/resource protection reused from reviewed Civ5 supervisors.

Structures/resources: playable-3d-da0f7ab-build-01 supervisor 603804a3...
Ownership functions: astra-focus-fixture-build-20261102; live handles, not PID kills.
This module does not launch anything on import.
"""
import ctypes as c
import ctypes.wintypes as w
import csv
import os
import pathlib
import shutil
import subprocess
import time

MINC=6*1024**3
MINDC=30*1024**3
MINDD=100*1024**3
k = ps = None

BLOCKED = {'cdb.exe', 'windbg.exe', 'client.exe', 'civilizationv.exe',
           'civilizationv_dx11.exe', 'civilizationv_tablet.exe', 'civ5host64.exe',
           'civ5host.exe', 'civ5-runtime.exe', 'civ5-runtime64.exe', 'clang-cl.exe',
           'lld-link.exe', 'c4l-idle-live.exe', 'c6y-live-harness.exe', 'harness.exe'}


def initialize():
    global k, ps
    if os.name != 'nt':
        raise RuntimeError('The delivery executor requires Windows Job Objects')
    if k is not None:
        return
    k = c.WinDLL('kernel32', use_last_error=True)
    ps = c.WinDLL('psapi', use_last_error=True)
    k.CreateJobObjectW.argtypes = [c.c_void_p, w.LPCWSTR]
    k.CreateJobObjectW.restype = w.HANDLE
    k.OpenJobObjectW.argtypes = [w.DWORD, w.BOOL, w.LPCWSTR]
    k.OpenJobObjectW.restype = w.HANDLE
    k.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
    k.QueryInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD)]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    k.GetCurrentProcess.restype = w.HANDLE
    k.CloseHandle.argtypes = [w.HANDLE]
    k.CreateMutexW.argtypes = [c.c_void_p, w.BOOL, w.LPCWSTR]
    k.CreateMutexW.restype = w.HANDLE
    ps.GetPerformanceInfo.argtypes = [c.POINTER(PERF), w.DWORD]


def process_identity(pid):
    """None means gone; access/identity uncertainty is an error, never 'gone'."""
    initialize()
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.OpenProcess.restype = w.HANDLE
    k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    k.GetProcessTimes.argtypes = [w.HANDLE, c.POINTER(w.FILETIME), c.POINTER(w.FILETIME),
                                c.POINTER(w.FILETIME), c.POINTER(w.FILETIME)]
    handle = k.OpenProcess(0x101000, False, pid)
    if not handle:
        if c.get_last_error() == 87:
            return None
        raise OSError(c.get_last_error(), 'Cannot establish process identity')
    try:
        wait = k.WaitForSingleObject(handle, 0)
        if wait == 0:
            return None
        if wait != 258:
            raise RuntimeError('Unknown process lifetime')
        created, exited, kernel, user = (w.FILETIME() for _ in range(4))
        if not k.GetProcessTimes(handle, c.byref(created), c.byref(exited), c.byref(kernel), c.byref(user)):
            raise OSError(c.get_last_error(), 'Cannot read process creation time')
        return {'pid': pid, 'creation_filetime': (created.dwHighDateTime << 32) | created.dwLowDateTime}
    finally:
        k.CloseHandle(handle)


def observe(owner):
    """Read-only recovery: a timeout never authorizes another execution."""
    current = process_identity(owner['pid'])
    if current == {key: owner[key] for key in ('pid', 'creation_filetime')}:
        return 'RUNNING'
    initialize()
    job = k.OpenJobObjectW(4, False, owner['job'])  # query only
    if job:
        try:
            if owned_pids(k, job):
                return 'OWNED_PROCESSES_REMAIN'
        finally:
            k.CloseHandle(job)
    elif c.get_last_error() != 2:
        raise OSError(c.get_last_error(), 'Unknown job state')
    return 'OWNER_GONE_NO_CHILDREN'


class WindowsJob:
    """One fixed workload, inherited job ownership, kill-on-close recovery."""

    def __init__(self, run_id, sample= None, conflicts=None):
        initialize()
        self.sample = sample or resources
        self.conflict_probe = conflicts
        self.process_observations = []
        self.mutex = k.CreateMutexW(None, True, 'Local\\Civ5TooltipDelivery')
        if not self.mutex or c.get_last_error() == 183:
            if self.mutex:
                k.CloseHandle(self.mutex)
            raise RuntimeError('Another delivery supervisor owns the workload')
        self.name = 'Local\\Civ5TooltipDelivery-' + run_id
        self.job = k.CreateJobObjectW(None, self.name)
        if not self.job or c.get_last_error() == 183:
            raise RuntimeError('Existing job requires observation, not restart')
        info = EXT()
        info.BasicLimitInformation.LimitFlags = 0x2100
        info.ProcessMemoryLimit = 8 * 1024**3
        if not (k.SetInformationJobObject(self.job, 9, c.byref(info), c.sizeof(info)) and
                k.AssignProcessToJobObject(self.job, k.GetCurrentProcess())):
            raise OSError(c.get_last_error(), 'Cannot establish owned job')

    def owner(self):
        return dict(process_identity(os.getpid()), job=self.name)

    def conflicts(self, phase):
        if self.conflict_probe is not None:
            return self.conflict_probe()
        def blocked_rows():
            task = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, check=True)
            return [row for row in csv.reader(task.stdout.splitlines()) if len(row) > 1 and row[0].lower() in BLOCKED]
        classified = []
        for row in blocked_rows():
            pid = int(row[1])
            try:
                member = live_job_membership(k, self.job, pid)
            except OSError as error:
                observation = dict(pid=pid, name=row[0], error=str(error), observed_unix=time.time(), outcome='identity unknown')
                self.process_observations.append(observation)
                if error.errno != 5:
                    raise
                observation['fresh_blocked_pid_present'] = any(int(fresh[1]) == pid for fresh in blocked_rows())
                if observation['fresh_blocked_pid_present']:
                    raise
                # A vanished tasklist row alone cannot clear an inaccessible or reused live PID.
                try:
                    member = live_job_membership(k, self.job, pid)
                except OSError as recheck:
                    observation['recheck_error'] = str(recheck)
                    raise
                observation['recheck_membership'] = member
                if member is not None:
                    raise error
                observation['outcome'] = 'stale entry confirmed absent; live handle probe proved gone'
            classified.append((row, member))
        if any(member is False for _, member in classified):
            return 'foreign workload appeared'
        owned = [row[0].lower() for row, member in classified if member is True]
        if phase == 'build' and (len(owned) > 1 or any(name not in {'clang-cl.exe', 'lld-link.exe'} for name in owned)):
            return 'unexpected owned build process'
        if phase in {'prep', 'gate-prep'} and owned:
            return 'native process during preparation'
        if phase not in {'build', 'prep', 'gate-prep'} and (len(owned) > 1 or any(name != 'client.exe' for name in owned)):
            return 'owned non-client or multiple native processes during gate'
        return None

    def run(self, command, cwd, env, directory, deadline, paused, storage_ok, phase):
        directory = pathlib.Path(directory)
        self.process_observations = []
        samples, reason, proc = [], None, None
        started = time.monotonic()
        try:
            if paused():
                raise RuntimeError('owner pause')
            if not allowed(self.sample()) or not storage_ok():
                raise RuntimeError('resource preflight failed')
            conflict = self.conflicts(phase)
            if conflict:
                raise RuntimeError(conflict)
            with (directory / 'stdout.txt').open('xb') as stdout, (directory / 'stderr.txt').open('xb') as stderr:
                # Last check before creation; a concurrent pause is caught by the first monitor sample.
                if paused():
                    raise RuntimeError('owner pause')
                proc = subprocess.Popen(command, cwd=cwd, env=env, stdout=stdout, stderr=stderr,
                                        creationflags=subprocess.CREATE_NO_WINDOW)
                child = process_identity(proc.pid)
                next_scan = 0
                while True:
                    sample = self.sample()
                    info = EXT()
                    returned = w.DWORD()
                    if not k.QueryInformationJobObject(self.job, 9, c.byref(info), c.sizeof(info), c.byref(returned)):
                        raise RuntimeError('job resource observation failed')
                    elapsed = time.monotonic() - started
                    samples.append([elapsed, *sample, info.PeakProcessMemoryUsed, info.PeakJobMemoryUsed])
                    if paused():
                        reason = 'owner pause'
                    elif not allowed(sample) or not storage_ok():
                        reason = 'resource limit'
                    elif elapsed > deadline:
                        reason = 'deadline exceeded'
                    elif elapsed >= next_scan:
                        reason = self.conflicts(phase)
                        next_scan = elapsed + 2
                    if reason or proc.poll() is not None:
                        break
                    time.sleep(.1)
            if reason:
                stop_owned(k, self.job)
            code = proc.wait(timeout=15)
        except BaseException as error:
            reason = reason or str(error)
            stop_owned(k, self.job)
            code = proc.wait(timeout=15) if proc else None
            child = None
        # An exited parent does not prove its descendants exited.
        if owned_pids(k, self.job):
            reason = reason or 'owned descendants remained'
            stop_owned(k, self.job)
        if owned_pids(k, self.job):
            raise RuntimeError('owned stop unconfirmed')
        with (directory / 'resources.csv').open('x', newline='', encoding='utf8') as handle:
            writer = csv.writer(handle)
            writer.writerow(['elapsed_s', 'commit_used', 'commit_limit', 'physical_available',
                             'c_free', 'd_free', 'peak_process', 'peak_job'])
            writer.writerows(samples)
        return {'exit': code, 'stop_reason': reason, 'child': child, 'elapsed_s': time.monotonic() - started,
                'samples': len(samples), 'owned_children_gone': True, 'process_observations': self.process_observations}

class BASIC(c.Structure):

 _fields_=[('PerProcessUserTimeLimit',c.c_longlong),('PerJobUserTimeLimit',c.c_longlong),('LimitFlags',w.DWORD),('MinimumWorkingSetSize',c.c_size_t),('MaximumWorkingSetSize',c.c_size_t),('ActiveProcessLimit',w.DWORD),('Affinity',c.c_size_t),('PriorityClass',w.DWORD),('SchedulingClass',w.DWORD)]

class IO(c.Structure):_fields_=[(n,c.c_ulonglong) for n in ('ReadOperationCount','WriteOperationCount','OtherOperationCount','ReadTransferCount','WriteTransferCount','OtherTransferCount')]

class EXT(c.Structure):_fields_=[('BasicLimitInformation',BASIC),('IoInfo',IO),('ProcessMemoryLimit',c.c_size_t),('JobMemoryLimit',c.c_size_t),('PeakProcessMemoryUsed',c.c_size_t),('PeakJobMemoryUsed',c.c_size_t)]

class PERF(c.Structure):_fields_=[('cb',w.DWORD)]+[(n,c.c_size_t) for n in ('CommitTotal','CommitLimit','CommitPeak','PhysicalTotal','PhysicalAvailable','SystemCache','KernelTotal','KernelPaged','KernelNonpaged','PageSize')]+[(n,w.DWORD) for n in ('HandleCount','ProcessCount','ThreadCount')]

def system():

 p=PERF();p.cb=c.sizeof(p);assert ps.GetPerformanceInfo(c.byref(p),p.cb);return p.CommitTotal*p.PageSize,p.CommitLimit*p.PageSize,p.PhysicalAvailable*p.PageSize

def resources():
 u,l,p=system();return u,l,p,shutil.disk_usage('C:/').free,shutil.disk_usage('D:/').free

def allowed(x):return x[1]-x[0]>=MINC and x[3]>=MINDC and x[4]>=MINDD

class JobPids(c.Structure):
 _fields_=[('assigned',w.DWORD),('count',w.DWORD),('pids',c.c_size_t*1024)]

def owned_pids(k,job):
 pids=JobPids();returned=w.DWORD();assert k.QueryInformationJobObject(job,3,c.byref(pids),c.sizeof(pids),c.byref(returned)) and pids.assigned==pids.count
 return set(pids.pids[:pids.count])-{os.getpid()}

def live_job_membership(k,job,pid):
 # Resolve ownership from a live process handle, never from a stale job snapshot.
 k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];k.OpenProcess.restype=w.HANDLE;k.IsProcessInJob.argtypes=[w.HANDLE,w.HANDLE,c.POINTER(w.BOOL)];k.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD];k.WaitForSingleObject.restype=w.DWORD
 handle=k.OpenProcess(0x101000,False,pid)
 if not handle:
  if c.get_last_error()==87:return None
  raise OSError(c.get_last_error(), 'cannot query process '+str(pid))
 try:
  def exited():
   wait=k.WaitForSingleObject(handle,0)
   if wait not in (0,258):raise RuntimeError('cannot check process lifetime for '+str(pid))
   return wait==0
  if exited():return None
  member=w.BOOL()
  if not k.IsProcessInJob(handle,job,c.byref(member)):
   if exited():return None
   raise RuntimeError('cannot determine job membership for '+str(pid))
  if exited():return None
  return bool(member.value)
 finally:k.CloseHandle(handle)

def stop_owned(k,job):
 # Never terminate the supervisor or a process outside this exact job.
 k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];k.OpenProcess.restype=w.HANDLE;k.IsProcessInJob.argtypes=[w.HANDLE,w.HANDLE,c.POINTER(w.BOOL)];k.TerminateProcess.argtypes=[w.HANDLE,w.UINT];k.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD];k.WaitForSingleObject.restype=w.DWORD
 deadline=time.monotonic()+15;terminated=[]
 while True:
  pids=owned_pids(k,job)
  if not pids:return terminated
  if time.monotonic()>=deadline:raise RuntimeError('owned job processes did not exit before deadline: '+repr(sorted(pids)))
  for pid in sorted(pids):
   handle=k.OpenProcess(0x101001,False,pid)
   if not handle:
    if pid not in owned_pids(k,job):continue
    raise RuntimeError('cannot open owned process '+str(pid))
   try:
    member=w.BOOL();assert k.IsProcessInJob(handle,job,c.byref(member)) and member.value,'process no longer owned'
    if k.WaitForSingleObject(handle,0)==0:continue
    if not k.TerminateProcess(handle,1):
     error=c.get_last_error();wait=k.WaitForSingleObject(handle,1000)
     if wait!=0:raise RuntimeError('owned process termination failed: pid='+str(pid)+' error='+str(error)+' wait='+str(wait))
     continue
    terminated.append(pid);wait=k.WaitForSingleObject(handle,1000);assert wait in (0,258),'owned process wait failed'
   finally:k.CloseHandle(handle)
  time.sleep(.05)
