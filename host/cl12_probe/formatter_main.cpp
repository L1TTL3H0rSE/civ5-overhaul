// Library-only test of the exact r1_closed_data object; no gamecore is loaded.
#include "CvGameCoreDLLPCH.h"
#include "../r1_journal.h"
extern "C" const char* Civ5CL12StringProbe(const char*,const char*);
int main(int argc,char** argv) {
    if(argc!=4 || GetModuleHandleA("CvGameCore_Expansion2.dll")) return 2;
    SetErrorMode(SEM_FAILCRITICALERRORS|SEM_NOGPFAULTERRORBOX);
    SetEnvironmentVariableA("CIV5_CL12_READ_LAB","1");
    Database::Connection db;
    if(!db.Open(argv[1],Database::OPEN_READONLY) || !Localization::Initialize(NULL,db,"Languages","en_US",false)) return 3;
    const char* value=Civ5CL12StringProbe(argv[2],argv[3]);
    if(!value) return 4;
    printf("%s",value);return 0;
}
