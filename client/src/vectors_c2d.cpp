#include "vector_probe.h"
namespace c3 {
static J values(const J &typed) {
    J out = J::array();
    for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]);
    return out;
}
J c2dVector(Vfs &v, const std::string &family, const J &in) {
    if (in.has("prepared_database")) v.profile["database"] = in["prepared_database"];
    v.profile["provider_state"]["cold_frontend"] = true;
    UI ui(v); MenuProbe p(ui);
    Xml root; root.tag = "Context"; root.attr["ID"] = "C2dProbe";
    p.context = ui.create(root, NULL, NULL, "C2d-vector"); p.start();
    for (std::map<std::string, J>::const_iterator i = in["provider_state"].o.begin(); i != in["provider_state"].o.end(); ++i)
        p.lua.providerState[i->first] = i->second;
    J out = J::object(), results = J::array(), last;
    for (size_t i = 0; i < in["operations"].a.size(); ++i) {
        const J &op = in["operations"][i]; std::string call = op["call"].str();
        if (call == "execute_unchanged_include") {
            p.lua.include(p.context, op["args"][0].str(), false); continue;
        }
        if (call == "type") last = p.run("type(" + op["args"][0].str() + ")");
        else last = p.call(call, op["args"]);
        results.add(values(last));
    }
    out["call_results"] = results;
    out["settings_writes"] = p.lua.effects["store_writes"];
    if (!in["operations"].a.empty() && in["operations"][0]["call"].str().find("Locale.GetSupported") == 0 &&
        !last.a.empty() && !last[0]["value"].a.empty()) {
        const J &record = last[0]["value"][0]; J fields = J::array();
        const char *names[] = {"Type", "DisplayName", "Path"};
        for (int i = 0; i < 3; ++i) if (record.has(names[i])) fields.add(names[i]);
        require(record.o.size() == fields.a.size(), "language record has unexpected fields"); out["record_fields_exact"] = fields;
    }
    if (!last.a.empty()) {
        out["last_return_type"] = last[0]["type"];
        out["last_return_fields"] = last[0]["value"];
    }
    out["diagnostics"] = ui.missing;
    require(ui.missing.a.empty(), "C2d vector generated provider diagnostic");
    return out;
}
}
