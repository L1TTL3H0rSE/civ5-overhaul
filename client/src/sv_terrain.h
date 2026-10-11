#pragma once
#include "sv_geometry.h"
namespace c3 {
struct SvPrimitive {
    Vec origin, size, uvOrigin, uvScale;
    bool hex;
    SvPrimitive() : hex(false) {}
    int count() const { return hex ? 6 : 4; }
    int triangles() const { return hex ? 4 : 2; }
    Vec vertex(int i) const;
    Vec uv(int i) const;
    J json() const;
};
extern const Vec svHexVertices[6], svQuadVertices[4];
extern const unsigned svTriangleIndices[12];
SvPrimitive svTerrain(Vec center, int width, int copy, bool grid, double phase);
SvPrimitive svSprite(Vec center, int width, int copy);
SvPrimitive svRiver(Vec origin, int column, int row);
bool svReliefEligible(const std::string &relief, bool enabled, bool validEnabledWonder);
bool svTerrainEligible(int index, int count, bool knowledge);
Vec svWrapPan(Vec pan, int width);
J svTerrainVector(const J &input);
J svCameraVector(const J &input);
}
