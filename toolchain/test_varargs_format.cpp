// Calls VP's real CvString::format the way DllMain does, to see how clang-cl passes the variadic arguments.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include "CvString.h"

__declspec(noinline) void startup()
{
    CvString sMsg;
    CvString::format(sMsg, "%s - Startup (Version %u%s - Build %s %s%s)", "Community Patch", (unsigned)151, "", __DATE__, __TIME__, "");
    printf("%s\n", sMsg.c_str());
}

int main()
{
    startup();
    return 0;
}
