#include "models.h"
namespace s1 {
static void put32(Bytes &bytes, size_t offset, unsigned value) {
    bounds(offset, 4, bytes.size(), "self-test mutation range");
    for (int i = 0; i < 4; ++i)
        bytes[offset + i] = Byte(value >> (8 * i));
}
J selfTest(Models &models) {
    J out = J::object();
    unsigned rejected = 0;
    const Bytes &seed = models.inputs.get(models.inputs.named("warrior.gr2"));
    Gr2 original(seed, models.unitStrings.dictionary);
    original.root();
    for (int mutation = 0; mutation < 7; ++mutation) {
        Bytes data = seed;
        size_t table = 32 + u32(data, 44);
        if (mutation == 0)
            put32(data, 48, 65);
        if (mutation == 1)
            put32(data, table + 12, 32 * 1024 * 1024 + 1);
        if (mutation == 2)
            put32(data, table + 4, (unsigned)data.size());
        if (mutation == 3)
            put32(data, table + 28, (unsigned)data.size() - 1);
        if (mutation == 4)
            put32(data, u32(data, table + 28), u32(data, table + 12));
        if (mutation == 5)
            data.resize(103);
        if (mutation == 6)
            put32(data, 68, 0);
        if (data.size() >= 104)
            put32(data, 40, crc32(data, 104));
        bool refused = false;
        try {
            Gr2 invalid(data, models.unitStrings.dictionary);
            invalid.root();
        } catch (const std::exception &) {
            refused = true;
        }
        require(refused, "malformed GR2 accepted");
        ++rejected;
    }
    out["malformed_gr2_rejected"] = rejected;
    bool missingTransformRejected = false;
    try {
        bindTransform(J());
    } catch (const std::exception &) {
        missingTransformRejected = true;
    }
    require(missingTransformRejected, "missing transform accepted");
    out["missing_transform_rejected"] = missingTransformRejected;
    J root = original.root();
    Mesh mesh(original, root["Meshes"][0]);
    Skeleton skeleton(root["Models"][0]["Skeleton"], mesh);
    double matrixError = 0, positionError = 0;
    for (size_t i = 0; i < skeleton.bind.size(); ++i) {
        Matrix identity = skeleton.bind[i] * skeleton.inverse[i];
        for (int r = 0; r < 4; ++r)
            for (int c = 0; c < 4; ++c)
                matrixError = std::max(matrixError, fabs(identity.m[r][c] - (r == c ? 1 : 0)));
    }
    for (unsigned i = 0; i < mesh.vertices.a.size(); ++i) {
        V3 difference = skeleton.skin(mesh, i, skeleton.bind) - V3(mesh.vertices[i]["Position"]);
        positionError = std::max(
            positionError, std::max(fabs(difference.x), std::max(fabs(difference.y), fabs(difference.z))));
    }
    require(matrixError <= .00005 && positionError <= .00002, "bind reconstruction residual");
    out["bind_matrix_max_error"] = matrixError;
    out["bind_skin_max_error"] = positionError;
    out["bind_vertices"] = (unsigned)mesh.vertices.a.size();
    Topology topology;
    unsigned upward = 0;
    for (size_t i = 0; i < topology.indices.size(); i += 3) {
        V3 a = topology.vertices[topology.indices[i]], b = topology.vertices[topology.indices[i + 1]],
           c = topology.vertices[topology.indices[i + 2]];
        require((b - a).cross(c - a).y > 0, "terrain winding");
        ++upward;
    }
    out["upward_triangles_per_plot"] = upward;
    const char *kinds[] = {"grass", "grass_hill", "plains", "plains_hill", "mountain"};
    unsigned samples = 0;
    for (int i = 0; i < 5; ++i) {
        Piece piece(models.inputs, kinds[i]);
        for (size_t j = 0; j < topology.vertices.size(); ++j) {
            V3 p = topology.vertices[j], n = piece.normal(p.x, p.z);
            double h = piece.height(p.x, p.z);
            require(_finite(h) && h >= 0 && h <= piece.amplitude && fabs(n.dot(n) - 1) < 1e-10,
                    "height/normal bounds");
            ++samples;
        }
        for (unsigned j = 0; j < 6; ++j) {
            V3 c = corner(j);
            require(fabs(piece.height(c.x, c.z)) < 1e-14, "terrain corner seam");
        }
    }
    out["finite_height_normal_samples"] = samples;
    const Bytes &mapSeed = models.inputs.get(models.inputs.named("Mediterranean.Civ5Map"));
    Map map(mapSeed);
    unsigned badMaps = 0;
    for (int i = 0; i < 3; ++i) {
        Bytes bytes = mapSeed;
        if (i == 0)
            bytes.resize(41);
        if (i == 1)
            put32(bytes, 1, 32769);
        if (i == 2)
            put32(bytes, 14, 1048577);
        bool refused = false;
        try {
            Map invalid(bytes);
        } catch (const std::exception &) {
            refused = true;
        }
        require(refused, "malformed map accepted");
        ++badMaps;
    }
    out["malformed_maps_rejected"] = badMaps;
    out["status"] = "PASS";
    return out;
}
} // namespace s1
