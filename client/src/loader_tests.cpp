#include "tests.h"
namespace c3 {
static void same(const J &actual, const J &expected, const std::string &at) {
    if (expected.type == J::Object) {
        for (std::map<std::string, J>::const_iterator i = expected.o.begin(); i != expected.o.end(); ++i) {
            require(actual.has(i->first), at + " missing " + i->first);
            same(actual[i->first], i->second, at + "." + i->first);
        }
    } else
        require(actual.dump() == expected.dump(),
                at + " expected " + expected.dump() + " actual " + actual.dump());
}
static J row(const std::string &kind, const std::string &name) {
    J r = J::object();
    r["kind"] = kind;
    r["name"] = name;
    r["status"] = "PASS";
    return r;
}
J loaderTests(Vfs &v, const std::string &spec) {
    J result = J::object();
    result["tests"] = J::array();
    J fpk = jsonFile(spec + "/fpk-test-vectors.json");
    for (size_t p = 0; p < fpk["packages"].a.size(); ++p) {
        const J &expected = fpk["packages"][p];
        std::string path = expected["path"].str();
        J r = row("fpk-package", path);
        try {
            Fpk file(v.physical(path));
            require(hash(file.data) == expected["sha256"].str(), "package source hash differs");
            require(file.data.size() == expected["size"].num() &&
                        file.entries.size() == expected["entry_count"].num() &&
                        file.tableEnd == expected["table_end"].num(),
                    "FPK package metadata");
            result["tests"].add(r);
            for (size_t i = 0; i < expected["vectors"].a.size(); ++i) {
                const J &e = expected["vectors"][i];
                J test = row("fpk-entry", path + "::" + e["name"].str());
                try {
                    unsigned index = (unsigned)e["index"].num();
                    require(index < file.entries.size(), "entry index");
                    const Entry &entry = file.entries[index];
                    require(entry.name == e["name"].str() && entry.offset == e["offset"].num() &&
                                entry.size == e["size"].num() && entry.low == e["opaque_low"].num() &&
                                entry.high == e["opaque_high"].num() &&
                                entry.table == e["table_offset"].num() &&
                                entry.name.size() == e["name_length"].num(),
                            "entry metadata");
                    require(hash(file.extract(entry.name)) == e["sha256"].str(), "payload digest");
                } catch (const std::exception &error) {
                    test["status"] = "FAIL";
                    test["error"] = error.what();
                }
                result["tests"].add(test);
            }
        } catch (const std::exception &error) {
            r["status"] = "FAIL";
            r["error"] = error.what();
            result["tests"].add(r);
            for (size_t i = 0; i < expected["vectors"].a.size(); ++i) {
                J failed = row("fpk-entry", path + "::" + expected["vectors"][i]["name"].str());
                failed["status"] = "FAIL";
                failed["error"] = "package loader failed";
                result["tests"].add(failed);
            }
        }
    }
    J data = jsonFile(spec + "/texture-font-test-vectors.json");
    for (size_t i = 0; i < data["dds_vectors"].a.size(); ++i) {
        const J &expected = data["dds_vectors"][i];
        std::string path = expected["path"].str();
        J r = row("dds-header", path);
        try {
            Bytes bytes = v.read(path);
            require(hash(bytes) == expected["sha256"].str() && bytes.size() == expected["size"].num(),
                    "DDS source identity");
            Texture header = decodeDds(bytes, false);
            same(header.header, expected["header"], path);
            try {
                Texture pixels = decodeDds(bytes);
                r["pixel_decode"] = "PASS";
                r["rgba_sha256"] = hash(pixels.rgba);
            } catch (const std::exception &e) {
                r["pixel_decode"] = "UNSUPPORTED";
                r["pixel_limit"] = e.what();
            }
        } catch (const std::exception &e) {
            r["status"] = "FAIL";
            r["error"] = e.what();
        }
        result["tests"].add(r);
    }
    for (size_t i = 0; i < data["tile_pairs"].a.size(); ++i) {
        const J &e = data["tile_pairs"][i];
        J r = row("tile-pair-C1-zero-transparent", e["atlas"].str());
        try {
            Bytes a = v.read(e["atlas"].str()), b = v.read(e["index"].str());
            require(hash(a) == e["atlas_sha256"].str() && hash(b) == e["index_sha256"].str(),
                    "tile pair source hashes");
            Texture atlas = decodeDds(a), index = decodeDds(b);
            Texture logical = reconstruct(atlas, index, true);
            require(logical.w == e["logical_width"].num() && logical.h == e["logical_height"].num(),
                    "logical tile dimensions");
            require(hash(logical.raw) == e["decoded_sha256"].str(), "C1 logical digest");
            r["C2_rendering_note"] = "runtime samples tile zero, unlike the C1 measurement digest";
        } catch (const std::exception &error) {
            r["status"] = "FAIL";
            r["error"] = error.what();
        }
        result["tests"].add(r);
    }
    for (size_t i = 0; i < data["glyph_metrics"].a.size(); ++i) {
        const J &e = data["glyph_metrics"][i];
        J r = row("ggxml", e["path"].str());
        try {
            Bytes bytes = v.read(e["path"].str());
            require(hash(bytes) == e["sha256"].str(), "ggxml source hash");
            Font f(bytes);
            require(f.w == e["dimensions"]["width"].num() && f.h == e["dimensions"]["height"].num() &&
                        f.glyphs.size() == e["actual_glyph_count"].num(),
                    "ggxml dimensions/actual count");
            const Xml *gs = f.xml.child("glyphs");
            for (std::map<std::string, J>::const_iterator a = e["glyph_attributes"].o.begin();
                 a != e["glyph_attributes"].o.end(); ++a)
                require(gs->get(a->first) == a->second.str(), "ggxml global metric " + a->first);
            for (size_t j = 0; j < e["glyph_samples"].a.size(); ++j) {
                const J &sample = e["glyph_samples"][j];
                const Glyph &g = f.glyph((unsigned)sample["ch"].num());
                J actual = J::object();
                actual["ch"] = g.ch;
                actual["u"] = g.u;
                actual["v"] = g.v;
                actual["width"] = g.w;
                actual["height"] = g.h;
                actual["a"] = g.a;
                actual["b"] = g.b;
                actual["c"] = g.c;
                actual["originx"] = g.ox;
                actual["originy"] = g.oy;
                same(actual, sample, "glyph sample");
            }
            require(f.textures.size() == e["textures"].a.size() && f.layers.size() == e["styles"].a.size(),
                    "ggxml textures/styles count");
            for (size_t j = 0; j < e["textures"].a.size(); ++j)
                require(f.textures[e["textures"][j]["name"].str()] == e["textures"][j]["src"].str(),
                        "ggxml texture");
        } catch (const std::exception &error) {
            r["status"] = "FAIL";
            r["error"] = error.what();
        }
        result["tests"].add(r);
    }
    J summary = J::object();
    for (size_t i = 0; i < result["tests"].a.size(); ++i) {
        const J &r = result["tests"][i];
        std::string kind = r["kind"].str(), status = r["status"].str();
        summary[kind][status] = summary[kind][status].num() + 1;
    }
    result["summary"] = summary;
    return result;
}
} // namespace c3
