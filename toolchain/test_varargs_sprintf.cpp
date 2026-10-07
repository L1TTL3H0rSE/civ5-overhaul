#include <cstdio>
#include <cstring>
__declspec(noinline) void remap(const char* name, int id)
{
    char buf[256];
    sprintf_s(buf, "%s remapped to %d", name, id);   // VC9 header template wrapper over vsprintf_s
    printf("%s\n", buf);
}
int main() { remap("Unit", 7); return 0; }
