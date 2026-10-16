// Positive journal controls only: no unsupported exits, process termination or cleanup.
#include "../r1_journal.h"
#include <cstring>

extern "C" void r1_record(const char*, const char*, const char*);
extern void r1_journal_configure();

int main() {
    r1_journal_configure();
    for (int i=0; i<65537; ++i) r1_call("Database::Step");
    for (int i=0; i<7; ++i) r1_call("Localization::Lookup");
    char mutableSymbol[32]="Database::Step";
    r1_call(mutableSymbol);
    strcpy(mutableSymbol,"Database::Reset");
    r1_call(mutableSymbol);
    strcpy(mutableSymbol,"Database::Step");
    r1_call(mutableSymbol,"[3]");
    for (int i=0; i<65537; ++i) r1_call("FLua::Get");
    r1_record("notice","fixture.done","[]");
    r1_journal_close();
    return 0;
}
