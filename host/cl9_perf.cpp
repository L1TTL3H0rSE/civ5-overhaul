// Included in r1_journal.cpp so host interfaces and the shared call writer
// attribute nested work to the same counters, without native gameplay hooks.
#include "cl9_perf.h"

namespace cl9perf {
struct Total { double inclusive, self; unsigned __int64 calls; };
static Total totals[Count] = {};
static Scope* current = NULL;

void Scope::start() {
    parent=current; started=perfNow(); current=this;
}
void Scope::finish() {
    double elapsed=perfNow()-started;
    totals[phase].inclusive+=elapsed;
    totals[phase].self+=elapsed-children;
    ++totals[phase].calls;
    current=parent;
    if (parent) parent->children+=elapsed;
}
void journal(double seconds) {
    totals[Journal].inclusive+=seconds; totals[Journal].self+=seconds; ++totals[Journal].calls;
    if (current) current->children+=seconds;
}
void reset() {
    // Existing callers reset only outside native calls, before a run or at close.
    if (!current) memset(totals,0,sizeof totals);
}
std::string json() {
    const char* names[]={"native_update","host_interfaces","base_lua_hooks","attached_lua_hooks",
        "ai_progress","snapshot","observation","legal_commands","call_journal"};
    std::string result="{";
    for (int i=0;i<Count;++i) {
        char row[256];
        sprintf(row,"%s\"%s\":{\"inclusive_seconds\":%.9f,\"self_seconds\":%.9f,\"calls\":%I64u}",
            i?",":"",names[i],totals[i].inclusive,totals[i].self,totals[i].calls);
        result+=row;
    }
    return result+"}";
}
}
