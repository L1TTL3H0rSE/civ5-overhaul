#include "lua_host.h"
#include "m2_artdata.h"
namespace c3 {
static void artValue(LuaHost &host, lua_State *L, const J &value) {
    if (value.type != J::Object) { host.push(L, value); return; }
    lua_newtable(L);
    for (auto i = value.o.begin(); i != value.o.end(); ++i) {
        char *tail; long number = strtol(i->first.c_str(), &tail, 10);
        if (!i->first.empty() && !*tail) lua_pushinteger(L, number); else lua_pushlstring(L, i->first.data(), i->first.size());
        artValue(host, L, i->second); lua_rawset(L, -3);
    }
}
void LuaHost::initializeArtInfo() {
    if (services.count("ArtInfo")) return;
    lua_newtable(state); lua_newtable(state); closure(state, NULL, "ArtInfo.unavailable"); lua_setfield(state, -2, "__index"); lua_setmetatable(state, -2);
    lua_pushvalue(state, -1); services["ArtInfo"] = luaL_ref(state, LUA_REGISTRYINDEX); lua_setglobal(state, "ArtInfo");
    *(int *)lua_newuserdata(state, sizeof(int)) = 1; lua_newtable(state); closure(state, NULL, "ArtInfo.collect"); lua_setfield(state, -2, "__gc"); lua_setmetatable(state, -2);
    lua_pushvalue(state, -1); services["_ArtInfoListener"] = luaL_ref(state, LUA_REGISTRYINDEX); lua_setglobal(state, "_ArtInfoListener");
    // The retained listener has three own-provider update routes; source events are not Events.ArtInfo.
    const char *groups[] = {"resources_improvements", "units_members", "wonders"};
    for (int i = 0; i < 3; ++i) {
        closure(state, NULL, std::string("ArtInfo.refresh.") + groups[i]); services[std::string("art_listener.") + groups[i]] = luaL_ref(state, LUA_REGISTRYINDEX);
    }
    effects["art_info"]["table_created_before_contexts"] = true;
    effects["art_info"]["provider_status"] = "CL-C4G-ART-DATA: native registry order/resource events unavailable";
}
J artRegistryProjection(const J &registry) {
    require(registry.type == J::Object, "CL-C4G-ART-DATA: ordered art registry unavailable");
    J result = J::object(); const char *groups[] = {"Units", "UniqueUnits", "UnitMembers", "Wonders", "Resources", "Improvements"};
    const char *inputs[] = {"units", "units", "unit_members", "wonders", "resources", "improvements"};
    for (int i = 0; i < 6; ++i) if (registry[inputs[i]].type == J::Array) result[groups[i]] = J::object();
    int ordinary = 0, unique = 0;
    for (size_t i = 0; i < registry["units"].a.size(); ++i) {
        const J &source = registry["units"][i]; std::string type = source["Type"].str(); bool special = type.find("U_") != std::string::npos;
        size_t prefix = special ? 15 : 13;
        require(type.size() >= prefix, "MEASURE-C4J-ART-MALFORMED: short art unit identifier");
        J row = J::object(); row["Type"] = type.substr(prefix); row["MemberCount"] = source["MemberCount"]; row["TypeID"] = source["TypeID"];
        result[special ? "UniqueUnits" : "Units"][J(special ? unique++ : ordinary++).dump()] = row;
    }
    for (size_t i = 0; i < registry["unit_members"].a.size(); ++i) {
        const J &source = registry["unit_members"][i]; J row = J::object(); row["Type"] = source["Type"]; row["Scale"] = source["Scale"]; row["ModelFilename"] = source["ModelFilename"];
        result["UnitMembers"][source["Type"].str()] = row;
    }
    for (size_t i = 0; i < registry["wonders"].a.size(); ++i) {
        const J &source = registry["wonders"][i]; result["Wonders"][source["index"].dump()]["Type"] = source["Type"];
    }
    for (size_t i = 0; i < registry["resources"].a.size(); ++i) {
        const J &source = registry["resources"][i]; if (source["improvement"].str() == "ART_DEF_IMPROVEMENT_NONE") result["Resources"][source["index"].dump()]["Type"] = source["Type"];
    }
    for (size_t i = 0; i < registry["improvements"].a.size(); ++i) {
        const J &source = registry["improvements"][i]; J &improvement = result["Improvements"][source["improvement_index"].dump()];
        improvement["ImprovementType"] = source["ImprovementType"]; J &resource = improvement["ResourceTypes"][source["resource_index"].dump()];
        if (!resource.has("ResourceType")) resource["ResourceType"] = source["ResourceType"];
        int eraCode = (int)source["era"].num(), stateCode = (int)source["state"].num();
        J &era = resource["Eras"][source["era_index"].dump()]; const char *eras[] = {"AnyEra", "Ancient", "Medieval", "Industrial", "Modern"};
        era["EraName"] = eras[eraCode >= 1 && eraCode <= 4 ? eraCode : 0];
        era["States"][source["state_index"].dump()]["StateName"] = stateCode == 2 ? "Under Construction" : stateCode == 4 ? "Constructed" : stateCode == 8 ? "Pillaged" : "AnyState";
    }
    return result;
}
void LuaHost::refreshArtInfo(const std::string &family) {
    J registry = providerState.has("art_source_data") ? deriveArtRegistry(providerState["art_source_data"], providerState["art_parameters"])["registry"] : providerState["art_registry"];
    if (!family.empty()) {
        const char *keys[] = {"units", "unit_members", "wonders", "resources", "improvements"};
        for (int i = 0; i < 5; ++i) if (!((family == "units_members" && i < 2) || (family == "wonders" && i == 2) || (family == "resources_improvements" && i > 2))) registry.o.erase(keys[i]);
    }
    J result = artRegistryProjection(registry);
    lua_rawgeti(state, LUA_REGISTRYINDEX, services["ArtInfo"]);
    for (auto i = result.o.begin(); i != result.o.end(); ++i) { lua_pushlstring(state, i->first.data(), i->first.size()); artValue(*this, state, i->second); lua_rawset(state, -3); }
    lua_pop(state, 1); effects["art_info"]["provider_status"] = "supplied ordered registry refreshed";
}
}
