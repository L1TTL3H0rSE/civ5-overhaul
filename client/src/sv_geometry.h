#pragma once
#include "common.h"
namespace c3 {
Vec svCenter(int x, int y, int height);
Vec svScreen(Vec art, Vec viewport, Vec pan, double zoom);
Vec svArt(Vec screen, Vec viewport, Vec pan, double zoom);
Vec svResizePan(Vec pan, Vec oldViewport, Vec newViewport, double zoom);
Vec svZoomBounds(float width, bool hd);
J svCanonical(int x, int y, int width, int height, bool wrapX, bool wrapY);
std::string svRelief(int plotType);
int svFog(bool revealed, bool visible);
J svResourceRect(Vec origin, int index, int textures, bool split);
J svGeometryVector(const J &input);
}
