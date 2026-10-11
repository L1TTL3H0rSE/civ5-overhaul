#include "../mod_registry.h"
#include <cstdio>
#include <cstdlib>
extern "C" void __std_terminate() { abort(); }
static void need(bool ok) { if (!ok) { fprintf(stderr, "CL6 registry check failed\n"); exit(1); } }

int main() {
    ModRegistry registry;
    need(!registry.supplied && registry.ordered.empty());
    registry.parse("{\"version\":1,\"mods\":[],\"dlc\":[]}");
    need(registry.supplied && registry.ordered.empty());
    registry.parse("{\"version\":1,\"mods\":["
        "{\"id\":\"d1b6328c-ff44-4b0d-aad7-c657f83610cd\",\"name\":\"first \\u00e9\",\"version\":151},"
        "{\"id\":\"8411a7a8-dad3-4622-a18e-fcc18324c799\",\"name\":\"second\",\"version\":17}],\"dlc\":[]}");
    need(registry.ordered.size() == 2 && registry.ordered[0].version == 151 && registry.ordered[1].version == 17);
    need(registry.ordered[0].name == "first \xc3\xa9" && registry.ordered[1].name == "second");
    need(registry.ordered[0].id == "d1b6328c-ff44-4b0d-aad7-c657f83610cd");
    bool refused = false;
    try { registry.parse("{\"version\":1,\"mods\":[],\"dlc\":[],\"extra\":0}"); }
    catch (const std::exception&) { refused = true; }
    need(refused && registry.supplied && registry.ordered.size() == 2 && registry.ordered[0].version == 151);
    puts("PASS: unavailable/empty, input order, versions, UTF-8 and atomic refused replacement");
    return 0;
}
