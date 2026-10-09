#include <windows.h>
#include <cstdio>
#include <lua.hpp>
#ifdef R1_PROBE_DLL
extern "C" __declspec(dllexport) void boundary(lua_State* L) {
    printf("DLL push registry\n"); fflush(stdout);
    lua_pushvalue(L,LUA_REGISTRYINDEX);
    printf("DLL setglobal REGISTRY\n"); fflush(stdout);
    lua_setglobal(L,"REGISTRY");
    printf("DLL done\n"); fflush(stdout);
}
#else
int main(int argc, char** argv) {
    if (argc!=2) return 3;
    HMODULE library=LoadLibraryA(argv[1]); if (!library) return 4;
    typedef void (*Boundary)(lua_State*);
    Boundary boundary=(Boundary)GetProcAddress(library,"boundary"); if (!boundary) return 5;
    lua_State* L=luaL_newstate(); luaL_openlibs(L);
    lua_State* T=lua_newthread(L); luaL_ref(L,LUA_REGISTRYINDEX);
    lua_newtable(T); lua_newtable(T); lua_pushvalue(T,LUA_GLOBALSINDEX);
    lua_setfield(T,-2,"__index"); lua_setmetatable(T,-2); lua_replace(T,LUA_GLOBALSINDEX);
    boundary(T);
    lua_getglobal(T,"REGISTRY"); if (!lua_istable(T,-1)) return 6;
    lua_close(L); FreeLibrary(library); return 0;
}
#endif
