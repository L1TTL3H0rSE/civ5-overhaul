#include "play3d.h"
#include "lua_host.h"
#include "m2_surface.h"
#include "c6_world.h"
namespace c3 {
int LuaHost::nativeRenderCall(lua_State *L, Node *node, const std::string &name) {
    if (!nativeEnabled()) return -1;
    if (name.substr(0, 6) == "Water_" || name == "FOW_SetAll" || name == "Ice_Reload" || name == "Waves_Reload" || name == "ReloadTextures") {
        const J &entry = nativeEntry(name); const J &arity = entry["arity"]["actual_stack_exact"];
        if (arity.type == J::Number && lua_gettop(L) != arity.num()) { ui.issue(name, "invalid native argument count; zero results", node); return 0; }
        J &water = providerState["water"];
        if (name == "Water_SetAutoReload") { water["auto_reload"] = lua_toboolean(L, 1) != 0; return 0; }
        if (name == "Water_SetAmplitude" || name == "Water_SetGradientScale") { (void)lua_tointeger(L, 1); return 0; }
        if (name == "Water_SetSpeed" || name == "Water_SetScale") {
            water[name == "Water_SetSpeed" ? "speed" : "scale"] = (float)((float)lua_tointeger(L, 1) * (name == "Water_SetSpeed" ? 0.01f : 0.001f)); return 0;
        }
        if (name == "Water_SetSpec") {
            // The pinned VC90 runtime has pow, but not clang's constant-base exp2 replacement.
            volatile double base = 2.;
            water["spec"] = J::array(); for (int i = 1; i <= 2; ++i) water["spec"].add((float)pow(base, (int)lua_tointeger(L, i) / 4.)); return 0;
        }
        if (name == "Water_SetFlowParameters") {
            water["flow"] = c6Flow(numbers((int)lua_tointeger(L, 1), (int)lua_tointeger(L, 2), (int)lua_tointeger(L, 3)));
            require(providerState["water_resources_present"].type == J::Bool, "CL-C4G-WORLD-C6: water resource presence unavailable");
            require(!providerState["water_resources_present"].boolean(), "CL-C4G-WORLD-C6: flow resource refresh unavailable"); return 0;
        }
        if (name == "FOW_SetAll") {
            double value = lua_tonumber(L, 1); require(value >= 0 && value <= 2147483647. && floor(value) == value, "MEASURE-C4G-RENDERAPI: unqualified fog input");
            J request = J::object(); request["native_fog"] = value == 0 ? 2 : value == 2 ? 1 : 0; request["pending"] = true;
            request["presented_image_proven"] = false; effects["fog_request"] = request;
            if (!providerState.has("render_requests")) providerState["render_requests"] = J::array();
            request["operation"] = name; providerState["render_requests"].add(request); return 0;
        }
        throw std::runtime_error("CL-C4G-WORLD-C6: actual resource operation unavailable: " + name);
    }
    if (name == "getEndTurnTimerLength") {
        require(providerState["pregame_timer_length"].type == J::Number, "CL-C4G-PREGAME: timer-length interface unavailable; copied CL5 clocks retained separately");
        lua_pushnumber(L, (float)providerState["pregame_timer_length"].num()); return 1;
    }
    if (name == "UnitMoving") {
        J request = J::array(); request.add((int)lua_tointeger(L, 1)); request.add((int)lua_tointeger(L, 2)); effects["unit_moving_query"] = request;
        throw std::runtime_error("CL-C4G-WORLD-C6: render-unit interpolation and native core identity predicate unavailable");
    }
    if (name == "ToHexFromGrid" || name == "HexToWorld" || name == "ToGridFromHex") {
        bool fromHex = name == "ToGridFromHex", world = name == "HexToWorld";
        if (!fromHex && lua_gettop(L) != 1) { ui.issue(name, "exact one vector required; zero results", node); return 0; }
        J key = J::array(), measuredCube=J::array();
        if (fromHex) { key.add((int)lua_tointeger(L, 1)); key.add((int)lua_tointeger(L, 2)); }
        else {
            luaL_checktype(L, 1, LUA_TTABLE); const char *fields[] = {"x", "y", "z"};
            for (int i = 0; i < (world ? 3 : 2); ++i) {
                lua_getfield(L, 1, fields[i]);
                if(world) measuredCube.add(lua_type(L,-1)==LUA_TNUMBER ? J(lua_tonumber(L,-1)) : J());
                key.add(world ? J((float)lua_tonumber(L, -1)) : J((int)lua_tointeger(L, -1))); lua_pop(L, 1);
            }
        }
        const J &loaded = providerState["loaded_state"]; J result;
        if (world && loaded["native_map_provider_present"].type == J::Bool && !loaded["native_map_provider_present"].boolean()) result = parseJson("{\"x\":0,\"y\":0,\"z\":0,\"w\":0}");
        else result = providerState["world_conversions"][name][key.dump()];
        if (result.type==J::Null && providerState["world_basis"]["orientation"].str()=="identity") {
            if (fromHex) result=c6Grid(key);
            else if (world) {
                J tuple=play3dWorldTuple(*this,key);
                if(tuple.type==J::Null && !providerState["play3d"].boolean()) tuple=c6MeasuredWorldTuple(*this,measuredCube,L,node);
                if(tuple.type==J::Null) tuple=c6WorldTuple(providerState["world_basis"],key,providerState["world_terrain"]);
                const char *fields[]={"x","y","z","w"};result=J::object();for(int i=0;i<4;++i) result[fields[i]]=tuple[i];
            } else { J cube=c6Cube((int)key[0].num(),(int)key[1].num());result=J::object();result["x"]=cube[0];result["y"]=cube[1]; }
        }
        require(result.type != J::Null, "CL-C4G-WORLD-C6: native orientation/terrain/projection conversion unavailable: " + name);
        if (fromHex) { require(result.a.size() == 2, "grid result pair required"); push(L, result[0]); push(L, result[1]); return 2; }
        push(L, result);
        if (world && result["z"].type == J::Null) {
            unresolvedZ(L, node, name, "issued"); lua_pushnumber(L, std::numeric_limits<double>::quiet_NaN()); lua_setfield(L, -2, "z");
        }
        return 1;
    }
    return -1;
}
}
