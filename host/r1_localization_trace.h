// Opt-in R9 address diagnostics, separate from the repeatable call journal.
#pragma once
#include <windows.h>
#include <cstdio>
#include <cstring>

static void r9_name_trace(const char* stage, const char* origin, const void* owner, const char* key) {
    static int enabled = -1;
    static FILE* file = NULL;
    if (enabled < 0) {
        char value[2];
        enabled = GetEnvironmentVariableA("CIV5_R9_NAME_TRACE", value, 2) == 1 && value[0] == '1';
    }
    if (!enabled) return;
    // Capture caller bytes before any diagnostic allocation or journal formatting.
    size_t length = key ? strlen(key) : 0;
    char first[65] = {};
    for (size_t i = 0; i < length && i < 32; ++i) sprintf(first + 2*i, "%02x", (unsigned char)key[i]);
    void* frames[16] = {};
    USHORT count = CaptureStackBackTrace(1, 16, frames, NULL);
    if (!file) {
        char path[32768];
        DWORD n = GetEnvironmentVariableA("CIV5_R1_JOURNAL", path, sizeof path - 16);
        if (!n) return;
        if (n >= sizeof path - 16) TerminateProcess(GetCurrentProcess(), 74);
        strcat(path, ".names.raw");
        file = fopen(path, "ab");
        if (!file) TerminateProcess(GetCurrentProcess(), 74);
    }
    if (fprintf(file, "{\"stage\":\"%s\",\"origin\":\"%s\",\"owner\":\"%p\",\"pointer\":\"%p\",\"length\":%I64u,\"first32\":\"%s\",\"stack\":[",
        stage, origin, owner, key, (unsigned __int64)length, first) < 0) TerminateProcess(GetCurrentProcess(), 74);
    for (USHORT i = 0; i < count; ++i) {
        MEMORY_BASIC_INFORMATION region = {};
        if (!VirtualQuery(frames[i], &region, sizeof region)) TerminateProcess(GetCurrentProcess(), 74);
        if (fprintf(file, "%s[\"%p\",\"%p\",\"%I64x\"]", i ? "," : "", frames[i], region.AllocationBase,
            (unsigned __int64)((char*)frames[i] - (char*)region.AllocationBase)) < 0) TerminateProcess(GetCurrentProcess(), 74);
    }
    if (fprintf(file, "]}\n") < 0 || fflush(file)) TerminateProcess(GetCurrentProcess(), 74);
}
