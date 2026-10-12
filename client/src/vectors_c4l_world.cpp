#include "vector_probe.h"
#include "c6_world.h"
#include "sv.h"
#include "sv_geometry.h"
namespace c3 {
static J values(const J &typed) { J a=J::array();for(size_t i=0;i<typed.a.size();++i) a.add(typed[i]["value"]);return a; }
bool m2DrawIncluded(Node *);
J c4mAnchorVector(Vfs &v,const J &in,bool strategic) {
    v.profile["provider_state"]["native_surface"]=true;double scale=in["scale"].num(1);
    UI ui(v,in["viewport"][0].num(),in["viewport"][1].num(),scale,false);MenuProbe p(ui);
    p.context=ui.create(parseXml("<Context><WorldAnchor ID='Anchor'/></Context>"),NULL,NULL,"C4m-anchor");
    Node *anchor=p.context->controls["Anchor"];svInitialize(p.lua);p.lua.providerState["loaded_state"]["render_mode"]=strategic ? 2 : 1;
    J provider=in;
    if(!strategic) {
        provider["extents"]=numbers(0,0,0,0);provider["render_in_world"]=false;
        provider["copy_translations"]=J::array();provider["copy_translations"].add(numbers(0,0,0));
    }
    p.lua.providerState[strategic ? "world_anchor_projection" : "world_anchor_3d_projection"]=provider;p.start();
    p.call("Controls.Anchor:SetWorldPositionVal",in["world"]);ui.layout(p.context);
    J out=anchor->worldAnchor;require(out["qualified"].boolean(),"C6 actual anchor setter qualification");
    require(anchor->rect.x==out["screen_position"][0].num()/scale && anchor->rect.y==out["screen_position"][1].num()/scale,"C6 projected physical position reaches UI layout");
    require(m2DrawIncluded(anchor)==(!out["culled"].boolean() && !out["render_in_world"].boolean()),"C6 world anchor draw ownership and cull");
    p.call("Controls.Anchor:SetHide",parseJson("[true]"));require(anchor->hidden && anchor->worldAnchor["culled"].dump()==out["culled"].dump(),"source hide is separate from cull");return out;
}
J c4lWorldVector(Vfs &v,const J &in) {
    J out=J::object();
    if(in.has("calibration")) return c4mAnchorVector(v,in,true);
    if(in.has("transformed_xy")) {
        float xy[2];int index[2];for(int i=0;i<2;++i) {
            require(in["xy_scale"][i].num()!=0,"C4l nonzero supplied scale");
            xy[i]=(float)((float)(in["transformed_xy"][i].num()*in["xy_scale"][i].num())-in["xy_offset"][i].num());
            index[i]=(int)(float)((float)(in["xy_offset"][i].num()+xy[i])/in["xy_scale"][i].num());
        }
        J height=c6Height(index[0],index[1],in["terrain_extent"],(int)in["terrain_mode"].num(),(int)in["wrap_stride"].num(),in["sample_at_qualified_index"],in["z_scale"].num());
        out["world"]=numbers(xy[0],xy[1],height["z"].num(),1);out["height_index"]=height["sample_index"];return out;
    }
    if(in.has("map_size")) {
        Vec art=svCenter((int)in["grid"][0].num(),(int)in["grid"][1].num(),(int)in["map_size"][1].num());out["artwork_center"]=art.json();
        out["screen_center"]=svScreen(art,Vec(in["viewport"][0].num(),in["viewport"][1].num()),Vec(in["pan"][0].num(),in["pan"][1].num()),in["zoom"].num()).json();out["native_camera_observation"]=false;return out;
    }
    if(in.has("normalized_cursor")) {
        out["renderer_local_cursor"]=numbers(in["viewport"][0].num()*(in["normalized_cursor"][0].num()+1)/2,in["viewport"][1].num()*(1-in["normalized_cursor"][1].num())/2);return out;
    }
    if(in.has("mode") || in.has("strategic"))
        throw std::runtime_error("NOT RUN: C4l source-owned listener or loaded world tuple requires its remaining provider");
    v.profile["provider_state"]["native_surface"]=true;UI ui(v,1920,1080,1,false);MenuProbe p(ui);
    p.context=ui.create(parseXml("<Context/>"),NULL,NULL,"C4l-world");svInitialize(p.lua);
    if(in.has("view_present")) p.lua.providerState["loaded_state"]["game_view_present"]=in["view_present"];
    if(in.has("renderer_mode")) p.lua.providerState["loaded_state"]["render_mode"]=in["renderer_mode"];
    if(in.has("map_present")) p.lua.providerState["loaded_state"]["native_map_provider_present"]=in["map_present"];
    if(in.has("previous_grid")) {
        p.lua.providerState["sv"]["mouse_grid"]=in["previous_grid"];
        p.lua.providerState["sv"]["mouse_cube"]=c6Cube((int)in["previous_grid"][0].num(),(int)in["previous_grid"][1].num());
    }
    p.start();
    if(in.has("orientation")) {
        p.lua.providerState["world_basis"]["orientation"]="identity";p.lua.providerState["loaded_state"]["native_map_provider_present"]=true;
        J xy=J::object();xy["x"]=in["grid"][0];xy["y"]=in["grid"][1];J a=J::array();a.add(xy);
        J hex=values(p.call("ToHexFromGrid",a))[0];out["unoriented_cube"]=c6Cube((int)xy["x"].num(),(int)xy["y"].num());
        require(hex["x"].num()==out["unoriented_cube"][0].num() && hex["y"].num()==out["unoriented_cube"][1].num(),"C4l grid cube API");
        out["inverse_grid"]=values(p.call("ToGridFromHex",numbers(hex["x"].num(),hex["y"].num())));
        std::string failure;try { p.call("GridToWorld",in["grid"]); } catch(const std::exception &e) { failure=e.what(); }
        require(failure.find("MEASURE-C6H-HEIGHT: loaded composed raster unavailable")!=std::string::npos,"actual shared world provider must reject absent terrain");
        out["world_provider_called"]=true;out["world_tuple"]="NOT RUN: provider invocation observed, composed raster absent";return out;
    }
    if(in.has("lua_arguments")) {
        p.call("Events.RequestYieldDisplay.Call",in["lua_arguments"]);require(p.lua.pending.size()==1,"C4l queued yield delivery");
        const PendingEvent &event=p.lua.pending[0];p.lua.consumeNativeEvent(event);
        out["delivered_mode"]=event.args[0];out["delivered_vector"]=event.args[2];
        if(event.args[0].num()==8) out["delivered_radius"]=event.args[1];else out["delivered_radius"]["qualification"]=event.request["radius_qualification"];
        return out;
    }
    if(in.has("raw_pick")) {
        bool changed=svHover(p.lua,in["raw_pick"],in["enabled_strategic_branch"].boolean());
        out["stored_grid"]=values(p.run("UI.GetMouseOverHex()"));out["event_count"]=(int)p.lua.pending.size();
        if(changed) { require(p.lua.pending.back().args.dump()==out["stored_grid"].dump(),"C4l hover stores before posting");out["order"]=J::array();out["order"].add("store");out["order"].add("post SerialEventMouseOverHex"); }
        // The raw producer intentionally does not supply the downstream core lookup.
        if(!in["pick_accepted"].boolean()) throw std::runtime_error("NOT RUN: raw outside-Y hover delivered; real Map.GetPlot consumer is not supplied by this vector");
        return out;
    }
    if(in["event"].str()=="WorldMouseOver") {
        J args=J::array();args.add(in["value"]);p.call("Events.WorldMouseOver.Call",args);
        out["stored_grid"]=values(p.run("UI.GetMouseOverHex()"));out["delivered_values"]=p.lua.pending.back().args;out["pick_calls"]=0;return out;
    }
    if(in.has("call") || in.has("api")) {
        std::string call=in["call"].str(in["api"].str());out["returns"]=values(p.call(call,in["arguments"]));out["diagnostic"]=!ui.missing.a.empty();
        if(call=="Water_SetFlowParameters") { out["stored_parameters"]=p.lua.providerState["water"]["flow"];out["GPU_calls"]=0; }return out;
    }
    throw std::runtime_error("NOT RUN: C4l world stimulus has no connected driver");
}
}
