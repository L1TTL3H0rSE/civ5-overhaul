#include "sv.h"
#include "vector_probe.h"
namespace c3 {
static J raw(const J &typed) {
    J out = J::array(); for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]); return out;
}
static J vector(Vfs &v, const std::string &family, const J &in) {
    UI ui(v, 3834, 2120, 2, false); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='SVProbe'/>"), NULL, NULL, "C6-vector-fixture");
    svInitialize(p.lua);
    J &sv = p.lua.providerState["sv"], &view = p.lua.providerState["loaded_state"];
    sv["show_city_banners"] = false;
    if (in.has("view_present")) view["game_view_present"] = in["view_present"];
    if (in.has("current_mode")) view["render_mode"] = in["current_mode"];
    if (in.has("old_flags")) sv["icons"] = in["old_flags"];
    if (in.has("icon_flags")) sv["icons"] = in["icon_flags"];
    if (in.has("features")) sv["features"] = in["features"];
    if (in.has("previous")) sv["overlay"] = in["previous"];
    p.start(); J out = J::object();
    if (in.has("call") && LuaHost::svProvider(in["call"].str())) {
        out["results"] = raw(p.call(in["call"].str(), in["args"]));
        out["diagnostic"] = !ui.missing.a.empty();
        out["transition"] = sv.has("requested_mode");
        if (sv.has("requested_mode")) out["requested_mode"] = sv["requested_mode"];
        out["flags"] = out["icon_flags"] = sv["icons"];
        out["features"] = out["ordinary_features"] = out["natural_wonders"] = out["relief"] = sv["features"];
        out["fog_drawing"] = sv["fog_drawing"]; out["changes_team_knowledge"] = false;
        out["selected_index"] = sv["overlay"]; return out;
    }
    if (family == "C6-VIEW" && in.has("native_flags")) {
        p.run("Events.StrategicViewStateChanged.Add(function(a,b) __event={a,b}; __types={type(a),type(b)} end)");
        svViewEvent(p.lua, in["native_flags"][0].boolean(), in["native_flags"][1].boolean());
        p.lua.pump();
        out["results"] = p.lua.evaluate(p.context, "return __event");
        out["lua_types"] = p.lua.evaluate(p.context, "return __types"); return out;
    }
    out["not_run"] = "No qualified implementation/consumer for this stimulus; native acceptance also NOT RUN";
    return out;
}
J runSvVectors(Vfs &vfs, const J &document) {
    J out = J::object(); out["results"] = J::array();
    for (size_t i = 0; i < document["vectors"].a.size(); ++i) {
        const J &v = document["vectors"][i]; J row = J::object(); row["id"] = v["id"];
        try {
            J result = vector(vfs, document["family"].str(), v["input"]);
            if (result.has("not_run")) row["not_run"] = result["not_run"]; else row["actual"] = result;
        } catch (const std::exception &e) { row["error"] = e.what(); }
        out["results"].add(row);
    }
    return out;
}
}
