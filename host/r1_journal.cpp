// No engine state or static C++ objects: also usable during DLL static initialization.
#include <windows.h>
#include <cstdio>
#include <cstring>
#include "r1_journal.h"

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

static void record(const char* event, const char* symbol, const char* args) {
    char path[32768];
    DWORD n = GetEnvironmentVariableA("CIV5_R1_JOURNAL", path, sizeof path);
    if (!n) return; // --db-read is a separate database-only control.
    if (n >= sizeof path) TerminateProcess(GetCurrentProcess(), 74);
    HANDLE file = CreateFileA(path, FILE_APPEND_DATA, FILE_SHARE_READ, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) TerminateProcess(GetCurrentProcess(), 74);
    char line[65536];
    // Symbols are C++ names supplied by the build, never caller-controlled JSON.
    int length = _snprintf(line, sizeof line, "{\"event\":\"%s\",\"symbol\":\"%s\",\"args\":%s}\n", event, symbol, args);
    DWORD wrote = 0;
    if (length < 0 || !WriteFile(file, line, length, &wrote, NULL) || wrote != (DWORD)length || !FlushFileBuffers(file))
        TerminateProcess(GetCurrentProcess(), 74);
    CloseHandle(file);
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
