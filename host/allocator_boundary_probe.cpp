#include <windows.h>
#include <unordered_map>
#include <cstdio>
#include <cstdlib>
extern "C" __declspec(noreturn) void __cdecl __std_terminate(void) { abort(); }
typedef std::tr1::unordered_map<int,int> Values;
#ifdef R1_PROBE_DLL
extern "C" __declspec(dllexport) void boundary(Values* values) {
    for (int i=0;i<64;++i) { printf("insert %d\n",i); fflush(stdout); (*values)[i]=i; }
}
#else
int main(int argc, char** argv) {
    if (argc!=2) return 3;
    HMODULE library=LoadLibraryA(argv[1]); if (!library) return 4;
    typedef void (*Boundary)(Values*);
    Boundary boundary=(Boundary)GetProcAddress(library,"boundary"); if (!boundary) return 5;
    { Values values; boundary(&values); if (values.size()!=64 || values[63]!=63) return 6; }
    FreeLibrary(library); return 0;
}
#endif
