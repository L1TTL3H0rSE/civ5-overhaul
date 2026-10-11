#include "vector_probe.h"
namespace c3 {
J c4gUnicodeVector(MenuProbe &p, const std::string &id, const J &in) {
    J out = J::object(), result;
    try {
        if (in.has("operations")) result = p.call(in["operations"][0]["call"].str(), in["operations"][0]["args"]);
        else if (in.has("pattern")) {
            J &provider = p.lua.providerState["locale_format_provider"];
            provider["method"] = "ToNumber"; provider["value"] = in["value"]; provider["pattern"] = in["pattern"]; provider["result"] = in["qualified_provider_result"];
            J args = J::array(); args.add(in["value"]); args.add(in["pattern"]); result = p.call("Locale.ToNumber", args);
            out["forward_value"] = p.lua.effects["locale_format_request"]["value"]; out["forward_pattern"] = p.lua.effects["locale_format_request"]["pattern"];
        } else { J args = J::array(); args.add(in["value"]); result = p.call(in["call"].str(), args); }
    } catch (const std::exception &e) {
        if (std::string(e.what()).find("Lua argument error: ellipsis") == std::string::npos) throw;
        out["lua_error"] = true; return out;
    }
    out["results"] = J::array(); for (size_t i = 0; i < result.a.size(); ++i) out["results"].add(result[i]["value"]); return out;
}
}
