#include "lua_host.h"
#include "m2_surface.h"
namespace c3 {
static void verifyParts(const J &value) {
    if (value.type == J::Array) for (size_t i = 0; i < value.a.size(); ++i) verifyParts(value[i]);
    if (value.type != J::Object) return;
    if (value.has("path") && value.has("sha256")) {
        std::string path = value["path"].str();
        require(path.find("..") == std::string::npos && path.find_first_of("/\\:") == std::string::npos, "surface part path");
        Bytes bytes = readFile("client/spec/" + path);
        require(bytes.size() == value["bytes"].num() && hash(bytes) == value["sha256"].str(), "C4g surface part identity changed: " + path);
    } else for (auto i = value.o.begin(); i != value.o.end(); ++i) verifyParts(i->second);
}
const J &nativeSurface() {
    static J surface;
    if (surface.type != J::Null) return surface;
    J loaded = jsonFile("client/spec/m2-ui-surface.json"); verifyParts(loaded["parts"]);
    J entries = J::object();
    const J &parts = loaded["parts"]["native_entries"];
    for (size_t i = 0; i < parts.a.size(); ++i) {
        J part = jsonFile("client/spec/" + parts[i]["path"].str());
        require(part["rows"].a.size() == parts[i]["count"].num(), "native part count");
        for (size_t j = 0; j < part["rows"].a.size(); ++j) {
            const J &row = part["rows"][j]; std::string id = row["id"].str();
            require(!id.empty() && !entries.has(id), "duplicate effective native surface entry");
            entries[id] = row;
        }
    }
    require(entries.o.size() == loaded["counts"]["logical_entries"].num(), "complete native registration count");
    loaded["entries"] = entries; surface = loaded; return surface;
}
const J &nativeEntry(const std::string &name) {
    const J &entries = nativeSurface()["entries"];
    return entries[entries.has(name) ? name : "Globals." + name];
}
std::string nativeControlType(const Node *n) {
    if (!n) return "";
    if (n->isContext()) return "LuaContext";
    if (n->type == "Label") return "TextControl";
    if (n->type == "Box" || n->type == "ColorBox") return "ColorBoxControl";
    if (n->type == "BoxButton") return "ColorBoxButtonControl";
    if (n->type == "Container") return "ControlBase";
    if (n->animated()) return n->type;
    return n->type + "Control";
}
const J &nativeControlEntry(const Node *node, const std::string &method) {
    const J &surface = nativeSurface(); std::string type = nativeControlType(node);
    while (!type.empty()) {
        const J &row = surface["entries"][type + "." + method];
        if (row.type != J::Null) return row;
        type = surface["lua_exposure_parents"][type].str();
    }
    static J absent; return absent;
}
bool LuaHost::nativeEnabled() const {
    return ui.vfs.profile["m2"].boolean() || providerState["native_surface"].boolean();
}
static int nativeNext(lua_State *L) {
    luaL_checktype(L, 1, LUA_TTABLE); int index = (int)luaL_checkinteger(L, 2) + 1;
    lua_pushinteger(L, index); lua_rawgeti(L, 1, index); return lua_isnil(L, -1) ? 0 : 2;
}
static int nativeIpairs(lua_State *L) {
    luaL_checktype(L, 1, LUA_TTABLE); lua_rawgeti(L, 1, 0); bool zero = !lua_isnil(L, -1); lua_pop(L, 1);
    lua_pushcfunction(L, nativeNext); lua_pushvalue(L, 1); lua_pushinteger(L, zero ? -1 : 0); return 3;
}
static int nativeCount(lua_State *L) {
    luaL_checktype(L, 1, LUA_TTABLE); int count = 0; lua_pushnil(L);
    while (lua_next(L, 1)) { ++count; lua_pop(L, 1); }
    lua_pushinteger(L, count); return 1;
}
static int nativeFill(lua_State *L) {
    int argc = lua_gettop(L); luaL_argcheck(L, argc == 2 || argc == 3, 1, "table.fill arity");
    int value = argc == 3 ? 2 : 1, count = (int)luaL_checkinteger(L, argc);
    luaL_argcheck(L, count <= 1000000, argc, "bounded table.fill count");
    if (argc == 3) luaL_checktype(L, 1, LUA_TTABLE); else lua_newtable(L);
    int table = argc == 3 ? 1 : lua_gettop(L);
    for (int i = 1; i <= count; ++i) { lua_pushvalue(L, value); lua_rawseti(L, table, i); }
    lua_pushvalue(L, table); return 1;
}
static int nativeClamp(lua_State *L) {
    double value = luaL_checknumber(L, 1), low = luaL_checknumber(L, 2), high = luaL_checknumber(L, 3);
    lua_pushnumber(L, std::min(std::max(value, low), high)); return 1;
}
void LuaHost::nativeRuntime() {
    if (!nativeEnabled()) return;
    const J &surface = nativeSurface();
    effects["native_surface"] = surface["counts"];
    effects["native_surface"]["manifest_sha256"] = hash(readFile("client/spec/m2-ui-surface.json"));
    effects["native_surface"]["implementation"] = "registration only; provider execution and lifecycle are separate";
    lua_pushcfunction(state, nativeIpairs); lua_setglobal(state, "ipairs");
    lua_getglobal(state, "table"); lua_pushcfunction(state, nativeCount); lua_setfield(state, -2, "count");
    lua_pushcfunction(state, nativeFill); lua_setfield(state, -2, "fill"); lua_pop(state, 1);
    lua_getglobal(state, "math"); lua_pushcfunction(state, nativeClamp); lua_setfield(state, -2, "clamp"); lua_pop(state, 1);
    initializeArtInfo();
}
void LuaHost::nativeEnvironment(lua_State *L, Node *node) {
    if (!nativeEnabled()) return;
    int env = lua_gettop(L); const J &entries = nativeSurface()["entries"];
    initializeArtInfo(); lua_rawgeti(L, LUA_REGISTRYINDEX, services["ArtInfo"]); lua_setfield(L, env, "ArtInfo");
    lua_rawgeti(L, LUA_REGISTRYINDEX, services["_ArtInfoListener"]); lua_setfield(L, env, "_ArtInfoListener");
    const char *names[] = {"Automation", "MemTracker", "Profiler"};
    for (size_t i = 0; i < sizeof(names)/sizeof(*names); ++i) {
        std::string name = names[i];
        if (!services.count(name)) {
            lua_newtable(L); lua_newtable(L); closure(L, node, name, providerIndex);
            lua_setfield(L, -2, "__index"); lua_setmetatable(L, -2);
            services[name] = luaL_ref(L, LUA_REGISTRYINDEX);
        }
        lua_rawgeti(L, LUA_REGISTRYINDEX, services[name]); lua_setfield(L, env, name.c_str());
    }
    for (auto i = entries.o.begin(); i != entries.o.end(); ++i) {
        const J &entry = i->second;
        if (entry["receiver_or_namespace"].str() == "Globals" && entry["kind"].str() == "namespace function") {
            std::string name = entry["name"].str(); if (name == "ipairs") continue;
            closure(L, node, name); lua_setfield(L, env, name.c_str());
        }
    }
    if (providerState["EnableLuaDebugLibrary"].boolean()) { proxy(L, "debug"); lua_setfield(L, env, "debug"); }
}
int LuaHost::nativeRuntimeCall(lua_State *L, Node *node, const std::string &name) {
    if (!nativeEnabled()) return -1;
    if (name == "GetHotKeyDescription") {
        if (!lua_gettop(L)) return 0;
        std::string key = luaL_checkstring(L, 1);
        if (key != "KB_F10") return 0;
        lua_pushliteral(L, "F10"); return 1;
    }
    if (name == "ArtInfo.unavailable") throw std::runtime_error("CL-C4G-ART-DATA: ordered native art registry unavailable");
    if (name == "ArtInfo.collect") { effects["art_info"]["listener_collected"] = true; return 0; }
    if (name.substr(0, 16) == "ArtInfo.refresh.") { refreshArtInfo(name.substr(16)); return 0; }
    if (name == "print") {
        int count = lua_gettop(L); std::string message = providerState["log_prefix"].str();
        for (int i = 1; i <= count; ++i) {
            lua_getglobal(L, "tostring"); lua_pushvalue(L, i); lua_call(L, 1, 1);
            require(lua_type(L, -1) == LUA_TSTRING, "print tostring must return a string");
            size_t length; const char *text = lua_tolstring(L, -1, &length);
            if (i > 1) message += '\t'; message.append(text, length); lua_pop(L, 1);
        }
        if (!effects.has("console")) effects["console"] = J::array();
        J row = J::object(); row["context"] = node ? node->instance : ""; row["text"] = message; effects["console"].add(row); return 0;
    }
    return -1;
}
}
