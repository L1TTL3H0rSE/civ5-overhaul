#pragma once
#include "models.h"
namespace s1 {
struct Instance {
    unsigned x, y, ordinal;
    std::string kind;
    V3 position;
    double yaw, phase;
    J json() const;
};
struct Scene {
    Models &models;
    Gr2 &unitFile, &treeFile;
    Mesh unit, tree;
    Skeleton skeleton;
    Animation idle;
    Map map;
    Topology topology;
    unsigned width, height;
    Population population;
    std::vector<Piece> pieces;
    std::vector<Instance> ground, trees, warriors;
    V3 treeAnchor;
    double treeScale, unitScale;
    J dependencyAudit;
    Scene(Models &models, bool heavy);
    const Piece &piece(const std::string &kind) const;
    J audit(unsigned viewportWidth, unsigned viewportHeight, unsigned frame) const;
};
} // namespace s1
