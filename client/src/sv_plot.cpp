#include "sv_session.h"
namespace c3 {
J svRoot(LuaHost &lua, const std::string &code) {
    lua_State *L = lua.state; int base = lua_gettop(L);
    int rc = luaL_loadbuffer(L, code.data(), code.size(), "C6 read-only core query");
    if (!rc) rc = lua_pcall(L, 0, 1, 0);
    if (rc) { std::string error = lua_tostring(L, -1); lua_settop(L, base); throw std::runtime_error(error); }
    J result = lua.get(L, -1); lua_settop(L, base); return result;
}
J svPlotSnapshot(LuaHost &lua) {
    Bytes bytes = readFile("client/src/sv_snapshot.lua");
    J result = svRoot(lua, std::string(bytes.begin(), bytes.end()));
    J plots=J::array();
    const J &batches=result["plot_batches"];
    for (size_t i=0;i<batches.a.size();++i) {
        require(batches[i].a.size()<=1024,"bounded SV plot batch");
        for (size_t j=0;j<batches[i].a.size();++j) plots.add(batches[i][j]);
    }
    result.o.erase("plot_batches");result["plots"]=plots;
    result["query_sha256"] = hash(bytes);
    result["knowledge_policy"] = "cold snapshot: remembered owner/improvement/route; current terrain/features/resources/entities only on visible plots; hidden static retention UNKNOWN";
    int width = (int)result["width"].num(), height = (int)result["height"].num();
    require(width > 0 && height > 0 && result["plots"].a.size() == (size_t)width*height, "complete canonical map index");
    for (size_t i = 0; i < result["plots"].a.size(); ++i) {
        const J &p = result["plots"][i];
        require(p["index"].num() == i && p["x"].num() + p["y"].num()*width == i, "canonical grid identity");
        if (!p["revealed"].boolean())
            require(!p.has("terrain") && !p.has("owner") && !p.has("resource") && !p.has("city") && !p.has("units"), "unexplored plot leaked facts");
        if (!p["visible"].boolean())
            require(!p.has("terrain") && !p.has("feature") && !p.has("resource") && !p.has("city") && !p.has("units"), "hidden current fact leaked");
    }
    return result;
}
}
