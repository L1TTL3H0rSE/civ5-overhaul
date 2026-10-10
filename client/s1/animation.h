#pragma once
#include "scene.h"
namespace s1 {
double scalar(const J &value);
J scalars(const J &array);
struct Mesh {
    J source, vertices, groups;
    std::vector<unsigned> indices;
    Bytes vertexBytes, indexBytes, groupBytes;
    unsigned stride;
    Mesh(Gr2 &file, const J &mesh);
    J report() const;
    J vertex(unsigned index) const;
};
struct Curve {
    unsigned format, degree, dimension;
    bool quaternion;
    std::vector<double> knots;
    std::vector<std::vector<double>> controls;
    Curve(const J &data, unsigned dimension);
    double knot(int index) const;
    double basis(int index, int degree, double time) const;
    J sample(double time) const;
    J report() const;
};
struct Track {
    std::string name;
    Curve position, orientation, scale;
    explicit Track(const J &track);
};
struct Skeleton {
    J bones;
    std::map<std::string, unsigned> names;
    std::vector<unsigned> bindings;
    std::vector<Matrix> bind, inverse;
    Skeleton(const J &skeleton, const Mesh &mesh);
    std::vector<Matrix> palette(const std::vector<Matrix> &pose) const;
    V3 skin(const Mesh &mesh, unsigned vertex, const std::vector<Matrix> &pose) const;
    J bone(unsigned index) const;
};
struct Animation {
    double duration, timeStep, oversampling;
    std::vector<Track> tracks;
    std::map<std::string, unsigned> names;
    explicit Animation(const J &animation);
    double time(unsigned frame, unsigned instance, unsigned count) const;
    std::vector<Matrix> pose(const Skeleton &skeleton, double time) const;
    J metadata() const;
};
J meshOperation(Gr2 &file, const J &input);
J skeletonOperation(Gr2 &file, const J &input);
J animationOperation(Gr2 &unit, Gr2 &idle, const J &input);
J materialOperation(Inputs &inputs, Gr2 &unit, const J &input);
} // namespace s1
