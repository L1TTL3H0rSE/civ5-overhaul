#include "vector_probe.h"
#include "c6_world.h"
#include "sv.h"
namespace c3 {
static J rawC6(const J &values) { J a=J::array();for(size_t i=0;i<values.a.size();++i) a.add(values[i]["value"]);return a; }
J c6hVector(Vfs &v,const std::string &family,const J &in) {
    J out=J::object();
    if(family=="C6-WORLD") {
        if(in.has("source") || in.has("source_piece") || in.has("coast_style") || in.has("consumer"))
            throw std::runtime_error("NOT RUN: C6h source/DATA behavior requires the source-owned loader/consumer stimulus");
        if(in.has("operation") || in["operation"].str()=="grid_hex_round_trip") {
            v.profile["provider_state"]["native_surface"]=true;UI ui(v,1920,1080,1,false);MenuProbe p(ui);
            p.context=ui.create(parseXml("<Context/>"),NULL,NULL,"C6h-API");p.lua.providerState["world_basis"]=c6WorldBasis(166,118,false);
            p.lua.providerState["loaded_state"]["native_map_provider_present"]=in["loaded_map"].boolean(true);p.start();
            std::string op=in["operation"].str();J grid=in["grid"],cube=c6Cube((int)grid[0].num(),(int)grid[1].num());
            J xy=J::object();xy["x"]=grid[0];xy["y"]=grid[1];J a=J::array();a.add(xy);
            if(op=="grid_hex_round_trip") {
                out["hex_table"]=rawC6(p.call("ToHexFromGrid",a))[0];
                out["grid_returns"]=rawC6(p.call("ToGridFromHex",numbers(cube[0].num(),cube[1].num())));out["cube"]=cube;
            } else {
                J result=rawC6(p.call(op,op=="GridToWorld" ? grid : a));out["result_count"]=(int)result.a.size();
                if(op=="GridToWorld") out["result_values"]=result;else out["result_table"]=result[0];
            } return out;
        }
        if(in.has("dimensions")) {
            out=c6WorldBasis((int)in["dimensions"][0].num(),(int)in["dimensions"][1].num(),in["wrap_x"].boolean());
            if(in.has("grid")) { out["world_xy"]=c6WorldXY(out,c6Cube((int)in["grid"][0].num(),(int)in["grid"][1].num()));out["w"]=1;out["loaded_z_known"]=false;out["tolerance"]=.003; }return out;
        }
        if(in.has("raw_sample")) { out=c6Height((int)in["index"][0].num(),(int)in["index"][1].num(),in["raster"],(int)in["mode"].num(),(int)in["wrap_stride"].num(),in["raw_sample"],in["sz"].num((float).2));out["tolerance"]=.00001;return out; }
        if(in.has("values")) { out["stored"]=c6Flow(in["values"]);out["skip_gpu"]=!in["known_water_resource_present"].boolean();return out; }
    }
    if(family=="C6-CAMERA3D") {
        if(in.has("setting")) throw std::runtime_error("NOT RUN: C6h owner configuration DATA is not a loaded camera observation");
        if(in.has("phase")) {
            std::string phase=in["phase"].str();
            if(phase=="controller reset") return parseJson("{\"step\":2,\"base_height\":50,\"min\":11,\"max\":20.5,\"reset_u\":7,\"loaded_camera\":false}");
            J view=J::array();for(int y=0;y<4;++y) { J row=J::array();for(int x=0;x<4;++x) row.add(x==y ? 1 : 0);view.add(row); }
            out["view"]=view;out["near"]=1;out["far"]=10000;
            if(phase=="base main-camera constructor") { out["fov_y"]=45;out["aspect"]=(float)(4./3); }
            if(phase=="startup before focus") {
                float c=(float)cos(in["pitch"].num()),s=(float)sin(in["pitch"].num());out["view"][1][1]=c;out["view"][1][2]=-s;out["view"][2][1]=s;out["view"][2][2]=c;out["view"][3][2]=-in["backward_distance"].num();
                out["near"]=50;out["focus"]=numbers(0,0,0);out["loaded_owner_camera"]=false;
            }return out;
        }
        if(in.has("supplied_diagonal_degrees")) { double d=in["supplied_diagonal_degrees"].num(),a=in["supplied_aspect"].num();require(d>0 && a>0,"C6 supplied FOV getter/aspect");out["fov_y"]=std::max(26.5,sqrt(d*d/(1+a*a)));out["owner_getter_observed"]=false;return out; }
        if(in.has("u")) {
            double u=std::max(in["min"].num(),std::min(in["max"].num(),in["u"].num()+in["step"].num()*in["delta"].num()));
            volatile double base=2.7182817459106445;out["u"]=u;out["target_z"]=50*pow(base,u*(float).15);out["tolerance"]=.003;return out;
        }
        if(in.has("eye")) {
            const J &eye=in["eye"],&axis=in["backward_axis"],&world=in["world_bounds"],&config=in["configured_bounds"];
            require(axis[2].num()!=0,"C6 nonhorizontal camera axis");double correction=(eye[2].num()-world[2][0].num())*(-1/axis[2].num())*axis[1].num(),x=eye[0].num(),y=eye[1].num()+correction;
            if(in["wrap_x"].boolean()) { double lo=world[0][0].num(),period=world[0][1].num()-lo;require(period>0,"C6 wrap bounds");x=lo+(x-lo)-floor((x-lo)/period)*period; }
            out["correction"]=correction;out["test_x"]=x;out["focus_y"]=y;out["eye_rewritten"]=false;
            out["accepted"]=y>=world[1][0].num() && y<=world[1][1].num() && y>=config[1][0].num() && y<=config[1][1].num() && x>=config[0][0].num() && x<=config[0][1].num();return out;
        }
        if(in.has("projected_candidates")) {
            out=c6Anchor(in["projected_candidates"],in["viewport"],in["extents"]);out["position"]=out["screen_position"];out["caller_has_depth_test"]=false;
            if(in["render_in_world"].boolean()) { out["stored_world"]=in["old_stored_world"];if(!out["culled"].boolean()) { out["stored_world"]=J::array();for(int i=0;i<3;++i) out["stored_world"].add(in["world"][i].num()+in["copy_translation"][i].num()); } }return out;
        }
        if(in.has("projection")) { out["screen_depth"]=c6Project(in["world"],in["view"],in["projection"],in["viewport"]);out["tolerance"]=.00001;return out; }
    }
    if(family=="C6-PICK3D") {
        if(in.has("unprojected_near")) return c6HoverPlane(in["unprojected_near"],in["unprojected_far"],in["sz"].num());
        if(in.has("normalized_cursor")) {
            J point=numbers(in["normalized_cursor"][0].num(),in["normalized_cursor"][1].num(),0);
            J a=c6Unproject(point,in["view"],in["projection"]);point[2]=1;J b=c6Unproject(point,in["view"],in["projection"]);
            out=c6HoverPlane(a,b,(float).2);out["tolerance"]=.003;return out;
        }
        if(in.has("world_xy")) {
            J basis=c6WorldBasis((int)in["dimensions"][0].num(),(int)in["dimensions"][1].num(),false);
            out["cube"]=c6RoundCube(c6WorldCube(basis,in["world_xy"]));out["grid"]=c6Grid(out["cube"]);out["core_map_acceptance_not_tested"]=true;return out;
        }
        if(in.has("cube")) { out["rounded"]=c6RoundCube(in["cube"]);return out; }
        if(in.has("candidate_cube")) {
            UI ui(v,1920,1080,1,false);LuaHost lua(ui);svInitialize(lua);lua.providerState["sv"]["mouse_cube"]=in["old_cube"];lua.providerState["sv"]["mouse_grid"]=in["old_stored_grid"];
            bool posted=svHover(lua,c6Grid(in["candidate_cube"]),in["enabled"].boolean());out["stored_grid"]=lua.providerState["sv"]["mouse_grid"];out["event"]=posted;out["store_before_event"]=posted && lua.pending.back().args.dump()==out["stored_grid"].dump();return out;
        }
        if(in.has("stored_hover")) throw std::runtime_error("NOT RUN: C6h source Map.GetPlot consumer requires a real supplied plot provider");
    }
    throw std::runtime_error("NOT RUN: C6h stimulus has no connected behavior driver");
}
}
