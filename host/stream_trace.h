#pragma once

#ifdef CIV5_HOST_X64
static void traceX64Callers(FILE* output, size_t dllBase, size_t dllSize) {
    void* frames[32];
    USHORT count = CaptureStackBackTrace(0, 32, frames, NULL);
    unsigned found = 0;
    for (USHORT i = 0; i < count && found < 4; ++i) {
        size_t address = (size_t)frames[i];
        if (address >= dllBase + 0x1000 && address < dllBase + dllSize)
            fprintf(output, found++ ? ",%llx" : "%llx", (unsigned long long)(address - dllBase));
    }
}
#endif
