"""myjob.py <pid>... -> say whether each pid is in the job object of THIS process (QueryInformationJobObject with NULL)."""
import ctypes, sys
k = ctypes.windll.kernel32


class L(ctypes.Structure):
    _fields_ = [('assigned', ctypes.c_ulong), ('listed', ctypes.c_ulong), ('ids', ctypes.c_size_t * 4096)]


buf = L()
ok = k.QueryInformationJobObject(None, 3, ctypes.byref(buf), ctypes.sizeof(buf), None)  # JobObjectBasicProcessIdList
mine = set(buf.ids[:buf.listed]) if ok else set()
print('my job has', buf.listed if ok else 'NO JOB', 'processes')
for a in sys.argv[1:]:
    print(a, 'in MY job:', int(a) in mine)
