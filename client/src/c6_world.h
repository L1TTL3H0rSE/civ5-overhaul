#pragma once
#include "common.h"
struct lua_State;
namespace c3 {
J c6Cube(int x, int y);
J c6Grid(const J &cube);
J c6RoundCube(const J &cube);
J c6WorldBasis(int width, int height, bool wrap);
J c6WorldXY(const J &basis, const J &cube);
J c6WorldCube(const J &basis, const J &xy);
J c6Height(int x, int y, const J &raster, int mode, int stride, const J &sample, double scale);
J c6WorldTuple(const J &basis, const J &cube, const J &terrain);
J c6Anchor(const J &candidates, const J &viewport, const J &extents);
J c6StrategicAnchor(const J &world, const J &projection);
J c6Project(const J &world, const J &view, const J &projection, const J &viewport);
J c6Unproject(const J &point, const J &view, const J &projection);
J c6HoverPlane(const J &nearPoint, const J &farPoint, double scale);
J c6Flow(const J &values);
// C6k is one measured snapshot. A binding is made from verified runtime receipts, never profile flags.
J c6MeasuredBinding(const std::string &saveHash, const J &resume, const J &plots, const J &legal, int blocker);
class C6MeasuredSnapshot {
    Bytes raw, x, y;
  public:
    std::string diagnostic;
    bool load(const J &table);
    // Empty means the existing live check is still required; never supplies a height or phase witness.
    std::string staticRefusal(const J &position, const J &binding) const;
    J grid(double gx, double gy, const J &binding, const J &currentLegal) const;
    J cube(const J &position, const J &binding, const J &currentLegal) const;
};
class LuaHost;
struct Node;
J c6MeasuredWorldTuple(LuaHost &host, const J &cube, lua_State *L, Node *context);
J c6MeasuredCamera(const J &binding, double physicalW, double physicalH);
J c6CameraView(const J &pose);
J c6CameraBounds(const J &camera, const J &basis, const J &previous);
void c6RefreshAnchor(LuaHost &host, Node *node, const J &camera);
void c6RefreshAnchors(LuaHost &host, Node *node, const J &camera, unsigned generation);
}
