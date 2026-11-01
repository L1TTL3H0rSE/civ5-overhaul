#include "play3d.h"
#include "lua_host.h"
#include "c6_world.h"
namespace c3 {
int LuaHost::hudProviderCall(lua_State *L, Node *node, const std::string &name) {
    if (name != "GridToWorld" && name != "GetOverlayLegend") return -1;
    const J &loaded = providerState["loaded_state"];
    if (name == "GridToWorld") {
        int x = (int)lua_tointeger(L, 1), y = (int)lua_tointeger(L, 2);
        require(loaded["native_map_provider_present"].type == J::Bool, "UNKNOWN C6-MAP-WORLD provider; loaded map is not no-map");
        J result = J::array();
        if (!loaded["native_map_provider_present"].boolean()) for (int i = 0; i < 4; ++i) result.add(0);
        else result = loaded["world_conversions"][J(x).dump() + "," + J(y).dump()];
        if (result.type==J::Null && providerState.has("world_basis")) {
            result=play3dWorldTuple(*this,c6Cube(x,y));
            if(result.type==J::Null && !providerState["play3d"].boolean()) result=c6MeasuredWorldTuple(*this,c6Cube(x,y),L,node);
            if(result.type==J::Null) result=c6WorldTuple(providerState["world_basis"],c6Cube(x,y),providerState["world_terrain"]);
        }
        require(result.a.size() == 4, "UNKNOWN qualified C6 GridToWorld coordinate result");
        for (int i = 0; i < 4; ++i) {
            if (i == 2 && result[i].type == J::Null) { unresolvedZ(L, node, name, "issued"); lua_pushnumber(L, std::numeric_limits<double>::quiet_NaN()); continue; }
            require(result[i].type == J::Number, "GridToWorld numeric component required"); push(L, result[i]);
        }
        return 4;
    }
    require(loaded["native_overlay_mode"].type == J::Number, "UNKNOWN native strategic-overlay mode; dropdown index is not native mode");
    int mode = (int)loaded["native_overlay_mode"].num();
    if (mode != 4 && mode != 5 && mode != 6 && mode != 7 && mode != 9) return 0;
    J contract = jsonFile("client/spec/c4e-overlay-legend.json");
    J rows = J::array();
    if (mode != 6) rows = contract["fixed_rows"][J(mode).dump()];
    else {
        const J &infos = coreHandle ? providerState["cl6_unit_combat_infos"] : loaded["unit_combat_class_infos"];
        require(infos.type == J::Array, "UNKNOWN core UnitCombatClass info bridge");
        const J &palette = contract["palette_rgb_bytes"];
        require(palette.a.size() == 20, "C4e UnitCombat palette contract");
        float reciprocal = (float)contract["palette_reciprocal"].num();
        for (size_t i = 0; i < infos.a.size(); ++i) {
            if (infos[i].type == J::Null) continue;
            J description = coreHandle ? infos[i]["Description"] : infos[i];
            int index = coreHandle ? (int)infos[i]["ProviderIndex"].num(-1) : (int)i;
            require(description.type == J::String && index >= 0, "UnitCombat description/provider index required");
            J row = J::object(); row["Name"] = description;
            const char *components[] = {"R", "G", "B"};
            for (int c = 0; c < 3; ++c) row["Color"][components[c]] = (float)((float)palette[index % 20][c].num() * reciprocal);
            rows.add(row);
        }
    }
    push(L, rows); return 1;
}
}
