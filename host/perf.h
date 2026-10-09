#pragma once
#include <windows.h>

// Opt-in measurement only; never enters snapshots or their semantic projection.
inline bool perfEnabled() {
    static int enabled = -1;
    if (enabled < 0) { char value[2]; enabled = GetEnvironmentVariableA("CIV5_R7_PERF", value, 2) == 1 && value[0] == '1'; }
    return enabled != 0;
}
inline double perfNow() {
    LARGE_INTEGER counter, frequency;
    QueryPerformanceCounter(&counter); QueryPerformanceFrequency(&frequency);
    return (double)counter.QuadPart / (double)frequency.QuadPart;
}
