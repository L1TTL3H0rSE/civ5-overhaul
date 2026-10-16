// No engine state or static C++ objects: also usable during DLL static initialization.
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <map>
#include "r1_journal.h"
#include "perf.h"
#include "cl9_perf.cpp"

std::string r1_quote(const char* text) {
    if (!text) return "null";
    std::string out = "\"";
    for (size_t i = 0; text[i] && i < 4095; ++i) {
        unsigned char c = text[i];
        if (c == '"' || c == '\\') { out += '\\'; out += c; }
        else if (c < 32) { char hex[7]; sprintf(hex, "\\u%04x", c); out += hex; }
        else out += c;
    }
    return out + "\"";
}

// Explicit opt-in: snapshot SUMMARY only at host/core open. Legacy callers still
// consult their environment on every call, and close resets the cached generation.
static int fixedSummary = -1;
void r1_journal_configure() {
    char fast[2],mode[2];fixedSummary=-1;
    if(GetEnvironmentVariableA("CIV5_CL9_FAST_JOURNAL",fast,2)==1 && fast[0]=='1') {
        DWORD size=GetEnvironmentVariableA("CIV5_R1_JOURNAL_SUMMARY",mode,2);
        fixedSummary=size==1 && (mode[0]=='1' || mode[0]=='2')?mode[0]-'0':0;
    }
}
static int persistent = -1;
static HANDLE kept = INVALID_HANDLE_VALUE;
static void write_record(const char* event, const char* symbol, const char* args) {
    if (persistent < 0) {
        char value[2];
        persistent = GetEnvironmentVariableA("CIV5_R1_JOURNAL_PERSISTENT", value, 2) == 1 && value[0] == '1';
    }
    HANDLE file = kept;
    if (file == INVALID_HANDLE_VALUE) {
        char path[32768];
        DWORD n = GetEnvironmentVariableA("CIV5_R1_JOURNAL", path, sizeof path);
        if (!n) return; // --db-read is a separate database-only control.
        if (n >= sizeof path) TerminateProcess(GetCurrentProcess(), 74);
        file = CreateFileA(path, FILE_APPEND_DATA, FILE_SHARE_READ, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (file == INVALID_HANDLE_VALUE) TerminateProcess(GetCurrentProcess(), 74);
        if (persistent) kept = file; // Opt-in fixed destination; Windows closes the handle on process exit.
    }
    char line[65536];
    // Symbols are C++ names supplied by the build, never caller-controlled JSON.
    int length = _snprintf(line, sizeof line, "{\"event\":\"%s\",\"symbol\":\"%s\",\"args\":%s}\n", event, symbol, args);
    DWORD wrote = 0;
    if (length < 0 || !WriteFile(file, line, length, &wrote, NULL) || wrote != (DWORD)length || (!strcmp(event, "unsupported") && !FlushFileBuffers(file)))
        TerminateProcess(GetCurrentProcess(), 74);
    if (!persistent) CloseHandle(file);
}

struct Summary {
    std::map<std::string, unsigned __int64> counts;
    unsigned __int64 calls, orderHash;
    Summary() : calls(0), orderHash(14695981039346656037ULL) {}
};
static volatile LONG owner = 0;
static Summary* summary = NULL;

static void flush_summary(Summary& summary) {
    if (!summary.calls) return;
    char number[160];
    sprintf(number, "{\"calls\":%I64u,\"ordered_fnv1a64\":\"%016I64x\",\"counts\":{", summary.calls, summary.orderHash);
    std::string args(number);
    for (std::map<std::string, unsigned __int64>::const_iterator i = summary.counts.begin(); i != summary.counts.end(); ++i) {
        if (i != summary.counts.begin()) args += ',';
        sprintf(number, ":%I64u", i->second);
        args += r1_quote(i->first.c_str()) + number;
    }
    args += "}}";
    write_record("summary", "r1.library_calls", args.c_str());
    summary.counts.clear(); summary.calls = 0; summary.orderHash = 14695981039346656037ULL;
}

// Exported by the host: host and VP must flush the same pending calls before any refusal.
static void record_impl(const char* event, const char* symbol, const char* args) {
    char mode[2]={0,0};
    if(fixedSummary>=0) mode[0]=(char)('0'+fixedSummary);
    else if(GetEnvironmentVariableA("CIV5_R1_JOURNAL_SUMMARY",mode,sizeof mode)!=1) mode[0]=0;
    bool compact=mode[0]=='1' || mode[0]=='2';
    if (!compact) { write_record(event, symbol, args); return; }
    LONG thread = (LONG)GetCurrentThreadId();
    LONG previous = InterlockedCompareExchange(&owner, thread, 0);
    if (previous && previous != thread) {
        write_record("unsupported", "r1.journal.summary.multiple_threads", "[]");
        TerminateProcess(GetCurrentProcess(), 78);
    }
    // Lazy process-lifetime state also works before DLL static initialization has completed.
    if (!summary) summary = new Summary;
    if (!strcmp(event, "call") && !strcmp(args, "[]") &&
        (mode[0] == '2' || !strncmp(symbol, "Database::", 10) || !strncmp(symbol, "FLua::", 6) || !strncmp(symbol, "FDataStream::", 13) || !strcmp(symbol, "FCRC::Calc"))) {
        ++summary->counts[symbol]; ++summary->calls;
        for (const unsigned char* c = (const unsigned char*)symbol;; ++c) {
            summary->orderHash ^= *c; summary->orderHash *= 1099511628211ULL;
            if (!*c) break;
        }
        if (summary->calls == 65536) flush_summary(*summary);
    } else {
        flush_summary(*summary);
        write_record(event, symbol, args);
    }
}

static double journalSeconds[5] = {};
static unsigned __int64 journalCalls[5] = {};
void r1_perf_reset() {
    cl9perf::reset();
    memset(journalSeconds, 0, sizeof journalSeconds);
    memset(journalCalls, 0, sizeof journalCalls);
}
std::string r1_perf_json() {
    const char* names[] = {"database", "lua", "localization", "fireworks", "other"};
    std::string result = "{";
    for (int i = 0; i < 5; ++i) {
        char row[160];
        sprintf(row, "%s\"%s\":{\"seconds\":%.9f,\"calls\":%I64u}", i ? "," : "", names[i], journalSeconds[i], journalCalls[i]);
        result += row;
    }
    return result + "}";
}
extern "C" void r1_record(const char* event, const char* symbol, const char* args) {
    if (!perfEnabled()) { record_impl(event, symbol, args); return; }
    int group = !strncmp(symbol, "Database::", 10) ? 0 : !strncmp(symbol, "FLua::", 6) ? 1 :
        !strncmp(symbol, "Localization::", 14) ? 2 : symbol[0] == 'F' ? 3 : 4;
    double started = perfNow();
    record_impl(event, symbol, args);
    double elapsed=perfNow()-started;
    journalSeconds[group] += elapsed;
    cl9perf::journal(elapsed);
    ++journalCalls[group];
}

static void record(const char* event, const char* symbol, const char* args) {
    typedef void (*Writer)(const char*, const char*, const char*);
    static Writer writer = (Writer)GetProcAddress(GetModuleHandleA(NULL), "r1_record");
    if (!writer) {
        HMODULE core = GetModuleHandleA("civ5core64.dll");
        if (core) writer = (Writer)GetProcAddress(core, "r1_record");
    }
    (writer ? writer : r1_record)(event, symbol, args);
}

void r1_journal_close() {
    if (summary) { flush_summary(*summary); delete summary; summary = NULL; }
    if (kept != INVALID_HANDLE_VALUE) { CloseHandle(kept); kept = INVALID_HANDLE_VALUE; }
    persistent = -1; owner = 0; fixedSummary = -1;
    r1_perf_reset();
}

void r1_call(const char* symbol, const char* args) { record("call", symbol, args); }
__declspec(noreturn) void r1_unsupported(const char* symbol, const char* args) {
    record("unsupported", symbol, args);
    fprintf(stderr, "unsupported: %s %s\n", symbol, args);
    fflush(stderr);
    TerminateProcess(GetCurrentProcess(), 78); // No DllMain/dtors after an unsupported operation.
    __assume(0);
}

extern "C" __declspec(noreturn) void r1_abort_abi(const char* symbol, const char* kinds, const unsigned __int64* captured) {
    char args[4096] = "[", raw[4096] = "[";
    const unsigned __int64* stack = (const unsigned __int64*)captured[8];
    for (size_t i = 0; kinds[i]; ++i) {
        unsigned __int64 bits = i < 4 ? captured[i + ((kinds[i] == 'f' || kinds[i] == 'd') ? 4 : 0)] : stack[i - 4];
        char value[128], rawValue[32];
        sprintf(rawValue, "%s\"%016I64x\"", i ? "," : "", bits);
        strcat(raw, rawValue);
        if (i) strcat(args, ",");
        switch (kinds[i]) {
            case 'p': strcpy(value, bits ? "\"non-null pointer\"" : "null"); break;
            case 'b': strcpy(value, (bits & 255) ? "true" : "false"); break;
            case 'i': sprintf(value, "%d", (int)bits); break;
            case 'u': sprintf(value, "%u", (unsigned)bits); break;
            case 'c': sprintf(value, "%d", (signed char)bits); break;
            case 'h': sprintf(value, "%d", (short)bits); break;
            case 'B': sprintf(value, "%u", (unsigned char)bits); break;
            case 'H': sprintf(value, "%u", (unsigned short)bits); break;
            case 's': sprintf(value, "%I64d", (__int64)bits); break;
            case 'q': sprintf(value, "%I64u", bits); break;
            // Hex preserves NaN/Inf and exact floating-point arguments in valid JSON.
            case 'f': sprintf(value, "\"float-bits:%08x\"", (unsigned)bits); break;
            case 'd': sprintf(value, "\"double-bits:%016I64x\"", bits); break;
            default: TerminateProcess(GetCurrentProcess(), 74);
        }
        if (strlen(args) + strlen(value) + 2 >= sizeof args || strlen(raw) + 34 >= sizeof raw)
            TerminateProcess(GetCurrentProcess(), 74);
        strcat(args, value);
    }
    strcat(args, "]"); strcat(raw, "]");
    // Raw pointer addresses are diagnostic only, excluded from the repeatability contract.
    char path[32768];
    DWORD n = GetEnvironmentVariableA("CIV5_R1_JOURNAL", path, sizeof path - 5);
    if (n && n < sizeof path - 5) {
        strcat(path, ".raw");
        FILE* f = fopen(path, "ab");
        if (!f || fprintf(f, "{\"symbol\":\"%s\",\"abi_slots\":%s}\n", symbol, raw) < 0 || fclose(f))
            TerminateProcess(GetCurrentProcess(), 74);
    }
    r1_unsupported(symbol, args);
}
