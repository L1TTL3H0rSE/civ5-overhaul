#include "animation.h"
namespace s1 {
double scalar(const J &v) {
    if (v.type == J::Number)
        return v.num();
    require(v.type == J::Object, "numeric GR2 scalar record");
    const J *found = NULL;
    for (std::map<std::string, J>::const_iterator i = v.o.begin(); i != v.o.end(); ++i)
        if (i->first[0] != '_') {
            require(found == NULL, "ambiguous GR2 scalar record");
            found = &i->second;
        }
    require(found != NULL && found->type == J::Number, "missing numeric GR2 scalar");
    return found->num();
}
J scalars(const J &a) {
    require(a.type == J::Array, "GR2 numeric array");
    J out = J::array();
    for (size_t i = 0; i < a.a.size(); ++i)
        out.add(scalar(a[i]));
    return out;
}
Mesh::Mesh(Gr2 &file, const J &mesh) : source(mesh) {
    vertices = mesh["PrimaryVertexData"]["Vertices"];
    require(vertices.type == J::Array && !vertices.a.empty(), "mesh vertices");
    stride = file.size(file.descriptor(vertices[0]));
    vertexBytes = file.rawArray(vertices);
    const J &topology = mesh["PrimaryTopology"], &raw = topology["Indices16"];
    require(raw.type == J::Array && !raw.a.empty() && raw.a.size() % 3 == 0, "mesh Indices16");
    indexBytes = file.rawArray(raw);
    require(indexBytes.size() == raw.a.size() * 2, "mesh u16 stride");
    for (size_t i = 0; i < raw.a.size(); ++i) {
        unsigned index = u16(indexBytes, i * 2);
        require(index < vertices.a.size(), "mesh index range");
        indices.push_back(index);
    }
    groups = J::array();
    const J &sourceGroups = topology["Groups"];
    require(sourceGroups.type == J::Array && !sourceGroups.a.empty(), "mesh groups");
    for (size_t i = 0; i < sourceGroups.a.size(); ++i) {
        const J &g = sourceGroups[i];
        J row = J::object();
        const char *keys[] = {"MaterialIndex", "TriFirst", "TriCount"};
        for (int j = 0; j < 3; ++j) {
            require(g[keys[j]].type == J::Number, "mesh group field");
            row[keys[j]] = g[keys[j]];
            append32(groupBytes, (unsigned)g[keys[j]].num());
        }
        require(g["MaterialIndex"].num() >= 0 && g["MaterialIndex"].num() < mesh["MaterialBindings"].a.size(),
                "mesh group material");
        require(g["TriFirst"].num() >= 0 && g["TriCount"].num() >= 0 &&
                    g["TriFirst"].num() + g["TriCount"].num() <= indices.size() / 3,
                "mesh group triangle range");
        groups.add(row);
    }
    for (size_t i = 0; i < vertices.a.size(); ++i) {
        const J &v = vertices[i];
        const char *fields[] = {"Position", "Normal", "Tangent", "Binormal", "TextureCoordinates0"};
        for (int j = 0; j < 5; ++j)
            require(v[fields[j]].a.size() == 3, "mesh vector field");
        if (v.has("BoneWeights")) {
            require(v["BoneWeights"].a.size() == 4 && v["BoneIndices"].a.size() == 4, "mesh influence count");
            unsigned sum = 0;
            for (int k = 0; k < 4; ++k) {
                unsigned weight = (unsigned)v["BoneWeights"][k].num();
                sum += weight;
                if (weight)
                    require(v["BoneIndices"][k].num() < mesh["BoneBindings"].a.size(),
                            "mesh active binding range");
            }
            require(sum == 255, "mesh weight sum");
        }
    }
}
J Mesh::report() const {
    J out = J::object();
    out["name"] = source["Name"];
    out["vertices"] = (unsigned)vertices.a.size();
    out["stride"] = stride;
    out["triangles"] = (unsigned)indices.size() / 3;
    out["index_bits"] = 16;
    out["vertex_sha256"] = hash(vertexBytes);
    out["index_sha256"] = hash(indexBytes);
    out["groups"] = groups;
    out["group_sha256"] = hash(groupBytes);
    unsigned low = ~0u, high = 0, maxIndex = 0;
    for (size_t i = 0; i < vertices.a.size(); ++i)
        if (vertices[i].has("BoneWeights")) {
            unsigned sum = 0;
            for (int j = 0; j < 4; ++j)
                sum += (unsigned)vertices[i]["BoneWeights"][j].num();
            low = std::min(low, sum);
            high = std::max(high, sum);
        }
    for (size_t i = 0; i < indices.size(); ++i)
        maxIndex = std::max(maxIndex, indices[i]);
    if (low != ~0u) {
        out["weight_sum_min"] = low;
        out["weight_sum_max"] = high;
    }
    out["max_index"] = maxIndex;
    return out;
}
J Mesh::vertex(unsigned index) const {
    const J &v = vertices[index];
    J out = J::object();
    out["position"] = v["Position"];
    out["normal"] = v["Normal"];
    out["uv3"] = v["TextureCoordinates0"];
    if (v.has("BoneWeights")) {
        out["weights_u8"] = v["BoneWeights"];
        out["binding_indices_u8"] = v["BoneIndices"];
    }
    return out;
}
Curve::Curve(const J &data, unsigned dim) : format(~0u), degree(0), dimension(dim), quaternion(dim == 4) {
    for (std::map<std::string, J>::const_iterator i = data.o.begin(); i != data.o.end(); ++i)
        if (i->first.find("CurveDataHeader_") == 0) {
            require(format == ~0u, "duplicate curve header");
            format = (unsigned)i->second["Format"].num();
            degree = (unsigned)i->second["Degree"].num();
        }
    require(format != ~0u, "missing curve header");
    if (format == 2) {
        require(data["Dimension"].num() == dim, "identity curve dimension");
        std::vector<double> c(dim, 0);
        if (dim == 4)
            c[3] = 1;
        if (dim == 9)
            c[0] = c[4] = c[8] = 1;
        controls.push_back(c);
    } else if (format == 4 || format == 5) {
        require(data["Controls"].a.size() == dim, "constant curve dimension");
        std::vector<double> c;
        for (unsigned i = 0; i < dim; ++i)
            c.push_back(scalar(data["Controls"][i]));
        controls.push_back(c);
    } else if (format == 8 || format == 9 || format == 18) {
        require(degree == 2 && ((format == 18 && dim == 3) || (format != 18 && dim == 4)),
                "packed curve degree/dimension");
        J packed = scalars(data["KnotsControls"]);
        unsigned divisor = format == 18 ? 2 : 4;
        require(!packed.a.empty() && packed.a.size() % divisor == 0, "packed curve count");
        unsigned n = (unsigned)packed.a.size() / divisor;
        double scale = data["OneOverKnotScale"].num();
        if (format == 18) {
            unsigned bits = (unsigned)data["OneOverKnotScaleTrunc"].num() << 16;
            float value;
            memcpy(&value, &bits, 4);
            scale = value;
        }
        require(scale > 0 && _finite(scale), "curve knot scale");
        for (unsigned i = 0; i < n; ++i) {
            double k = packed[i].num() / scale;
            require(knots.empty() || k >= knots.back(), "curve knot order");
            knots.push_back(k);
        }
        const double scales[] = {1, .5, .25, .25, .25, .125, .125, .125},
                     offsets[] = {-.5, -.25, -.375, -.125, .125, -.125, -.0625, 0};
        for (unsigned i = 0; i < n; ++i) {
            std::vector<double> c(dim, 0);
            if (format == 18) {
                require(data["ControlScales"].a.size() == 3 && data["ControlOffsets"].a.size() == 3,
                        "position affine dimensions");
                for (unsigned j = 0; j < 3; ++j)
                    c[j] = packed[n + i].num() * data["ControlScales"][j].num() +
                           data["ControlOffsets"][j].num();
            } else {
                unsigned bits = format == 8 ? 15 : 7, q = (1u << bits) - 1, code[3];
                for (int j = 0; j < 3; ++j)
                    code[j] = (unsigned)packed[n + i * 3 + j].num();
                unsigned omitted = 2 * (code[1] >> bits) + (code[2] >> bits);
                require(omitted < 4, "quaternion selector");
                double residual = 1;
                for (unsigned j = 0; j < 3; ++j) {
                    unsigned component = (omitted + j + 1) % 4,
                             selector =
                                 ((unsigned)data["ScaleOffsetTableEntries"].num() >> (component * 4)) & 15;
                    double sign = selector >= 8 ? -1 : 1;
                    double s = (float)(sign * scales[selector % 8] * sqrt(2.)),
                           t = (float)(sign * offsets[selector % 8] * sqrt(2.));
                    c[component] = (code[j] & q) * s / q + t;
                    residual -= c[component] * c[component];
                }
                require(residual >= -0.000001, "packed quaternion residual");
                c[omitted] = sqrt(std::max(0., residual)) * (code[0] >> bits ? -1 : 1);
            }
            controls.push_back(c);
        }
    } else
        throw std::runtime_error("unsupported curve format " + J(format).dump());
    for (size_t i = 0; i < controls.size(); ++i)
        for (size_t j = 0; j < controls[i].size(); ++j)
            require(_finite(controls[i][j]) != 0, "nonfinite curve control");
}
double Curve::knot(int i) const { return knots[std::max(0, std::min(int(knots.size()) - 1, i))]; }
double Curve::basis(int j, int d, double t) const {
    if (!d)
        return knot(j) <= t && t < knot(j + 1) ? 1 : 0;
    double first = knot(j + d) - knot(j), second = knot(j + d + 1) - knot(j + 1), v = 0;
    if (first)
        v += (t - knot(j)) / first * basis(j, d - 1, t);
    if (second)
        v += (knot(j + d + 1) - t) / second * basis(j + 1, d - 1, t);
    return v;
}
J Curve::sample(double time) const {
    require(_finite(time) != 0, "nonfinite sample time");
    std::vector<double> value(dimension, 0);
    if (knots.empty() || time < knots.front())
        value = controls.front();
    else if (time >= knots.back())
        value = controls.back();
    else {
        int i = int(std::upper_bound(knots.begin(), knots.end(), time) - knots.begin()) - 1;
        for (int j = i - 2; j <= i; ++j) {
            double weight = basis(j, 2, time);
            const std::vector<double> &c = controls[std::max(0, std::min(int(controls.size()) - 1, j + 1))];
            for (unsigned k = 0; k < dimension; ++k)
                value[k] += weight * c[k];
        }
    }
    double norm = 1;
    if (quaternion) {
        norm = 0;
        for (unsigned i = 0; i < dimension; ++i)
            norm += value[i] * value[i];
        require(norm > 0, "sampled quaternion norm");
        norm = sqrt(norm);
    }
    J out = J::array();
    for (unsigned i = 0; i < dimension; ++i)
        out.add(value[i] / norm);
    return out;
}
J Curve::report() const {
    J out = J::object();
    out["format"] = format;
    out["degree"] = degree;
    out["knots"] = J::array();
    for (size_t i = 0; i < knots.size(); ++i)
        out["knots"].add(knots[i]);
    const char *names[] = {"first_control", "middle_control", "last_control"};
    size_t indexes[] = {0, controls.size() / 2, controls.size() - 1};
    for (int i = 0; i < 3; ++i) {
        out[names[i]] = J::array();
        for (size_t j = 0; j < controls[indexes[i]].size(); ++j)
            out[names[i]].add(controls[indexes[i]][j]);
    }
    return out;
}
Track::Track(const J &t)
    : name(t["Name"].str()), position(t["PositionCurve"]["CurveData"], 3),
      orientation(t["OrientationCurve"]["CurveData"], 4), scale(t["ScaleShearCurve"]["CurveData"], 9) {
    require(!name.empty(), "track name");
}
Skeleton::Skeleton(const J &skeleton, const Mesh &mesh) : bones(skeleton["Bones"]) {
    require(bones.type == J::Array && !bones.a.empty() && bones.a.size() <= 256, "skeleton count");
    for (size_t i = 0; i < bones.a.size(); ++i) {
        const J &bone = bones[i];
        std::string name = bone["Name"].str();
        require(!name.empty() && names.insert(std::make_pair(name, (unsigned)i)).second,
                "duplicate/empty bone name");
        int parent = (int)bone["ParentIndex"].num();
        require(parent >= -1 && parent < int(i), "invalid/cyclic bone parent");
        Matrix local = bindTransform(bone["LocalTransform"]);
        bind.push_back(parent < 0 ? local : bind[parent] * local);
        inverse.push_back(inverseBind(bone["InverseWorldTransform"]));
    }
    const J &b = mesh.source["BoneBindings"];
    std::set<std::string> bound;
    for (size_t i = 0; i < b.a.size(); ++i) {
        std::string name = b[i]["BoneName"].str();
        require(names.count(name) != 0 && bound.insert(name).second, "missing/duplicate mesh bone");
        bindings.push_back(names[name]);
    }
}
std::vector<Matrix> Skeleton::palette(const std::vector<Matrix> &pose) const {
    require(pose.size() == bones.a.size(), "pose size");
    std::vector<Matrix> result;
    for (size_t i = 0; i < bindings.size(); ++i)
        result.push_back(pose[bindings[i]] * inverse[bindings[i]]);
    return result;
}
V3 Skeleton::skin(const Mesh &mesh, unsigned index, const std::vector<Matrix> &pose) const {
    std::vector<Matrix> p = palette(pose);
    const J &v = mesh.vertices[index];
    V3 out;
    for (int i = 0; i < 4; ++i) {
        double weight = v["BoneWeights"][i].num() / 255;
        unsigned bone = (unsigned)v["BoneIndices"][i].num();
        if (weight) {
            require(bone < p.size(), "skin binding index");
            out = out + p[bone].point(V3(v["Position"])) * weight;
        }
    }
    return out;
}
J Skeleton::bone(unsigned index) const {
    require(index < bind.size(), "bone index");
    J out = J::object();
    out["name"] = bones[index]["Name"];
    out["parent"] = bones[index]["ParentIndex"];
    const Matrix &m = bind[index];
    out["world_translation"] = array3(m.m[0][3], m.m[1][3], m.m[2][3]);
    out["world_basis"] = J::array();
    for (int i = 0; i < 3; ++i)
        out["world_basis"].add(array3(m.m[i][0], m.m[i][1], m.m[i][2]));
    return out;
}
Animation::Animation(const J &a)
    : duration(a["Duration"].num()), timeStep(a["TimeStep"].num()), oversampling(a["Oversampling"].num()) {
    require(duration > 0 && a["TrackGroups"].a.size() == 1, "animation duration/groups");
    const J &source = a["TrackGroups"][0]["TransformTracks"];
    require(source.type == J::Array, "animation transform tracks");
    for (size_t i = 0; i < source.a.size(); ++i) {
        Track t(source[i]);
        require(names.insert(std::make_pair(t.name, (unsigned)i)).second, "duplicate animation track");
        tracks.push_back(t);
    }
}
double Animation::time(unsigned frame, unsigned instance, unsigned count) const {
    require(count && instance < count, "animation instance");
    return fmod(frame / 60. + instance * duration / count, duration);
}
std::vector<Matrix> Animation::pose(const Skeleton &s, double time) const {
    std::vector<Matrix> world;
    for (size_t i = 0; i < s.bones.a.size(); ++i) {
        const J &bone = s.bones[i];
        std::map<std::string, unsigned>::const_iterator found = names.find(bone["Name"].str());
        Matrix local;
        if (found == names.end())
            local = bindTransform(bone["LocalTransform"]);
        else {
            const Track &t = tracks[found->second];
            local = transform(t.position.sample(time), t.orientation.sample(time), t.scale.sample(time));
        }
        int parent = (int)bone["ParentIndex"].num();
        world.push_back(parent < 0 ? local : world[parent] * local);
    }
    return world;
}
J Animation::metadata() const {
    J out = J::object();
    out["duration"] = duration;
    out["time_step"] = timeStep;
    out["oversampling"] = oversampling;
    out["tracks"] = (unsigned)tracks.size();
    out["curve_format_counts"] = J::object();
    for (size_t i = 0; i < tracks.size(); ++i) {
        const Curve *curves[] = {&tracks[i].position, &tracks[i].orientation, &tracks[i].scale};
        for (int j = 0; j < 3; ++j) {
            std::string key = J(curves[j]->format).dump();
            out["curve_format_counts"][key] = out["curve_format_counts"][key].num() + 1;
        }
    }
    return out;
}
J meshOperation(Gr2 &file, const J &in) {
    unsigned ordinal = (unsigned)in["model_index"].num();
    J root = file.root();
    const J mesh = in["mesh"].str() == "Warrior" ? root["Meshes"][0]
                                                 : root["Models"][ordinal]["MeshBindings"][0]["Mesh"];
    Mesh m(file, mesh);
    std::string op = in["operation"].str();
    if (op == "mesh_digest")
        return m.report();
    if (op == "vertex")
        return m.vertex((unsigned)in["vertex"].num());
    require(op == "triangle", "mesh operation");
    unsigned n = (unsigned)in["triangle"].num();
    require(n < m.indices.size() / 3, "triangle index");
    J out = J::object();
    out["indices"] = array3(m.indices[n * 3], m.indices[n * 3 + 1], m.indices[n * 3 + 2]);
    return out;
}
J skeletonOperation(Gr2 &file, const J &in) {
    J root = file.root();
    Mesh mesh(file, root["Meshes"][0]);
    Skeleton s(root["Models"][0]["Skeleton"], mesh);
    J out = J::object();
    std::string op = in["operation"].str();
    if (op == "binding_map") {
        out["skeleton_bones"] = (unsigned)s.bones.a.size();
        out["binding_bones"] = (unsigned)s.bindings.size();
        out["skeleton_indices"] = J::array();
        for (size_t i = 0; i < s.bindings.size(); ++i)
            out["skeleton_indices"].add(s.bindings[i]);
    } else if (op == "bind_bone")
        return s.bone((unsigned)in["bone"].num());
    else {
        require(op == "bind_skin_position", "skeleton operation");
        out["position"] = s.skin(mesh, (unsigned)in["vertex"].num(), s.bind).json();
    }
    return out;
}
J animationOperation(Gr2 &unit, Gr2 &idle, const J &in) {
    Animation a(idle.root()["Animations"][0]);
    std::string op = in["operation"].str();
    J out = J::object();
    if (op == "animation_metadata")
        return a.metadata();
    if (op == "instance_time") {
        out["time_seconds"] = a.time((unsigned)in["frame"].num(), (unsigned)in["instance"].num(),
                                     (unsigned)in["instances"].num());
        return out;
    }
    if (op == "curve_controls") {
        require(a.names.count(in["track"].str()) != 0, "curve track");
        const Track &t = a.tracks[a.names[in["track"].str()]];
        std::string channel = in["channel"].str();
        require(channel == "PositionCurve" || channel == "OrientationCurve" || channel == "ScaleShearCurve",
                "curve channel");
        return (channel == "PositionCurve"      ? t.position
                : channel == "OrientationCurve" ? t.orientation
                                                : t.scale)
            .report();
    }
    require(op == "sample_pose" && !in["wrap"].boolean(), "sample pose unwrapped operation");
    J root = unit.root();
    Mesh mesh(unit, root["Meshes"][0]);
    Skeleton s(root["Models"][0]["Skeleton"], mesh);
    double time = in["time_seconds"].num();
    const char *names[] = {"Base HumanPelvis", "Base HumanLCalf", "Base HumanRFoot"},
               *fields[] = {"pelvis_translation", "left_calf_quaternion", "right_foot_quaternion"};
    for (int i = 0; i < 3; ++i) {
        require(a.names.count(names[i]) != 0, "pose audit track");
        const Track &t = a.tracks[a.names[names[i]]];
        out[fields[i]] = (i ? t.orientation : t.position).sample(time);
    }
    std::vector<Matrix> pose = a.pose(s, time);
    out["vertex0"] = s.skin(mesh, 0, pose).json();
    out["vertex431"] = s.skin(mesh, 431, pose).json();
    out["world_matrices"] = J::array();
    for (size_t i = 0; i < pose.size(); ++i)
        out["world_matrices"].add(pose[i].json());
    return out;
}
} // namespace s1
