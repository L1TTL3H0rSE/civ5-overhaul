#include "scene.h"
namespace s1 {
Matrix Matrix::operator*(const Matrix &b) const {
    Matrix out;
    for (int i = 0; i < 4; ++i)
        for (int j = 0; j < 4; ++j) {
            out.m[i][j] = 0;
            for (int k = 0; k < 4; ++k)
                out.m[i][j] += m[i][k] * b.m[k][j];
        }
    return out;
}
V3 Matrix::point(V3 v) const {
    return V3(m[0][0] * v.x + m[0][1] * v.y + m[0][2] * v.z + m[0][3],
              m[1][0] * v.x + m[1][1] * v.y + m[1][2] * v.z + m[1][3],
              m[2][0] * v.x + m[2][1] * v.y + m[2][2] * v.z + m[2][3]);
}
J Matrix::json() const {
    J out = J::array();
    for (int i = 0; i < 4; ++i)
        out.add(numbers(m[i][0], m[i][1], m[i][2], m[i][3]));
    return out;
}
Matrix transform(const J &p, const J &q, const J &s) {
    require(p.a.size() == 3 && q.a.size() == 4 && s.a.size() == 9, "transform channels");
    double n = 0;
    for (int i = 0; i < 4; ++i)
        n += q[i].num() * q[i].num();
    require(n > 0 && _finite(n), "transform quaternion norm");
    n = sqrt(n);
    double x = q[0].num() / n, y = q[1].num() / n, z = q[2].num() / n, w = q[3].num() / n;
    Matrix r, scale;
    r.m[0][0] = 1 - 2 * (y * y + z * z);
    r.m[0][1] = 2 * (x * y - z * w);
    r.m[0][2] = 2 * (x * z + y * w);
    r.m[1][0] = 2 * (x * y + z * w);
    r.m[1][1] = 1 - 2 * (x * x + z * z);
    r.m[1][2] = 2 * (y * z - x * w);
    r.m[2][0] = 2 * (x * z - y * w);
    r.m[2][1] = 2 * (y * z + x * w);
    r.m[2][2] = 1 - 2 * (x * x + y * y);
    for (int i = 0; i < 3; ++i)
        for (int j = 0; j < 3; ++j)
            scale.m[i][j] = s[j * 3 + i].num();
    Matrix out = r * scale;
    for (int i = 0; i < 3; ++i)
        out.m[i][3] = p[i].num();
    return out;
}
Matrix bindTransform(const J &t) {
    require(t.type == J::Object && t["flags"].type == J::Number && t["translation"].a.size() == 3 &&
                t["quaternion"].a.size() == 4 && t["scale_shear"].a.size() == 9,
            "transform representation");
    unsigned flags = (unsigned)t["flags"].num();
    require(flags <= 7, "transform flags");
    J identity = J::array();
    for (int i = 0; i < 9; ++i)
        identity.add(i % 4 == 0 ? 1 : 0);
    return transform(flags & 1 ? t["translation"] : array3(0, 0, 0),
                     flags & 2 ? t["quaternion"] : numbers(0, 0, 0, 1),
                     flags & 4 ? t["scale_shear"] : identity);
}
Matrix inverseBind(const J &v) {
    require(v.a.size() == 16, "inverse bind length");
    Matrix out;
    for (int i = 0; i < 4; ++i)
        for (int j = 0; j < 4; ++j)
            out.m[i][j] = v[j * 4 + i].num();
    return out;
}
V3 corner(unsigned i) {
    require(i < 6, "hex corner");
    double a = sqrt(3.) / 2;
    V3 values[] = {V3(0, 0, -1), V3(-a, 0, -.5), V3(-a, 0, .5), V3(0, 0, 1), V3(a, 0, .5), V3(a, 0, -.5)};
    return values[i];
}
V3 hexCenter(unsigned x, unsigned y, unsigned w, unsigned h, unsigned ox, unsigned oy) {
    require(w && h && x < w && y < h, "hex dimensions/coordinate");
    double minX = 1e30, maxX = -1e30;
    for (unsigned row = 0; row < h; ++row) {
        double left = sqrt(3.) * (ox + ((oy + row) % 2) / 2.);
        minX = std::min(minX, left);
        maxX = std::max(maxX, left + sqrt(3.) * (w - 1));
    }
    return V3(sqrt(3.) * (ox + x + ((oy + y) % 2) / 2.) - (minX + maxX) / 2, 0,
              -1.5 * (oy + y) + 1.5 * (2 * oy + h - 1) / 2.);
}
Topology::Topology(unsigned n) {
    require(n > 0 && n <= 256, "hex subdivision limit");
    for (unsigned sector = 0; sector < 6; ++sector) {
        V3 a = corner(sector), b = corner((sector + 1) % 6);
        std::vector<std::vector<unsigned>> v(n + 1);
        for (unsigned i = 0; i <= n; ++i)
            for (unsigned j = 0; j <= n - i; ++j) {
                v[i].push_back((unsigned)vertices.size());
                vertices.push_back((a * i + b * j) * (1. / n));
            }
        for (unsigned i = 0; i < n; ++i)
            for (unsigned j = 0; j < n - i; ++j) {
                indices.push_back(v[i][j]);
                indices.push_back(v[i + 1][j]);
                indices.push_back(v[i][j + 1]);
                if (i + j < n - 1) {
                    indices.push_back(v[i + 1][j]);
                    indices.push_back(v[i + 1][j + 1]);
                    indices.push_back(v[i][j + 1]);
                }
            }
    }
}
J Topology::report() const {
    J out = J::object();
    out["vertices"] = (unsigned)vertices.size();
    out["triangles"] = (unsigned)indices.size() / 3;
    out["first_triangles"] = out["last_triangles"] = J::array();
    Bytes bytes;
    for (size_t i = 0; i < indices.size(); ++i)
        append32(bytes, indices[i]);
    out["indices_sha256"] = hash(bytes);
    for (size_t i = 0; i < 4; ++i) {
        size_t end = indices.size() - 12 + i * 3;
        out["first_triangles"].add(array3(indices[i * 3], indices[i * 3 + 1], indices[i * 3 + 2]));
        out["last_triangles"].add(array3(indices[end], indices[end + 1], indices[end + 2]));
    }
    return out;
}
Population::Population(const Map &map, unsigned w, unsigned h) : plots(w * h), trees(0), eligible(0) {
    require((w == 7 && h == 7) || (w == 40 && h == 40), "scene workload");
    std::vector<std::pair<unsigned, unsigned>> candidates;
    for (unsigned y = 0; y < h; ++y)
        for (unsigned x = 0; x < w; ++x) {
            J p = map.plot(44 + x % 7, 55 + y % 7);
            if (p["feature"].str() == "FEATURE_FOREST")
                trees += 3;
            if (p["elevation"].str() == "flat" && p["feature"].type == J::Null)
                candidates.push_back(std::make_pair(x, y));
        }
    eligible = (unsigned)candidates.size();
    if (w == 7)
        units.push_back(std::make_pair(3u, 3u));
    else {
        require(eligible >= 50, "heavy eligible plots");
        for (unsigned j = 0; j < 50; ++j)
            units.push_back(candidates[j * eligible / 50]);
    }
}
J Population::report(unsigned uv, unsigned ut, unsigned tv, unsigned tt) const {
    J out = J::object();
    out["plots"] = plots;
    out["trees"] = trees;
    out["units"] = (unsigned)units.size();
    out["eligible_plots"] = eligible;
    out["first_unit"] = numbers(units.front().first, units.front().second);
    out["last_unit"] = numbers(units.back().first, units.back().second);
    Bytes bytes;
    for (size_t i = 0; i < units.size(); ++i) {
        append32(bytes, units[i].first);
        append32(bytes, units[i].second);
    }
    out["unit_plot_sha256"] = hash(bytes);
    out["logical_vertices"] = plots * 918 + (unsigned)units.size() * uv + trees * tv;
    out["logical_triangles"] = plots * 1536 + (unsigned)units.size() * ut + trees * tt;
    return out;
}
Matrix camera(V3 eye, unsigned w, unsigned h) {
    require(w && h, "camera viewport");
    V3 f = (V3(0, .2, 0) - eye).unit(), r = f.cross(V3(0, 1, 0)).unit(), u = r.cross(f);
    Matrix view, projection;
    V3 rows[] = {r, u, f * -1};
    for (int i = 0; i < 3; ++i) {
        view.m[i][0] = rows[i].x;
        view.m[i][1] = rows[i].y;
        view.m[i][2] = rows[i].z;
        view.m[i][3] = -rows[i].dot(eye);
    }
    double c = 1 / tan(25 * 3.14159265358979323846 / 180), nearPlane = .1, farPlane = 250;
    projection.m[0][0] = c / (double(w) / h);
    projection.m[1][1] = c;
    projection.m[2][2] = farPlane / (nearPlane - farPlane);
    projection.m[2][3] = nearPlane * farPlane / (nearPlane - farPlane);
    projection.m[3][2] = -1;
    projection.m[3][3] = 0;
    return projection * view;
}
J project(V3 p, V3 eye, unsigned w, unsigned h) {
    Matrix m = camera(eye, w, h);
    V3 clip = m.point(p);
    double cw = m.m[3][0] * p.x + m.m[3][1] * p.y + m.m[3][2] * p.z + m.m[3][3];
    require(cw != 0, "projection W");
    V3 ndc = clip * (1 / cw);
    J out = J::object();
    out["ndc"] = ndc.json();
    out["screen"] = numbers(w * (ndc.x + 1) / 2, h * (1 - ndc.y) / 2);
    return out;
}
J hexOperation(Inputs &inputs, const J &in) {
    std::string op = in["operation"].str();
    J out = J::object();
    if (op == "corner") {
        V3 p = corner((unsigned)in["corner"].num());
        out["xz"] = numbers(p.x, p.z);
        out["radius"] = sqrt(p.dot(p));
    } else if (op == "hex_center")
        out["center"] =
            hexCenter((unsigned)in["local_plot"][0].num(), (unsigned)in["local_plot"][1].num(),
                      (unsigned)in["workload"][0].num(), (unsigned)in["workload"][1].num(),
                      (unsigned)in["global_origin"][0].num(), (unsigned)in["global_origin"][1].num())
                .json();
    else if (op == "hex_topology")
        return Topology((unsigned)in["subdivision"].num()).report();
    else if (op == "project")
        return project(V3(in["point"]), V3(in["eye"]), (unsigned)in["viewport"][0].num(),
                       (unsigned)in["viewport"][1].num());
    else
        throw std::runtime_error("unimplemented hex operation " + op);
    return out;
}
} // namespace s1
