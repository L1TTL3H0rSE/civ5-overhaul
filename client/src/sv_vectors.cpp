#include "sv.h"
#include "vector_probe.h"
#include "sv_art.h"
#include "sv_geometry.h"
#include "sv_input.h"
#include "sv_pipeline.h"
#include "sv_knowledge.h"
#include "sv_layers.h"
#include "sv_click.h"
namespace c3 {
static J raw(const J &typed) {
    J out = J::array(); for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]); return out;
}
static J vector(Vfs &v, const std::string &family, const J &in) {
    if (family=="C6-FOG") return svFogVector(in);
    if (family=="C6-GRID") return svGridVector(in);
    if (family=="C6-BORDERS") return svBorderVector(in);
    if (family=="C6-RIVERS") return svRiverVector(in);
    if (family=="C6-UNITS") return svUnitVector(v,in);
    if (family=="C6-CITIES") return svCityVector(in);
    if (family=="C6-ROUTES") return svRouteVector(in);
    if (family=="C6-PICK") return svPick(in);
    if (family=="C6d-KNOWLEDGE") return svKnowledgeVector(in);
    if (family=="C6d-GPU") { SvPipeline pipeline;return pipeline.probe(in); }
    if (family=="C6-TERRAIN") return svTerrainVector(in);
    if (family=="C6-CAMERA") return svCameraVector(in);
    if (family=="C6-PIPELINE") return svPipelineVector(in);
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
    if (in.has("stored_grid")) sv["mouse_grid"]=in["stored_grid"];
    if (in.has("strategic")) view["render_mode"]=in["strategic"].boolean() ? 2 : 1;
    if (in.has("native_hit")) sv["resource_hit"]=in["native_hit"];
    p.start(); J out = J::object();
    if (family=="C6-VIEW" && in.has("control")) {
        J row=p.lua.dataRow("Controls",in["control"]);
        out["hotkey"]=row["HotKey"];out["ctrl"]=row["CtrlDown"].num()!=0;out["alt"]=row["AltDown"].num()!=0;out["shift"]=row["ShiftDown"].num()!=0;
        require(svHandleKey(p.lua,p.context,VK_F10,false,false,false),"unmodified hotkey was not consumed");
        require(sv["requested_mode"].num()==2,"hotkey did not call the view provider");out["target"]="ToggleStrategicView";return out;
    }
    if (family=="C6-INPUT" && in.has("recorded_rectangles")) {
        out["first_match"]=svCityHit(in["recorded_rectangles"],Vec(in["point"][0].num(),in["point"][1].num()));return out;
    }
    if (family == "C6-HEX") return svGeometryVector(in);
    if (family == "C6-ART") return svArtVector(v,p.lua,in);
    if (family == "C6-PLOT") {
        if (in.has("revealed")) { out["core_fog_enum"]=svFog(in["revealed"].boolean(),in["visible"].boolean());return out; }
        if (in.has("map_size")) {
            out["canonical_plot_and_index"]=svCanonical((int)in["plot"][0].num(),(int)in["plot"][1].num(),
                (int)in["map_size"][0].num(),(int)in["map_size"][1].num(),in["wrap"][0].boolean(),in["wrap"][1].boolean());return out;
        }
        if (in.has("plot_type")) {
            std::string type=in["plot_type"].str();std::string relief=svRelief(type=="PLOT_MOUNTAIN" ? 0 : type=="PLOT_HILLS" ? 1 : 2);
            out["relief"]=relief.empty() ? J() : J(relief);return out;
        }
    }
    if (family == "C6-LAYERS" && in.has("resource_cache_index")) {
        out["primitive_rect"]=svResourceRect(Vec(in["plot_origin"][0].num(),in["plot_origin"][1].num()),
            (int)in["resource_cache_index"].num(),(int)in["resource_texture_count"].num(),in["icon_mode"].str()=="ALL");return out;
    }
    if (in.has("call") && LuaHost::svProvider(in["call"].str())) {
        J values=p.call(in["call"].str(),in["args"]);out["results"]=raw(values);
        out["lua_types"]=J::array();for (size_t i=0;i<values.a.size();++i) out["lua_types"].add(values[i]["type"]);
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
    if (family=="C6-VIEW" && in.has("lua_event_args")) {
        p.run("Events.StrategicViewStateChanged.Add(function(a,b) __event={a,b} end)");
        p.call("Events.StrategicViewStateChanged",in["lua_event_args"]);p.lua.pump();
        out["converted_flags"]=p.lua.evaluate(p.context,"return __event");return out;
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
