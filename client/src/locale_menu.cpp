#include "lua_host.h"
#include <float.h>
#include <climits>
namespace c3 {
// Windows ICU is the declared backend; full parity with the old game resource remains unverified.
struct MenuIcu {
    HMODULE module;
    void *collator, *percent;
    typedef void *(__cdecl *OpenCollator)(const char *, int *);
    typedef int (__cdecl *Compare)(const void *, const char *, int, const char *, int, int *);
    typedef int (__cdecl *Case)(wchar_t *, int, const wchar_t *, int, const char *, int *);
    typedef void *(__cdecl *OpenNumber)(int, const wchar_t *, int, const char *, void *, int *);
    typedef int (__cdecl *Number)(const void *, double, wchar_t *, int, void *, int *);
    typedef void (__cdecl *Close)(void *);
    Compare compare;
    Case lowerCase, upperCase;
    Number number;
    J version;
    FARPROC symbol(const char *name) {
        FARPROC f = GetProcAddress(module, name); require(f != NULL, std::string("Windows ICU export missing: ") + name); return f;
    }
    MenuIcu() : module(NULL), collator(NULL), percent(NULL) {
        wchar_t directory[MAX_PATH]; unsigned n = GetSystemDirectoryW(directory, MAX_PATH);
        require(n && n < MAX_PATH, "system ICU directory unavailable");
        module = LoadLibraryW((std::wstring(directory) + L"\\icu.dll").c_str());
        require(module != NULL, "declared Windows ICU backend unavailable");
        compare = (Compare)symbol("ucol_strcollUTF8");
        lowerCase = (Case)symbol("u_strToLower"); upperCase = (Case)symbol("u_strToUpper");
        number = (Number)symbol("unum_formatDouble");
        int error = 0; collator = ((OpenCollator)symbol("ucol_open"))("en_US", &error);
        require(error <= 0 && collator, "en_US ICU collator unavailable");
        error = 0; percent = ((OpenNumber)symbol("unum_open"))(3, NULL, 0, "en_US", NULL, &error);
        require(error <= 0 && percent, "en_US ICU percent formatter unavailable");
        unsigned char bytes[4]; ((void (__cdecl *)(unsigned char *))symbol("u_getVersion"))(bytes);
        version = J::array(); for (int i = 0; i < 4; ++i) version.add((int)bytes[i]);
    }
    ~MenuIcu() {
        ((Close)GetProcAddress(module, "ucol_close"))(collator);
        ((Close)GetProcAddress(module, "unum_close"))(percent); FreeLibrary(module);
    }
};
bool LuaHost::localeProvider(const std::string &name) {
    const char *methods[] = {"Compare", "ToLower", "ToUpper", "ToPercent", "IsNilOrWhitespace",
        "GetSupportedLanguages", "GetSupportedSpokenLanguages", "GetCurrentLanguage", "GetCurrentSpokenLanguage"};
    for (size_t i = 0; i < sizeof(methods)/sizeof(*methods); ++i)
        if (name == std::string("Locale.") + methods[i]) return true;
    return false;
}
int LuaHost::localeCall(lua_State *L, const std::string &name) {
    if (!localeProvider(name)) return -1;
    std::string method = name.substr(7);
    if (method == "IsNilOrWhitespace") {
        bool result = true;
        if (!lua_isnoneornil(L, 1)) {
            size_t length; const char *text = luaL_checklstring(L, 1, &length);
            std::vector<unsigned> chars = codepoints(std::string(text, length));
            for (size_t i = 0; i < chars.size(); ++i) {
                unsigned c = chars[i];
                if (!((c >= 9 && c <= 13) || c == 32 || c == 0x85 || c == 0xa0 || c == 0x1680 || c == 0x180e ||
                    (c >= 0x2000 && c <= 0x200a) || c == 0x2028 || c == 0x2029 || c == 0x202f || c == 0x205f || c == 0x3000)) result = false;
            }
        }
        lua_pushboolean(L, result); return 1;
    }
    require(providerState["active_language"].str() == "en_US", "UNKNOWN Locale profile outside en_US");
    if (method.substr(0, 3) == "Get") {
        bool spoken = method.find("Spoken") != std::string::npos, supported = method.find("Supported") != std::string::npos;
        const J &rows = providerState["language_tables"][spoken ? "SpokenLanguages" : "Languages"];
        require(rows.type == J::Array, "profile error: initialized language registry required");
        J records = J::array();
        for (size_t i = 0; i < rows.a.size(); ++i) {
            J record = J::object(); record["Type"] = rows[i]["Type"];
            record["DisplayName"] = rows[i][spoken ? "DisplayName" : "Name"];
            if (spoken) record["Path"] = rows[i]["Path"];
            for (std::map<std::string,J>::const_iterator f = record.o.begin(); f != record.o.end(); ++f)
                require(f->second.type == J::String, "profile error: language record string required");
            if (supported) records.add(record);
            else if (record["Type"].str() == (spoken ? providerState["settings"]["AudioLanguage"].str() : providerState["active_language"].str())) {
                push(L, record); return 1;
            }
        }
        if (supported) { push(L, records); return 1; }
        require(spoken, "profile error: active language absent from initialized registry"); return 0;
    }
    static MenuIcu icu;
    effects["locale_backend"] = J::object(); effects["locale_backend"]["name"] = "Windows ICU / en_US";
    effects["locale_backend"]["version"] = icu.version;
    int error = 0;
    if (method == "Compare") {
        size_t a, b; const char *left = luaL_checklstring(L, 1, &a), *right = luaL_checklstring(L, 2, &b);
        require(a <= INT_MAX && b <= INT_MAX, "Locale input too large");
        int result = icu.compare(icu.collator, left, (int)a, right, (int)b, &error);
        require(error <= 0, "ICU collation failed"); lua_pushinteger(L, result); return 1;
    }
    std::wstring result;
    if (method == "ToPercent") {
        double value = luaL_checknumber(L, 1); require(_finite(value), "UNKNOWN nonfinite percent");
        require(fabs(fabs(value * 100) - floor(fabs(value * 100)) - 0.5) > 1e-10, "UNKNOWN percent rounding tie");
        int size = icu.number(icu.percent, value, NULL, 0, NULL, &error);
        require(size >= 0 && size < 4096 && (error <= 0 || error == 15), "ICU percent sizing failed");
        result.resize(size + 1); error = 0;
        size = icu.number(icu.percent, value, &result[0], (int)result.size(), NULL, &error);
        require(error <= 0 && size >= 0 && size < (int)result.size(), "ICU percent conversion failed"); result.resize(size);
    } else {
        size_t size; const char *bytes = luaL_checklstring(L, 1, &size);
        std::wstring text = wide(std::string(bytes, size));
        MenuIcu::Case convert = method == "ToLower" ? icu.lowerCase : icu.upperCase;
        int length = convert(NULL, 0, text.data(), (int)text.size(), "en_US", &error);
        require(length >= 0 && (error <= 0 || error == 15), "ICU case sizing failed");
        result.resize(length + 1); error = 0;
        length = convert(&result[0], (int)result.size(), text.data(), (int)text.size(), "en_US", &error);
        require(error <= 0 && length >= 0 && length < (int)result.size(), "ICU case conversion failed"); result.resize(length);
    }
    require(error <= 0, "ICU formatting/case conversion failed");
    push(L, utf8(result)); return 1;
}
}
