#pragma once
#include "sv_terrain.h"
namespace c3 {
Vec svPair(const J &value);
J svBlend(const J &source,const J &destination);
double svFogAlpha(bool unexplored,bool hidden,bool showFog);
int svAppendLayer(J &draws,const J &row,SvPrimitive primitive,const J &snapshot,const J &camera);
void svAddFog(J &draws,J &report,const J &snapshot,const J &camera,bool showFog);
J svFogVector(const J &input);
J svGridVector(const J &input);
J svNeighbor(int x,int y,int width,int height,bool wrap,const J &rectangle);
J svBorderNeighbors(int x,int y,int width,int height,bool wrap,const J &rectangle);
int svOwnerMask(int owner,const J &neighbors);
J svBorderPieces(int mask,int x,int width,bool unexplored);
J svBorderMesh(const std::string &piece);
J svPalette(int player,const J &primary,const J &secondary,bool minor);
J svBorderShade(double edge,const J &a,const J &b);
J svBorderVector(const J &input);
J svRiverNeighbors(int x,int j,int width,int height,bool wrap,const J &rectangle);
J svRiverCell(int parity,const J &edges,const J &water);
SvPrimitive svJunction(int x,int j,int width,int height,int copy,const J &cell);
J svRiverRows(const J &rectangle);
J svRiverVector(const J &input);
class SvArt;
class Database;
class Vfs;
J svOwnerPalettes(Database &db,const J &snapshot);
void svAddBorders(J &draws,J &report,const J &snapshot,const J &camera,const J &palettes);
void svAddRivers(J &draws,J &report,const J &snapshot,const J &camera,SvArt &art,bool hd);
J svUnitSlots(bool split,const J &valid,const J &backdrops);
J svUnitComposition(int backdrop,bool combat,Vec origin,Vec size,bool stack,bool highlight);
J svUnitShade(const J &input);
J svHealth(const J &input,bool city);
J svBackdrop(int selector);
J svUnitVector(Vfs &vfs,const J &input);
J svCityVector(const J &input);
J svRouteVector(const J &input);
void svAddEntities(J &draws,J &report,const J &snapshot,const J &camera,const J &palettes,Database &db,SvArt &art,bool hd,const J &options);
}
