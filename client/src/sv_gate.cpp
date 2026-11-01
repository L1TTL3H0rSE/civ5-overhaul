#include "common.h"
#include "sv_gate.h"
#include <ctime>
namespace c3 {
bool svDiskGateCached = false;  // C5z play: a passed check stands for 30 s (each check starts a PowerShell, ~1 s)
void svDiskGate(const char *operation) {
    static ULONGLONG passed = 0;
    if (svDiskGateCached && passed && GetTickCount64() - passed < 30000) return;
    const char *policy = getenv("CIV5_CLIENT_DISK_POLICY");
    bool useE = policy && std::string(policy) == "C4p-E";
    bool c4p = useE || (policy && std::string(policy) == "C4p-D");
    for (;;) {
        ULONGLONG queryStarted=GetTickCount64();
        FILE *pipe=_popen(useE ? "powershell -NoProfile -Command \"(Get-PSDrive C).Free/1GB; (Get-PSDrive E).Free/1GB\"" :
            "powershell -NoProfile -Command \"(Get-PSDrive C).Free/1GB; (Get-PSDrive D).Free/1GB\"","r");
        require(pipe!=NULL,"C6 disk gate query start");
        char buffer[256]={0};bool read=fgets(buffer,sizeof(buffer),pipe)!=NULL;
        char diskD[256]={0}; bool readD=fgets(diskD,sizeof(diskD),pipe)!=NULL;
        int status=_pclose(pipe);ULONGLONG queryMilliseconds=GetTickCount64()-queryStarted;
        require(read && readD && status==0,"C6 disk gate query failed");
        for (size_t i=0;buffer[i];++i) if (buffer[i]==',') buffer[i]='.';
        double free=0;require(sscanf(buffer,"%lf",&free)==1 && free>=0,"invalid C: free-space result");
        for (size_t i=0;diskD[i];++i) if (diskD[i]==',') diskD[i]='.';
        double freeD=0;require(sscanf(diskD,"%lf",&freeD)==1 && freeD>=0,"invalid D: free-space result");
        int wait=free>=(c4p ? 30 : 10) && freeD>=(c4p ? 100 : 60) ? 0 : 60;
        J row=J::object();row["command"]=operation;row["time"]=(double)time(NULL);row["query_milliseconds"]=(double)queryMilliseconds;
        row["free_c_gb"]=free;row[useE ? "free_e_gb" : "free_d_gb"]=freeD;row["wait_seconds"]=wait;
        FILE *log=fopen("client/out/disk-gates.jsonl","ab");require(log!=NULL,"C6 disk gate log");
        std::string line=row.dump()+"\n";bool written=fwrite(line.data(),1,line.size(),log)==line.size();
        int closed=fclose(log);require(written && closed==0,"C6 disk gate log write");
        fprintf(stderr,"DISK %s: C %.1f, %c %.1f GB; %s\n",operation,free,useE ? 'E' : 'D',freeD,wait ? "WAIT 60 s" : "PASS");
        if (!wait) { passed = GetTickCount64(); return; }
        Sleep(60000);
    }
}
}
