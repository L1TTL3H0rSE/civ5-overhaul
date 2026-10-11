#include "common.h"
#include "sv_gate.h"
#include <ctime>
namespace c3 {
void svDiskGate(const char *operation) {
    for (;;) {
        FILE *pipe=_popen("powershell -NoProfile -Command \"[math]::Round((Get-PSDrive C).Free/1GB,1)\"","r");
        require(pipe!=NULL,"C6 disk gate query start");
        char buffer[256]={0};bool read=fgets(buffer,sizeof(buffer),pipe)!=NULL;
        int status=_pclose(pipe);require(read && status==0,"C6 disk gate query failed");
        for (size_t i=0;buffer[i];++i) if (buffer[i]==',') buffer[i]='.';
        double free=0;require(sscanf(buffer,"%lf",&free)==1 && free>=0,"invalid C: free-space result");
        int wait=free>=10 ? 0 : 60;
        J row=J::object();row["command"]=operation;row["time"]=(double)time(NULL);
        row["free_c_gb"]=free;row["wait_seconds"]=wait;
        FILE *log=fopen("client/out/disk-gates.jsonl","ab");require(log!=NULL,"C6 disk gate log");
        std::string line=row.dump()+"\n";bool written=fwrite(line.data(),1,line.size(),log)==line.size();
        int closed=fclose(log);require(written && closed==0,"C6 disk gate log write");
        fprintf(stderr,"DISK %s: %.1f GB on C:; %s\n",operation,free,wait ? "WAIT 60 s" : "PASS");
        if (!wait) return;
        Sleep(60000);
    }
}
}
