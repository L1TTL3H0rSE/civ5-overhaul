#include "lua_host.h"
namespace c3 {
// Read-only adapter checks against the sealed C4o CL7 receipts. These values
// never enter controls; original Lua owns every displayed HUD calculation.
void m3CheckLocale(LuaHost &host) {
    const J contract = jsonFile("client/spec/c4o-locale-data.json");
    J report = J::object(); report["cases"] = J::array(); report["passed"] = 0;
    lua_State *L = host.state;
    for (size_t i = 0; i < contract["cl7_cases"].a.size(); ++i) {
        const J &test = contract["cl7_cases"][i];
        if (test["arguments"].a.size() != 1 || test["arguments"][0].type != J::Number ||
                fabs(test["arguments"][0].num()) > 9007199254740991.0 || test["form"].num() != 1) continue;
        std::string key = test["key"].str(), pattern;
        size_t start = key.find("number ");
        if (start != std::string::npos && key.size() > start+8) {
            pattern = key.substr(start+7, key.size()-start-8);
            if (pattern.size() > 1 && pattern[0] == '"' && pattern[pattern.size()-1] == '"') pattern = pattern.substr(1, pattern.size()-2);
        }
        for (int method = 0; method < 3; ++method) {
            bool number = method == 1;
            if (number && (pattern.empty() || (pattern.find_first_not_of("#0,.") != std::string::npos && pattern != "#'%'") )) continue;
            int top = lua_gettop(L); const char *name = number ? "ToNumber" : method == 2 ? "Lookup" : "ConvertTextKey";
            lua_getglobal(L, "Locale"); lua_getfield(L, -1, name); lua_remove(L, -2);
            if (!number) lua_pushstring(L, key.c_str());
            host.push(L, test["arguments"][0]);
            if (number) lua_pushstring(L, pattern.c_str());
            J row = J::object(); row["contract_case"] = (int)i; row["method"] = name;
            row["arguments"] = test["arguments"]; row["pattern_or_key"] = number ? pattern : key; row["expected"] = test["expected"];
            int result = lua_pcall(L, 2, 1, 0);
            row[result ? "error" : "actual"] = host.get(L, -1); lua_settop(L, top);
            row["pass"] = !result && row["actual"].dump() == row["expected"].dump();
            report["passed"] = report["passed"].num() + (row["pass"].boolean() ? 1 : 0); report["cases"].add(row);
            writeText("client/out/m3-locale-check.json", report.dump()+"\n");
        }
    }
    const double numericKeys[] = {27, 27000, 1.25};
    const char *keyStrings[] = {"27", "27000", "1.25"};
    for (int method = 0; method < 2; ++method) for (int i = 0; i < 3; ++i) {
        int top = lua_gettop(L); const char *name = method ? "Lookup" : "ConvertTextKey";
        lua_getglobal(L, "Locale"); lua_getfield(L, -1, name); lua_remove(L, -2); lua_pushnumber(L, numericKeys[i]);
        int result = lua_pcall(L, 1, 1, 0);
        J row = J::object(); row["method"] = name; row["numeric_key"] = numericKeys[i]; row["expected"] = keyStrings[i];
        row[result ? "error" : "actual"] = host.get(L, -1); lua_settop(L, top);
        row["pass"] = !result && row["actual"].type == J::String && row["actual"].str() == keyStrings[i];
        report["passed"] = report["passed"].num() + (row["pass"].boolean() ? 1 : 0); report["cases"].add(row);
    }
    report["status"] = report["passed"].num() == report["cases"].a.size() ? "PASS" : "FAIL";
    report["excluded"] = "CL7 int64 values outside exact Lua-double range and non-single-argument forms; no client formatting";
    host.effects["cl8_locale_contract_check"] = report;
    writeText("client/out/m3-locale-check.json", report.dump()+"\n");
}
}
