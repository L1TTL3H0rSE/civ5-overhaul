#include "lua_host.h"
namespace c3 {
int LuaHost::unicodeCall(lua_State *L, const std::string &name) {
    if (!nativeEnabled() || name.substr(0, 7) != "Locale.") return -1;
    std::string method = name.substr(7);
    if (method == "GetHotKeyDescription") {
        if (!lua_gettop(L)) return 0;
        std::string key = luaL_checkstring(L, 1);
        if (key != "KB_F10") return 0;
        lua_pushliteral(L, "F10"); return 1;
    }
    if (method == "IsNilOrEmpty" && lua_isnoneornil(L, 1)) { lua_pushboolean(L, 1); return 1; }
    if (method == "ToNumber" || method == "ToCurrency" || method == "ToRomanNumeral" || method == "ToSpellout" || method == "ToOrdinal") {
        double value = luaL_checknumber(L, 1); std::string pattern = method == "ToNumber" ? luaL_checkstring(L, 2) : "";
        J request = J::object(); request["method"] = method; request["value"] = value; request["pattern"] = pattern;
        effects["locale_format_request"] = request;
        const J &provider = providerState["locale_format_provider"];
        require(provider["method"].str() == method && provider["value"].num() == value && provider["pattern"].str() == pattern && provider["result"].type == J::String,
            "CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: " + method + " pattern=" + pattern);
        push(L, provider["result"]); return 1;
    }
    bool literal = method == "Length" || method == "StartsWith" || method == "EndsWith" || method == "Substring" ||
        method == "TruncateString" || method == "IsNilOrEmpty" || method == "IsASCII" || method == "IsUTF8";
    if (!literal) return -1;
    size_t bytes; const char *raw = luaL_checklstring(L, 1, &bytes); std::string text(raw, bytes);
    if (method == "IsUTF8") { require(text.empty(), "MEASURE-C4G-LOCALE: nonempty IsUTF8 domain unsupported; native nonadvancing loop not reproduced"); lua_pushboolean(L, 1); return 1; }
    if (method == "StartsWith") {
        const char *prefix = luaL_checkstring(L, 2); lua_pushboolean(L, strncmp(raw, prefix, strlen(prefix)) == 0); return 1;
    }
    if (method == "EndsWith") {
        std::string suffix = luaL_checkstring(L, 2); require(text.find('\0') == std::string::npos, "MEASURE-C4G-LOCALE: suffix embedded NUL unsupported");
        size_t last = text.rfind(suffix); bool ends = last != std::string::npos;
        if (ends) for (size_t i = last + suffix.size(); i < text.size(); ++i) ends &= text[i] == '\r' || text[i] == '\n';
        lua_pushboolean(L, ends); return 1;
    }
    if (method == "IsNilOrEmpty") { lua_pushboolean(L, !*raw); return 1; }
    if (method == "IsASCII") { bool ascii = true; for (const unsigned char *p = (const unsigned char *)raw; *p; ++p) ascii &= *p < 128; lua_pushboolean(L, ascii); return 1; }
    std::vector<unsigned> chars = codepoints(text);
    if (method == "Length") { lua_pushinteger(L, chars.size()); return 1; }
    size_t start = 0, count = chars.size(); bool dots = false;
    if (method == "Substring") {
        int from = (int)luaL_checkinteger(L, 2), length = (int)luaL_checkinteger(L, 3);
        require(from >= 1 && length >= 0 && (size_t)(from - 1) <= chars.size() && (size_t)length <= chars.size() - (from - 1), "MEASURE-C4G-LOCALE: unsafe substring bounds unsupported");
        start = from - 1; count = length;
    } else {
        int maximum = (int)lua_tointeger(L, 2); dots = lua_toboolean(L, 3) != 0;
        require(!dots || maximum >= 4, "Lua argument error: ellipsis needs maximum at least four");
        require(maximum > 0, "MEASURE-C4G-LOCALE: nonpositive truncate maximum unsupported");
        if (chars.size() <= (size_t)maximum) { lua_pushlstring(L, raw, bytes); return 1; }
        count = maximum - (dots ? 4 : 1);
    }
    std::string result; for (size_t i = start; i < start + count; ++i) result += encode(chars[i]); if (dots) result += "...";
    lua_pushlstring(L, result.data(), result.size()); return 1;
}
}
