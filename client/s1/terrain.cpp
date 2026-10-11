#include "scene.h"
#include <cerrno>
namespace s1 {
static std::vector<std::string> split(const std::string &text, char separator) {
    std::vector<std::string> out;
    std::istringstream stream(text);
    std::string row;
    while (std::getline(stream, row, separator)) {
        size_t first = row.find_first_not_of(" \r\n\t"), last = row.find_last_not_of(" \r\n\t");
        out.push_back(first == std::string::npos ? "" : row.substr(first, last - first + 1));
    }
    while (!out.empty() && out.back().empty())
        out.pop_back();
    return out;
}
static unsigned number(const std::string &s) {
    require(!s.empty() && s[0] != '-', "unsigned CSV number");
    char *end;
    errno = 0;
    unsigned long n = strtoul(s.c_str(), &end, s.size() > 2 && lower(s.substr(0, 2)) == "0x" ? 16 : 10);
    require(end != s.c_str() && !*end && errno != ERANGE, "invalid CSV number: " + s);
    return n;
}
Piece::Piece(Inputs &in, const std::string &name) : kind(name), lo(65535), hi(0) {
    const char *kinds[] = {"grass", "grass_hill", "plains", "plains_hill", "mountain"};
    const char *paths[] = {"Grass/Europe/Grass 01.csv", "Grass Hill/Europe/Grass_Hill_01.csv",
                           "Plains/Europe/Plains 01.csv", "Plains Hill/Europe/Plains Hill 01.csv",
                           "Mountain/Europe/Euro_Moun_1_1.csv"};
    int index = -1;
    for (int i = 0; i < 5; ++i)
        if (kind == kinds[i])
            index = i;
    require(index >= 0, "unknown terrain kind");
    std::string path = std::string("game/Assets/terrain/pieces/") + paths[index];
    const Bytes &csv = in.get(path);
    std::vector<std::string> lines = split(std::string(csv.begin(), csv.end()), '\n');
    std::vector<std::vector<std::string>> rows;
    for (size_t i = 0; i < lines.size(); ++i)
        if (!lines[i].empty())
            rows.push_back(split(lines[i], ','));
    require(rows.size() == 11 && rows[0].size() == 1 && rows[5].size() == 2 && rows[10].size() == 2,
            "piece CSV structure");
    descriptor = J::object();
    descriptor["version"] = number(rows[0][0]);
    descriptor["dimensions"] = numbers(number(rows[5][0]), number(rows[5][1]));
    require(descriptor["version"].num() == 3 || descriptor["version"].num() == 4, "piece CSV version");
    require(number(rows[5][0]) == 4 && number(rows[5][1]) == 4, "piece CSV dimensions");
    descriptor["dependencies"] = J::array();
    descriptor["masks"] = J::array();
    for (int i = 1; i <= 4; ++i) {
        require(rows[i].size() == 1, "piece dependency row");
        descriptor["dependencies"].add(rows[i][0]);
    }
    for (int i = 6; i < 10; ++i) {
        require(rows[i].size() == 4, "piece mask row");
        J row = J::array();
        for (int j = 0; j < 4; ++j)
            row.add(number(rows[i][j]));
        descriptor["masks"].add(row);
    }
    descriptor["trailer"] = numbers(number(rows[10][0]), number(rows[10][1]));
    const Bytes &height = in.get(path.substr(0, path.find_last_of('/') + 1) + rows[1][0]);
    Texture dds = decodeDds(height, false);
    require(dds.w == 128 && dds.h == 128 && dds.format == "D3DFMT_36", "height DDS storage");
    bounds(128, 128 * 128 * 8, height.size(), "height DDS extent");
    for (unsigned i = 0; i < 128 * 128; ++i) {
        unsigned r = u16(height, 128 + i * 8);
        red.push_back(r);
        lo = std::min(lo, r);
        hi = std::max(hi, r);
    }
    descriptor["height_red_min"] = lo;
    descriptor["height_red_max"] = hi;
    amplitude = kind == "mountain" ? .95 : kind.find("hill") != std::string::npos ? .35 : .025;
}
double Piece::height(double x, double z) const {
    double rho = std::max(2 * fabs(x) / sqrt(3.), std::max(fabs(z + x / sqrt(3.)), fabs(z - x / sqrt(3.))));
    if (rho >= 1 || lo == hi)
        return 0;
    double u = 127 * std::max(0., std::min(1., x / sqrt(3.) + .5)),
           v = 127 * std::max(0., std::min(1., z / 2 + .5));
    unsigned ix = (unsigned)u, iy = (unsigned)v, jx = std::min(ix + 1, 127u), jy = std::min(iy + 1, 127u);
    double fx = u - ix, fy = v - iy;
    double r = (red[iy * 128 + ix] * (1 - fx) + red[iy * 128 + jx] * fx) * (1 - fy) +
               (red[jy * 128 + ix] * (1 - fx) + red[jy * 128 + jx] * fx) * fy;
    return amplitude * (r - lo) / (hi - lo) * (1 - pow(rho, 4));
}
V3 Piece::normal(double x, double z) const {
    const double e = 1. / 1024;
    return V3(-(height(x + e, z) - height(x - e, z)) / (2 * e), 1,
              -(height(x, z + e) - height(x, z - e)) / (2 * e))
        .unit();
}
std::string pieceKind(const std::string &terrain, unsigned elevation) {
    require(elevation <= 2, "terrain elevation");
    if (elevation == 2)
        return "mountain";
    require(terrain == "TERRAIN_GRASS" || terrain == "TERRAIN_PLAINS", "unsupported scene terrain");
    return std::string(terrain == "TERRAIN_GRASS" ? "grass" : "plains") + (elevation ? "_hill" : "");
}
double layerWeight(const std::string &kind, double relief) {
    if (kind == "grass" || kind == "plains")
        return 0;
    require(kind == "grass_hill" || kind == "plains_hill" || kind == "mountain", "layer kind");
    double a = kind == "mountain" ? .35 : .2, q = std::max(0., std::min(1., (relief - a) / (.8 - a)));
    return q * q * (3 - 2 * q) * (kind == "mountain" ? 1 : .35);
}
J terrainOperation(Inputs &inputs, const J &in) {
    J out = J::object();
    std::string op = in["operation"].str(), kind = in["kind"].str();
    if (op == "select_piece")
        out["kind"] = pieceKind(in["terrain"].str(), (unsigned)in["elevation"].num());
    else if (op == "layer_weight")
        out["secondary_weight"] = layerWeight(kind, in["relief"].num());
    else {
        Piece piece(inputs, kind);
        if (op == "piece_descriptor")
            return piece.descriptor;
        require(op == "height_normal", "terrain operation");
        double x = in["local_xz"][0].num(), z = in["local_xz"][1].num();
        out["height"] = piece.height(x, z);
        out["normal"] = piece.normal(x, z).json();
    }
    return out;
}
Map::Map(const Bytes &bytes) {
    bounds(0, 42, bytes.size(), "map header");
    version = bytes[0] & 127;
    w = u32(bytes, 1);
    h = u32(bytes, 5);
    require((version == 7 || version == 11 || version == 12) && w && h && w <= 32768 && h <= 32768 &&
                (size_t)w * h <= 32768,
            "map version/dimensions");
    size_t p = 42, total = 0;
    for (int i = 0; i < 7; ++i) {
        unsigned n = u32(bytes, 14 + i * 4);
        total += n;
        require(total <= 1048576, "map metadata limit");
        bounds(p, n, bytes.size(), "map metadata extent");
        if (i < 4) {
            size_t start = p;
            for (size_t j = p; j < p + n; ++j)
                if (!bytes[j]) {
                    std::string name(bytes.begin() + start, bytes.begin() + j);
                    wide(name);
                    tables[i].push_back(name);
                    start = j + 1;
                }
            require(start == p + n, "map table terminator");
        }
        p += n;
    }
    if (version >= 11) {
        unsigned n = u32(bytes, p);
        p += 4;
        require(n <= 64, "map world size length");
        bounds(p, n, bytes.size(), "map world size");
        p += n;
    }
    size_t count = (size_t)w * h * 8;
    bounds(p, count, bytes.size(), "map base array");
    records = Bytes(bytes.begin() + p, bytes.begin() + p + count);
    for (unsigned y = 0; y < h; ++y)
        for (unsigned x = 0; x < w; ++x)
            plot(x, y);
}
J Map::plot(unsigned x, unsigned y) const {
    require(x < w && y < h, "map plot coordinate");
    const Byte *r = &records[(x + y * w) * 8];
    require(r[4] <= 2, "map elevation");
    J out = J::object();
    out["raw"] = J::array();
    for (int i = 0; i < 8; ++i)
        out["raw"].add(unsigned(r[i]));
    const char *names[] = {"terrain", "feature", "natural_wonder", "resource"};
    unsigned fields[] = {0, 2, 6, 1};
    for (int i = 0; i < 4; ++i) {
        unsigned id = r[fields[i]];
        if (i && id == 255)
            out[names[i]] = J();
        else {
            require(id < tables[i].size(), "map table ID");
            out[names[i]] = tables[i][id];
        }
    }
    const char *elevations[] = {"flat", "hills", "mountains"};
    out["elevation"] = elevations[r[4]];
    out["continent"] = unsigned(r[5]);
    out["resource_amount"] = unsigned(r[7]);
    out["major_start"] = (r[3] & 64) != 0;
    out["minor_start"] = (r[3] & 128) != 0;
    out["rivers"] = J::object();
    const char *rivers[] = {"W_OF_RIVER", "NW_OF_RIVER", "NE_OF_RIVER"}, *positive[] = {"S", "NE", "NW"},
               *negative[] = {"N", "SW", "SE"};
    for (int i = 0; i < 3; ++i) {
        J river = J::object();
        bool present = (r[3] & (1 << i)) != 0;
        river["present"] = present;
        river["flow"] = present ? J((r[3] & (8 << i)) ? positive[i] : negative[i]) : J();
        out["rivers"][rivers[i]] = river;
    }
    return out;
}
J Map::crop(unsigned x, unsigned y, unsigned width, unsigned height) const {
    require(x <= w && width <= w - x && y <= h && height <= h - y, "map crop bounds");
    Bytes bytes;
    J out = J::object();
    out["terrain_counts"] = J::object();
    out["elevation_counts"] = J::object();
    unsigned forests = 0, rivers = 0;
    for (unsigned j = 0; j < height; ++j)
        for (unsigned i = 0; i < width; ++i) {
            size_t pos = ((x + i) + (y + j) * w) * 8;
            bytes.insert(bytes.end(), records.begin() + pos, records.begin() + pos + 8);
            J p = plot(x + i, y + j);
            std::string terrain = p["terrain"].str(), elevation = J(unsigned(records[pos + 4])).dump();
            out["terrain_counts"][terrain] = out["terrain_counts"][terrain].num() + 1;
            out["elevation_counts"][elevation] = out["elevation_counts"][elevation].num() + 1;
            if (p["feature"].str() == "FEATURE_FOREST")
                ++forests;
            if (records[pos + 3] & 7)
                ++rivers;
        }
    out["plots"] = width * height;
    out["sha256"] = hash(bytes);
    out["forests"] = forests;
    out["river_plots"] = rivers;
    return out;
}
J mapOperation(Inputs &inputs, const J &in) {
    Map map(inputs.get(in["asset"].str()));
    std::string op = in["operation"].str();
    if (op == "plot")
        return map.plot((unsigned)in["x"].num(), (unsigned)in["y"].num());
    if (op == "crop")
        return map.crop((unsigned)in["origin"][0].num(), (unsigned)in["origin"][1].num(),
                        (unsigned)in["size"][0].num(), (unsigned)in["size"][1].num());
    require(op == "base_array", "map operation");
    J out = J::object();
    out["version"] = map.version;
    out["width"] = map.w;
    out["height"] = map.h;
    out["record_count"] = map.w * map.h;
    out["sha256"] = hash(map.records);
    return out;
}
} // namespace s1
