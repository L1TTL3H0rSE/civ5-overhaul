// Decision 113: cooperative floor checks inside our running process only.
#include <ctime>
static void cl12RunningMemoryGate() {
    if(!getenv("CIV5_CL12_ROOT")) return;
    static DWORD checked=0;
    if(checked && GetTickCount()-checked<60000) return;
    for(;;) {
        FILE* pipe=_popen("powershell -NoProfile -Command \"(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })\"","r");
        if(!pipe) throw std::runtime_error("CL12 running memory query failed to start");
        char text[128]={0};bool read=fgets(text,sizeof text,pipe)!=NULL;int code=_pclose(pipe);
        for(char* p=text;*p;++p) if(*p==',') *p='.';
        double free=0;
        if(!read || code || sscanf(text,"%lf",&free)!=1 || free<0)
            throw std::runtime_error("CL12 running memory query failed");
        int wait=free>=1024?0:60;
        FILE* log=fopen((std::string(g.arg("out"))+"/running-memory-gates.jsonl").c_str(),"ab");
        if(!log) throw std::runtime_error("CL12 running memory log failed");
        int written=fprintf(log,"{\"command\":\"CL12 running process\",\"pid\":%lu,\"time\":%.0f,\"free_commit_mb\":%.3f,\"minimum_mb\":1024,\"wait_seconds\":%d}\n",
            GetCurrentProcessId(),double(time(NULL)),free,wait);
        int closed=fclose(log);
        if(written<0 || closed) throw std::runtime_error("CL12 running memory log write failed");
        checked=GetTickCount();
        if(!wait) return;
        fprintf(stderr,"CL12 running memory %.1f MB; WAIT 60 s\n",free);Sleep(60000);
    }
}
