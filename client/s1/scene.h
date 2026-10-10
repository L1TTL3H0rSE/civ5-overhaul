#pragma once
#include "data.h"
namespace s1 {
struct V3 {
    double x, y, z;
    V3(double X = 0, double Y = 0, double Z = 0) : x(X), y(Y), z(Z) {}
    explicit V3(const J &a) : x(a[0].num()), y(a[1].num()), z(a[2].num()) {}
    V3 operator+(V3 v) const { return V3(x + v.x, y + v.y, z + v.z); }
    V3 operator-(V3 v) const { return V3(x - v.x, y - v.y, z - v.z); }
    V3 operator*(double n) const { return V3(x * n, y * n, z * n); }
    double dot(V3 v) const { return x * v.x + y * v.y + z * v.z; }
    V3 cross(V3 v) const { return V3(y * v.z - z * v.y, z * v.x - x * v.z, x * v.y - y * v.x); }
    V3 unit() const {
        double n = sqrt(dot(*this));
        require(n > 0 && _finite(n), "zero/nonfinite vector");
        return *this * (1 / n);
    }
    J json() const { return array3(x, y, z); }
};
struct Matrix {
    double m[4][4];
    Matrix() {
        for (int i = 0; i < 4; ++i)
            for (int j = 0; j < 4; ++j)
                m[i][j] = i == j ? 1 : 0;
    }
    Matrix operator*(const Matrix &b) const;
    V3 point(V3 v) const;
    J json() const;
};
Matrix transform(const J &translation, const J &quaternion, const J &scale);
Matrix bindTransform(const J &value);
Matrix inverseBind(const J &value);
struct Map {
    unsigned version, w, h;
    Bytes records;
    std::vector<std::string> tables[4];
    explicit Map(const Bytes &bytes);
    J plot(unsigned x, unsigned y) const;
    J crop(unsigned x, unsigned y, unsigned width, unsigned height) const;
};
struct Piece {
    std::string kind;
    J descriptor;
    std::vector<unsigned> red;
    unsigned lo, hi;
    double amplitude;
    Piece(Inputs &in, const std::string &kind);
    double height(double x, double z) const;
    V3 normal(double x, double z) const;
};
std::string pieceKind(const std::string &terrain, unsigned elevation);
double layerWeight(const std::string &kind, double relief);
V3 corner(unsigned index);
V3 hexCenter(unsigned x, unsigned y, unsigned w, unsigned h, unsigned ox = 44, unsigned oy = 55);
struct Topology {
    std::vector<V3> vertices;
    std::vector<unsigned> indices;
    explicit Topology(unsigned n = 16);
    J report() const;
};
struct Population {
    std::vector<std::pair<unsigned, unsigned>> units;
    unsigned plots, trees, eligible;
    Population(const Map &map, unsigned w, unsigned h);
    J report(unsigned unitVertices, unsigned unitTriangles, unsigned treeVertices,
             unsigned treeTriangles) const;
};
Matrix camera(V3 eye, unsigned w, unsigned h);
J project(V3 point, V3 eye, unsigned w, unsigned h);
J terrainOperation(Inputs &inputs, const J &input);
J mapOperation(Inputs &inputs, const J &input);
J hexOperation(Inputs &inputs, const J &input);
} // namespace s1
