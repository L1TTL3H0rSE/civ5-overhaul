#include "m2_artdata.h"
#include <float.h>
namespace c3 {
double artScale(const J &value, double multiplier) {
    require(value.type == J::Number && _finite(value.num()) && _finite(multiplier) && multiplier > 0,
            "MEASURE-C4J-ART-MALFORMED: finite scale and positive supplied multiplier required");
    float scale = (float)value.num(); if (scale <= 0) scale = 1;
    return (float)(scale * (float)multiplier);
}
int artEra(const std::string &value) {
    const char *names[] = {"Ancient", "Medieval", "Industrial", "Modern"};
    for (int i = 0; i < 4; ++i) if (value == names[i]) return i + 1;
    return 0;
}
int artState(const std::string &value) {
    return value == "UnderConstruction" ? 2 : value == "Constructed" ? 4 : value == "Pillaged" ? 8 : 1;
}
J artMemberGroups(const J &memberTypes, const J &links, double multiplier) {
    require(_finite(multiplier) && multiplier > 0, "supplied positive art count multiplier required");
    std::set<std::string> members; for (size_t i = 0; i < memberTypes.a.size(); ++i) members.insert(memberTypes[i].str());
    J out = J::object(); out["MemberCount"] = 0; out["accepted"] = J::array(); int total = 0;
    for (size_t i = 0; i < links.a.size(); ++i) {
        const J &link = links[i]; require(link.a.size() == 2 && link[1].type == J::Number, "art link Type/count required");
        if (!members.count(link[0].str()) || link[1].num() <= 0) continue;
        double scaled = link[1].num() * multiplier;
        require(_finite(scaled) && scaled <= 2147483647, "MEASURE-C4J-ART-MALFORMED: member count overflow");
        int count = std::max(1, (int)scaled); if (count > 32 - total) continue;
        J row = J::object(); row["member_type"] = link[0]; row["count"] = count;
        out["accepted"].add(row); total += count;
    }
    out["MemberCount"] = total; return out;
}
J artWonderIndices(const J &files) {
    J rows = J::array(); std::map<std::string, int> types; int position = 0;
    for (size_t f = 0; f < files.a.size(); ++f) for (size_t i = 0; i < files[f].a.size(); ++i, ++position) {
        std::string type = files[f][i].str().substr(0, 127); require(!type.empty(), "art wonder Type required");
        if (!types.count(type)) types[type] = position;
        J row = J::object(); row["Type"] = type; row["index"] = types[type]; rows.add(row);
    }
    return rows;
}
J deriveArtRegistry(const J &data, const J &parameters) {
    J out = J::object(), registry = J::object();
    if (data.has("members")) {
        require(parameters["member_scale"].type == J::Number && parameters["member_count_multiplier"].type == J::Number,
                "MEASURE-C4J-ART-MODE: explicit graphics parameters required");
        registry["unit_members"] = J::array(); J memberTypes = J::array();
        for (size_t i = 0; i < data["members"].a.size(); ++i) {
            const J &source = data["members"][i]; J row = J::object();
            require(source["Type"].type == J::String && source["Model"].type == J::String, "art member Type/Model required");
            row["Type"] = source["Type"]; row["Scale"] = artScale(source["Scale"], parameters["member_scale"].num());
            row["ModelFilename"] = source["Model"].str().substr(0, 127);
            registry["unit_members"].add(row); memberTypes.add(source["Type"]);
        }
        if (data.has("units")) {
            registry["units"] = J::array(); out["unit_attachments"] = J::array(); std::map<std::string, int> types;
            for (size_t i = 0; i < data["units"].a.size(); ++i) {
                const J &source = data["units"][i]; std::string type = source["Type"].str();
                require(!type.empty() && type.size() <= 127, "MEASURE-C4J-ART-MALFORMED: art unit identifier");
                if (!types.count(type)) types[type] = (int)i;
                J links = J::array();
                for (size_t k = 0; k < data["links"].a.size(); ++k) if (data["links"][k]["UnitInfoType"].str() == type) {
                    J link = J::array(); link.add(data["links"][k]["UnitMemberInfoType"]); link.add(data["links"][k]["NumMembers"]); links.add(link);
                }
                J groups = artMemberGroups(memberTypes, links, parameters["member_count_multiplier"].num());
                J row = J::object(); row["Type"] = type; row["TypeID"] = types[type]; row["MemberCount"] = groups["MemberCount"];
                registry["units"].add(row); row["Formation"] = source["Formation"]; row["members"] = groups["accepted"];
                out["unit_attachments"].add(row);
            }
        }
    }
    if (data.has("landmark_types")) {
        std::map<std::string, int> types;
        for (size_t i = 0; i < data["landmark_types"].a.size(); ++i) types[data["landmark_types"][i].str()] = (int)i;
        registry["resources"] = J::array(); registry["improvements"] = J::array(); out["landmark_attachments"] = J::array();
        for (size_t i = 0; i < data["landmarks"].a.size(); ++i) {
            const J &source = data["landmarks"][i]; std::string improvement = source["ImprovementType"].str(), resource = source["ResourceType"].str();
            J attachment = source; attachment["effective_scale"] = artScale(source["Scale"]); out["landmark_attachments"].add(attachment);
            J row = J::object();
            if (improvement == "ART_DEF_IMPROVEMENT_NONE") {
                require(types.count(resource), "MEASURE-C4J-ART-MALFORMED: resource absent from shared dictionary");
                row["index"] = types[resource]; row["Type"] = resource; row["improvement"] = improvement; registry["resources"].add(row);
            } else if (improvement.find("ART_DEF_IMPROVEMENT_") != std::string::npos) {
                require(types.count(improvement), "art improvement absent from shared dictionary");
                row["improvement_index"] = types[improvement]; row["ImprovementType"] = improvement;
                row["resource_index"] = types.count(resource) ? types[resource] : resource == "ART_DEF_RESOURCE_ALL" ? -2 : -1;
                row["ResourceType"] = resource; row["era"] = row["era_index"] = artEra(source["Era"].str());
                row["state"] = row["state_index"] = artState(source["State"].str()); registry["improvements"].add(row);
            }
        }
    }
    if (data.has("wonder_files")) {
        J types = J::array();
        for (size_t f = 0; f < data["wonder_files"].a.size(); ++f) {
            J file = J::array(); for (size_t i = 0; i < data["wonder_files"][f].a.size(); ++i) file.add(data["wonder_files"][f][i]["Type"]); types.add(file);
        }
        registry["wonders"] = artWonderIndices(types); out["wonder_attachments"] = J::array(); int position = 0;
        for (size_t f = 0; f < data["wonder_files"].a.size(); ++f) for (size_t i = 0; i < data["wonder_files"][f].a.size(); ++i, ++position) {
            const J &source = data["wonder_files"][f][i]; std::string type = source["Type"].str().substr(0, 127);
            require(!type.empty() && !source["WonderArtStates"].a.empty(), "MEASURE-C4J-ART-MALFORMED: valid first wonder state required");
            J row = registry["wonders"][position];
            const J &state = source["WonderArtStates"][0]; std::string scaleText = state["fScale"].str(); char *tail; double scale = strtod(scaleText.c_str(), &tail);
            require(state["fScale"].type == J::String && *tail == 0 && state["Granny"].type == J::String, "valid wonder scale/model required");
            row["Scale"] = artScale(J(scale)); row["ModelFilename"] = state["Granny"].str().substr(0, 127); out["wonder_attachments"].add(row);
        }
    }
    out["registry"] = registry; out["registries"] = artRegistryProjection(registry); return out;
}
}
