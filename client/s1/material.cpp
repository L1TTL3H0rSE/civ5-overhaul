#include "animation.h"
namespace s1 {
static void findNamed(const J &node, const std::string &name, const J *&found) {
    if (node.has(name)) {
        require(found == NULL || found->dump() == node[name].dump(), "ambiguous material field " + name);
        found = &node[name];
    }
    for (std::map<std::string, J>::const_iterator i = node.o.begin(); i != node.o.end(); ++i)
        if (i->first[0] != '_')
            findNamed(i->second, name, found);
    for (size_t i = 0; i < node.a.size(); ++i)
        findNamed(node[i], name, found);
}
static J field(const J &node, const std::string &name) {
    const J *found = NULL;
    findNamed(node, name, found);
    require(found != NULL, "missing material field " + name);
    return *found;
}
J materialOperation(Inputs &inputs, Gr2 &unit, const J &in) {
    J out = J::object();
    std::string op = in["operation"].str();
    if (op == "dds_header")
        return decodeDds(inputs.get(in["asset"].str()), false).header;
    if (op == "forest_alpha_test") {
        out["discard"] = in["sampled_alpha"].num() < 128. / 255;
        return out;
    }
    if (op == "lambert") {
        V3 n = V3(in["normal"]).unit(), light = V3(-.5, 1, .3).unit();
        if (!in["front_face"].boolean())
            n = n * -1;
        out["rgb"] = (V3(in["albedo"]) * (.3 + .7 * std::max(0., n.dot(light)))).json();
        out["alpha"] = 1.;
        return out;
    }
    J material = unit.root()["Meshes"][0]["MaterialBindings"][0]["Material"];
    if (op == "unit_material_metadata") {
        out["shader"] = field(material, "ShaderSet");
        out["alpha_mode"] = field(material, "AlphaMode");
        out["z_mode"] = field(material, "ZMode");
        out["alpha_ref"] = field(material, "AlphaRef");
        out["skin_bone_count"] = field(material, "SkinBoneCount");
        out["parameter_names"] = J::array();
        out["parameter_sizes"] = J::array();
        const J &extended = material["ExtendedData"];
        const J *dynamic = NULL;
        for (std::map<std::string, J>::const_iterator i = extended.o.begin(); i != extended.o.end(); ++i)
            if (i->second["ParamBlock"].str() == "UnitShaderSkinnedDynamicData") {
                require(dynamic == NULL, "duplicate dynamic parameter block");
                dynamic = &i->second;
            }
        require(dynamic != NULL, "missing dynamic parameter block");
        const J &names = (*dynamic)["ParamNames"], &sizes = (*dynamic)["ParamSize"];
        require(names.a.size() == (*dynamic)["ParamCount"].num() && names.a.size() == sizes.a.size(),
                "dynamic parameter lengths");
        for (size_t i = 0; i < names.a.size(); ++i) {
            require(names[i]["String"].type == J::String, "dynamic parameter name");
            out["parameter_names"].add(names[i]["String"]);
            out["parameter_sizes"].add(scalar(sizes[i]));
        }
        return out;
    }
    require(op == "unit_texture_binding", "material operation");
    const J &maps = material["Maps"];
    std::string target;
    for (size_t i = 0; i < maps.a.size(); ++i)
        if (maps[i]["Usage"].str() == in["sampler"].str()) {
            require(target.empty(), "duplicate sampler relation");
            target = field(maps[i]["Map"], "FromFileName").str();
        }
    require(!target.empty(), "missing sampler relation " + in["sampler"].str());
    out["asset"] = inputs.named(basename(target), "game/Resource/DX9/UnitsTextures.fpk");
    return out;
}
} // namespace s1
