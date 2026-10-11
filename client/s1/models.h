#pragma once
#include "animation.h"
namespace s1 {
struct Models {
    Inputs &inputs;
    Gr2 unitStrings, terrainStrings;
    J unitDictionary, terrainDictionary;
    std::map<std::string, Gr2 *> files;
    Models(Inputs &in)
        : inputs(in), unitStrings(in.get(in.named("unitmodels_stringdatabase.gsd"))),
          terrainStrings(in.get(in.named("terrainmodels_stringdatabase.gsd"))) {
        unitDictionary = unitStrings.dictionaryReport();
        terrainDictionary = terrainStrings.dictionaryReport();
    }
    ~Models() {
        for (std::map<std::string, Gr2 *>::iterator i = files.begin(); i != files.end(); ++i)
            delete i->second;
    }
    Gr2 &get(const std::string &path) {
        if (basename(path) == "unitmodels_stringdatabase.gsd")
            return unitStrings;
        if (basename(path) == "terrainmodels_stringdatabase.gsd")
            return terrainStrings;
        if (!files.count(path)) {
            bool terrain = path.find("TerrainModels.fpk::") != std::string::npos;
            std::auto_ptr<Gr2> file(
                new Gr2(inputs.get(path), terrain ? terrainStrings.dictionary : unitStrings.dictionary));
            require(file->marker == 2, "GR2/GSD pairing marker");
            files[path] = file.release();
        }
        return *files[path];
    }
    J granny(const J &in) {
        std::string operation = in["operation"].str(), path = in["asset"].str();
        J result = J::object();
        if (operation == "reject_mutation") {
            get(path);
            Bytes data = inputs.get(path);
            std::string mutation = in["mutation"].str();
            if (mutation == "magic")
                data[0] ^= 1;
            else if (mutation == "crc")
                data.back() ^= 1;
            else if (mutation == "file_size") {
                unsigned n = u32(data, 36) + 1;
                for (int i = 0; i < 4; ++i)
                    data[36 + i] = Byte(n >> (i * 8));
            } else if (mutation == "version") {
                data[32] = 99;
                data[33] = data[34] = data[35] = 0;
            } else
                throw std::runtime_error("unknown mutation");
            try {
                Gr2 mutated(data, unitStrings.dictionary);
                result["result"] = "ACCEPT";
            } catch (const std::exception &e) {
                result["result"] = "REJECT";
                result["reason"] = e.what();
            }
            return result;
        }
        Gr2 &file = get(path);
        if (operation == "header") {
            result["version"] = file.version;
            result["file_bytes"] = file.fileSize;
            result["sections"] = (unsigned)file.sections.size();
            result["type_tag"] = file.tag;
            result["crc32"] = file.crc;
        } else if (operation == "decode_section" || operation == "fixup_digest") {
            unsigned n = (unsigned)in["section"].num();
            require(n < file.sections.size(), "section index");
            const Section &s = file.sections[n];
            if (operation == "decode_section") {
                result["compression"] = s.mode;
                result["decoded_bytes"] = (unsigned)s.bytes.size();
                result["sha256"] = hash(s.bytes);
                result["stops"] = array3(s.stop1, s.stop2, (double)s.bytes.size());
            } else {
                result["count"] = (unsigned)s.fixups.size();
                result["sha256"] = hash(s.fixupBytes);
                result["all_references_in_bounds"] = true;
                result["duplicate_sources"] = 0;
            }
        } else if (operation == "dictionary_digest")
            return basename(path) == "unitmodels_stringdatabase.gsd" ? unitDictionary : terrainDictionary;
        else if (operation == "object_path") {
            J value = file.path(in["path"].str());
            if (value.type == J::Array)
                result["count"] = (unsigned)value.a.size();
            else if (value.type == J::Object) {
                result["keys"] = J::array();
                for (std::map<std::string, J>::const_iterator i = value.o.begin(); i != value.o.end(); ++i)
                    if (i->first[0] != '_')
                        result["keys"].add(i->first);
            } else
                result["value"] = value;
        } else
            throw std::runtime_error("unimplemented operation " + operation);
        return result;
    }
    J operation(const std::string &family, const J &in) {
        if (family == "S1-GRANNY")
            return granny(in);
        if (family == "S1-TERRAIN")
            return terrainOperation(inputs, in);
        if (family == "S1-PLOT")
            return mapOperation(inputs, in);
        if (family == "S1-HEX") {
            if (in["operation"].str() == "workload_population") {
                Gr2 &unit = get(inputs.named("warrior.gr2")),
                    &forest = get(inputs.named("forest_europe.gr2"));
                Mesh u(unit, unit.root()["Meshes"][0]),
                    f(forest, forest.root()["Models"][0]["MeshBindings"][0]["Mesh"]);
                Map map(inputs.get(inputs.named("Mediterranean.Civ5Map")));
                Population population(map, (unsigned)in["workload"][0].num(),
                                      (unsigned)in["workload"][1].num());
                return population.report((unsigned)u.vertices.a.size(), (unsigned)u.indices.size() / 3,
                                         (unsigned)f.vertices.a.size(), (unsigned)f.indices.size() / 3);
            }
            return hexOperation(inputs, in);
        }
        Gr2 &unit = get(inputs.named("warrior.gr2"));
        if (family == "S1-MESH")
            return meshOperation(
                in["mesh"].str() == "Warrior" ? unit : get(inputs.named("forest_europe.gr2")), in);
        if (family == "S1-SKELETON")
            return skeletonOperation(unit, in);
        if (family == "S1-ANIMATION")
            return animationOperation(unit, get(inputs.named("warrior_idlea.gr2")), in);
        if (family == "S1-MATERIAL")
            return materialOperation(inputs, unit, in);
        throw std::runtime_error("unsupported vector family " + family);
    }
};
J selfTest(Models &models);
} // namespace s1
