#include "scene_data.h"
namespace s1 {
J Instance::json() const {
    J out = J::object();
    out["plot"] = numbers(x, y);
    out["kind"] = (kind == "forest" || kind == "warrior") ? kind : "terrain";
    out["ordinal"] = ordinal;
    if (kind != "forest" && kind != "warrior")
        out["terrain_kind"] = kind;
    out["position"] = position.json();
    out["yaw_degrees"] = yaw;
    out["phase_seconds"] = phase;
    return out;
}
Scene::Scene(Models &m, bool heavy)
    : models(m), unitFile(m.get(m.inputs.named("warrior.gr2"))),
      treeFile(m.get(m.inputs.named("forest_europe.gr2"))),
      unit(unitFile, unitFile.root()["Models"][0]["MeshBindings"][0]["Mesh"]),
      tree(treeFile, treeFile.root()["Models"][0]["MeshBindings"][0]["Mesh"]),
      skeleton(unitFile.root()["Models"][0]["Skeleton"], unit),
      idle(m.get(m.inputs.named("warrior_idlea.gr2")).root()["Animations"][0]),
      map(m.inputs.get(m.inputs.named("Mediterranean.Civ5Map"))), width(heavy ? 40 : 7), height(width),
      population(map, width, height) {
    const Bytes &xmlBytes = m.inputs.get(m.inputs.named("warrior.fxsxml"));
    Xml dependencies = parseXml(std::string(xmlBytes.begin(), xmlBytes.end()));
    require(dependencies.tag == "Asset", "FXSXML root");
    dependencyAudit = J::object();
    dependencyAudit["textures"] = J::array();
    for (size_t i = 0; i < dependencies.children.size(); ++i) {
        const Xml &node = dependencies.children[i];
        if (node.tag == "Mesh") {
            require(!dependencyAudit.has("mesh"), "duplicate FXSXML mesh");
            dependencyAudit["mesh"] = m.inputs.named(node.get("file"), "game/Resource/Common/UnitModels.fpk");
        } else if (node.tag == "Animation" && node.get("ec") == "1000") {
            require(!dependencyAudit.has("idle"), "duplicate FXSXML IdleA");
            dependencyAudit["idle"] = m.inputs.named(node.get("file"), "game/Resource/Common/UnitModels.fpk");
        } else if (node.tag == "Texture") {
            dependencyAudit["textures"].add(
                m.inputs.named(node.get("file"), "game/Resource/DX9/UnitsTextures.fpk"));
        }
    }
    require(dependencyAudit["mesh"].str() == m.inputs.named("warrior.gr2") &&
                dependencyAudit["idle"].str() == m.inputs.named("warrior_idlea.gr2"),
            "FXSXML scene relations");
    const char *kinds[] = {"grass", "grass_hill", "plains", "plains_hill", "mountain"};
    for (int i = 0; i < 5; ++i)
        pieces.push_back(Piece(m.inputs, kinds[i]));
    V3 low(1e30, 1e30, 1e30), high(-1e30, -1e30, -1e30);
    for (size_t i = 0; i < tree.vertices.a.size(); ++i) {
        V3 p(tree.vertices[i]["Position"]);
        low.x = std::min(low.x, p.x);
        low.y = std::min(low.y, p.y);
        low.z = std::min(low.z, p.z);
        high.x = std::max(high.x, p.x);
        high.y = std::max(high.y, p.y);
        high.z = std::max(high.z, p.z);
    }
    require(high.z > low.z, "forest height extent");
    treeAnchor = V3((low.x + high.x) / 2, (low.y + high.y) / 2, low.z);
    treeScale = .85 / (high.z - low.z);
    unitScale = 1.6 / (117.9019546508789 - (-.037816017866134644));
    for (unsigned y = 0; y < height; ++y)
        for (unsigned x = 0; x < width; ++x) {
            J plot = map.plot(44 + x % 7, 55 + y % 7);
            std::string kind = pieceKind(plot["terrain"].str(), (unsigned)plot["raw"][4].num());
            const Piece &p = piece(kind);
            Instance groundInstance;
            groundInstance.x = x;
            groundInstance.y = y;
            groundInstance.ordinal = 0;
            groundInstance.kind = kind;
            groundInstance.position = hexCenter(x, y, width, height);
            groundInstance.yaw = 0;
            groundInstance.phase = 0;
            ground.push_back(groundInstance);
            if (plot["feature"].str() == "FEATURE_FOREST") {
                const double xs[] = {-.28, .25, 0}, zs[] = {-.15, -.12, .27};
                for (unsigned i = 0; i < 3; ++i) {
                    Instance t = groundInstance;
                    t.kind = "forest";
                    t.ordinal = i;
                    t.yaw = i * 120;
                    t.position = t.position + V3(xs[i], p.height(xs[i], zs[i]), zs[i]);
                    trees.push_back(t);
                }
            }
        }
    for (size_t i = 0; i < population.units.size(); ++i) {
        unsigned x = population.units[i].first, y = population.units[i].second;
        Instance u = ground[x + y * width];
        const Piece &p = piece(u.kind);
        u.kind = "warrior";
        u.ordinal = (unsigned)i;
        u.phase = i * idle.duration / population.units.size();
        u.position.y = p.height(0, 0);
        warriors.push_back(u);
    }
    require(trees.size() == population.trees && warriors.size() == population.units.size(),
            "scene population consistency");
}
const Piece &Scene::piece(const std::string &kind) const {
    for (size_t i = 0; i < pieces.size(); ++i)
        if (pieces[i].kind == kind)
            return pieces[i];
    throw std::runtime_error("missing scene piece " + kind);
}
J Scene::audit(unsigned vw, unsigned vh, unsigned frame) const {
    J out = J::object();
    out["profile"] = "S1-3D-v1";
    out["workload"] = width == 7 ? "small" : "heavy";
    out["frame"] = frame;
    out["viewport"] = numbers(vw, vh);
    out["inputs"] = models.inputs.verified;
    out["crop"] = map.crop(44, 55, 7, 7);
    out["crop_plots"] = J::array();
    for (unsigned y = 0; y < 7; ++y)
        for (unsigned x = 0; x < 7; ++x)
            out["crop_plots"].add(map.plot(44 + x, 55 + y));
    out["terrain_kind_counts"] = J::object();
    out["instances"] = J::array();
    for (unsigned y = 0; y < height; ++y)
        for (unsigned x = 0; x < width; ++x) {
            const Instance &g = ground[x + y * width];
            out["terrain_kind_counts"][g.kind] = out["terrain_kind_counts"][g.kind].num() + 1;
            // Semantic ordering: plot row/column, then kind and ordinal.
            for (size_t i = 0; i < trees.size(); ++i)
                if (trees[i].x == x && trees[i].y == y)
                    out["instances"].add(trees[i].json());
            out["instances"].add(g.json());
            for (size_t i = 0; i < warriors.size(); ++i)
                if (warriors[i].x == x && warriors[i].y == y)
                    out["instances"].add(warriors[i].json());
        }
    out["population"] =
        population.report((unsigned)unit.vertices.a.size(), (unsigned)unit.indices.size() / 3,
                          (unsigned)tree.vertices.a.size(), (unsigned)tree.indices.size() / 3);
    out["unit_mesh"] = unit.report();
    out["forest_mesh"] = tree.report();
    out["unit_model"] = unitFile.root()["Models"][0]["Name"];
    out["forest_model"] = treeFile.root()["Models"][0]["Name"];
    out["source_material_bindings"] = J::object();
    const Mesh *meshes[] = {&unit, &tree};
    const char *meshNames[] = {"unit", "forest"};
    for (int m = 0; m < 2; ++m) {
        const J &material = meshes[m]->source["MaterialBindings"][0]["Material"];
        J row = J::object();
        row["shader"] = material["ExtendedData"]["ShaderSet"];
        row["maps"] = J::object();
        for (size_t i = 0; i < material["Maps"].a.size(); ++i) {
            const J &map = material["Maps"][i];
            row["maps"][map["Usage"].str()] = models.inputs.named(basename(map["Map"]["Texture"]["FromFileName"].str()));
        }
        out["source_material_bindings"][meshNames[m]] = row;
    }
    out["bones"] = (unsigned)skeleton.bones.a.size();
    out["bindings"] = (unsigned)skeleton.bindings.size();
    out["tree_anchor"] = treeAnchor.json();
    out["tree_scale"] = treeScale;
    out["unit_anchor"] = array3(0, 0, -.037816017866134644);
    out["unit_scale"] = unitScale;
    out["animation"] = idle.metadata();
    out["fxsxml"] = dependencyAudit;
    out["poses"] = J::array();
    for (size_t i = 0; i < warriors.size(); ++i) {
        double time = idle.time(frame, (unsigned)i, (unsigned)warriors.size());
        std::vector<Matrix> pose = idle.pose(skeleton, time), palette = skeleton.palette(pose);
        J record = J::object();
        record["instance"] = (unsigned)i;
        record["time_seconds"] = time;
        record["world_matrices"] = J::array();
        record["palette"] = J::array();
        for (size_t j = 0; j < pose.size(); ++j)
            record["world_matrices"].add(pose[j].json());
        for (size_t j = 0; j < palette.size(); ++j)
            record["palette"].add(palette[j].json());
        out["poses"].add(record);
    }
    out["camera"] = J::object();
    V3 eye = width == 7 ? V3(9, 12, 14) : V3(52, 70, 82);
    out["camera"]["eye"] = eye.json();
    out["camera"]["target"] = array3(0, .2, 0);
    out["camera"]["up"] = array3(0, 1, 0);
    out["camera"]["vertical_fov_degrees"] = 50;
    out["camera"]["near"] = .1;
    out["camera"]["far"] = 250;
    out["camera"]["view_projection"] = camera(eye, vw, vh).json();
    out["height_inputs"] = J::array();
    for (size_t i = 0; i < pieces.size(); ++i) {
        J record = pieces[i].descriptor;
        record["kind"] = pieces[i].kind;
        out["height_inputs"].add(record);
    }
    return out;
}
} // namespace s1
