#include "mod_registry.h"
#include <cstdio>
#include <cstdlib>
extern "C" void __std_terminate() { abort(); } // clang's exception cleanup entry point on the VC90 CRT.

static void check(bool value) { if (!value) { fprintf(stderr,"registry check failed\n"); exit(1); } }
static void refuses(const std::string& text) {
    ModRegistry m; bool failed=false;
    try { m.parse(text); } catch (const std::exception&) { failed=true; }
    check(failed && !m.supplied);
}
int main(int argc, char** argv) {
    const char* id="d1b6328c-ff44-4b0d-aad7-c657f83610cd";
    const char* absent="2968ab37-29a3-4de7-8b84-ece688231e40";
    ModRegistry m; bool failed=false;
    try { m.activated(id); } catch (const std::exception&) { failed=true; }
    check(failed);
    m.parse("{\"mods\":[{\"name\":\"quote \\\" \\u00e9 \\ud83d\\ude00\",\"version\":151,\"id\":\"D1B6328C-FF44-4B0D-AAD7-C657F83610CD\"}],\"dlc\":[\"2968ab37-29a3-4de7-8b84-ece688231e40\"],\"version\":1}");
    check(m.activated(id) && m.activated("D1B6328C-FF44-4B0D-AAD7-C657F83610CD"));
    check(!m.activated(absent)); // DLC membership is distinct from activated mods.
    const char* bad[]={"{}","[]","null","{\"version\":1,\"mods\":[],\"dlc\":[],}",
        "{\"version\":1,\"mods\":[],\"dlc\":[]} trailing",
        "{\"version\":1,\"version\":1,\"mods\":[],\"dlc\":[]}",
        "{\"version\":01,\"mods\":[],\"dlc\":[]}",
        "{\"version\":2,\"mods\":[],\"dlc\":[]}",
        "{\"version\":1,\"mods\":[],\"dlc\":[\"bad-guid\"]}",
        "{\"version\":1,\"mods\":[{\"id\":\"d1b6328c-ff44-4b0d-aad7-c657f83610cd\",\"version\":1}],\"dlc\":[]}",
        "{\"version\":1,\"mods\":[{\"id\":\"d1b6328c-ff44-4b0d-aad7-c657f83610cd\",\"version\":2147483648,\"name\":\"x\"}],\"dlc\":[]}",
        "{\"version\":1,\"mods\":[{\"id\":\"d1b6328c-ff44-4b0d-aad7-c657f83610cd\",\"version\":0,\"name\":\"x\"}],\"dlc\":[]}",
        "{\"version\":1,\"mods\":[{\"id\":\"d1b6328c-ff44-4b0d-aad7-c657f83610cd\",\"version\":1,\"name\":\"\\ud800\"}],\"dlc\":[]}",
        "{\"version\":1,\"mods\":[],\"dlc\":[\"d1b6328c-ff44-4b0d-aad7-c657f83610cd\",\"D1B6328C-FF44-4B0D-AAD7-C657F83610CD\"]}"};
    for (unsigned i=0;i<sizeof bad/sizeof *bad;++i) refuses(bad[i]);
    refuses(std::string(1024*1024+1,' '));
    m.parse("{\"version\":1,\"mods\":[],\"dlc\":[]}"); check(!m.activated(id));
    check(argc==2); m.load(argv[1]); check(m.mods.size()==8 && m.dlc.size()==13 && m.activated(id) && !m.activated(absent));
    puts("PASS: native registry membership, case, DLC separation, schema and malformed input checks");
}
