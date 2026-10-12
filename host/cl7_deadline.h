// Opt-in regression telemetry; the turn deadline and its failure paths stay unchanged.
#include <psapi.h>
struct Cl7Deadline {
    const char* path;
    FILETIME idle, kernel, user;
    DWORD sampled;
    Cl7Deadline() : path(getenv("CIV5_CL7_DEADLINE_LOG")), sampled(GetTickCount()) {
        if(path && *path) GetSystemTimes(&idle,&kernel,&user);
    }
    static unsigned __int64 ticks(const FILETIME& value) { return ((unsigned __int64)value.dwHighDateTime<<32)|value.dwLowDateTime; }
    void sample(bool failed,int turn,DWORD elapsed,DWORD limit) {
        if(!path || !*path) return;
        FILETIME nextIdle,nextKernel,nextUser; DWORD now=GetTickCount();
        if(!GetSystemTimes(&nextIdle,&nextKernel,&nextUser)) return;
        if(failed) {
            unsigned __int64 total=ticks(nextKernel)-ticks(kernel)+ticks(nextUser)-ticks(user),rest=ticks(nextIdle)-ticks(idle);
            double cpu=total?100.0*(double)(total>rest?total-rest:0)/(double)total:0;
            PERFORMANCE_INFORMATION info={}; info.cb=sizeof(info);
            HMODULE module=LoadLibraryA("psapi.dll");
            typedef BOOL (WINAPI *ReadPerformance)(PPERFORMANCE_INFORMATION,DWORD);
            ReadPerformance read=module?(ReadPerformance)GetProcAddress(module,"GetPerformanceInfo"):NULL;
            bool measured=read && read(&info,sizeof(info));
            double freeCommit=measured?(double)(info.CommitLimit-info.CommitTotal)*(double)info.PageSize/1048576.0:-1;
            if(module) FreeLibrary(module);
            SYSTEMTIME utc; GetSystemTime(&utc);
            FILE* file=fopen(path,"ab");
            if(file) {
                fprintf(file,"{\"utc\":\"%04u-%02u-%02uT%02u:%02u:%02u.%03uZ\",\"pid\":%lu,\"turn\":%d,\"elapsed_ms\":%lu,\"limit_ms\":%lu,\"free_commit_mb\":%.3f,\"memory_measured\":%s,\"cpu_busy_percent\":%.3f,\"cpu_interval_ms\":%lu}\n",
                    utc.wYear,utc.wMonth,utc.wDay,utc.wHour,utc.wMinute,utc.wSecond,utc.wMilliseconds,
                    GetCurrentProcessId(),turn,elapsed,limit,freeCommit,measured?"true":"false",cpu,now-sampled);
                fclose(file);
            }
        }
        idle=nextIdle; kernel=nextKernel; user=nextUser; sampled=now;
    }
};
