#include "lua_host.h"
#include "m2_artdata.h"
namespace c3 {
void c4pInstallArtInfo(LuaHost &host) {
    const J &prepared = host.ui.vfs.profile["c4p_wonder_data"];
    if (prepared.type == J::Null) return;
    require(host.coreHandle && host.contexts.empty(), "C7c art reload precedes original context construction");
    J reload = host.modRows("SELECT m.ModID,m.Version FROM Mods m JOIN ModProperties p "
        "ON m.ModID=p.ModID AND m.Version=p.Version WHERE m.Activated=1 AND p.Name='ReloadUnitSystem' AND p.Value='1'");
    require(!reload.a.empty(), "MEASURE-C7C-ART-RUNTIME: no active ReloadUnitSystem=1 owner for flags2");
    std::string config = host.ui.vfs.user + "/UnitVisConfig.ini";
    DWORD attrs = GetFileAttributesW(wide(config).c_str()), error = GetLastError();
    require(attrs == INVALID_FILE_ATTRIBUTES && error == ERROR_FILE_NOT_FOUND,
        "MEASURE-C7C-ART-RUNTIME: only the qualified absent UnitVisConfig normal profile is enabled");
    const J &files = prepared["files"], &wonders = prepared["rows"];
    require(files.type == J::Array && !files.a.empty() && files.a.size() == wonders.a.size(), "C7c hashed wonder DATA required");
    for (size_t i = 0; i < files.a.size(); ++i) {
        std::string path = files[i]["path"].str(); size_t split = path.find('!');
        if (split != std::string::npos) path.replace(split, 1, "::");
        Bytes bytes = host.ui.vfs.read(path);
        require(bytes.size() == files[i]["bytes"].num() && hash(bytes) == files[i]["sha256"].str(), "C7c wonder source changed");
        require(wonders[i].type == J::Array && wonders[i].a.size() == files[i]["records"].num(), "C7c raw wonder row count");
    }
    Database &db = host.dataView(); J data = J::object();
    J types = db.query("select distinct ImprovementType from ArtDefine_Landmarks where ImprovementType <> 'ART_DEF_IMPROVEMENT_NONE' "
        "union select distinct ResourceType from ArtDefine_Landmarks where ImprovementType = 'ART_DEF_IMPROVEMENT_NONE' and ResourceType <> 'ART_DEF_RESOURCE_NONE'");
    data["landmark_types"] = J::array();
    for (size_t i = 0; i < types.a.size(); ++i) data["landmark_types"].add(types[i]["ImprovementType"]);
    data["units"] = db.query("SELECT * FROM ArtDefine_UnitInfos");
    data["members"] = db.query("SELECT * FROM ArtDefine_UnitMemberInfos");
    data["links"] = db.query("SELECT * FROM ArtDefine_UnitInfoMemberInfos");
    data["landmarks"] = db.query("select ImprovementType, ResourceType, Era, State, Scale, TerrainContour, Model, LayoutHandler, Tech from ArtDefine_Landmarks");
    data["wonder_files"] = wonders;
    J parameters = J::object();
    parameters["member_scale"] = (float)(100.f * .01f);
    parameters["member_count_multiplier"] = (float)(100.f * .01f);
    host.providerState["art_source_data"] = data;
    host.providerState["art_parameters"] = parameters;
    host.refreshArtInfo();
    J &receipt = host.effects["c4p_art_reload"];
    receipt["flags"] = 2; receipt["reload_mods"] = reload; receipt["parameters"] = parameters;
    receipt["unitvis_path"] = config; receipt["unitvis_exists"] = false;
    receipt["sources"] = files; receipt["registry"] = deriveArtRegistry(data, parameters)["registries"];
    receipt["scope"] = "own client completed flags2 reload from real DATA before contexts; original final-session mode NOT VERIFIED";
}
}
