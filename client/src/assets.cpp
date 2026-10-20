#include "assets.h"
namespace c3 {
Fpk::Fpk(const std::string &path, bool mapped) : base(NULL), length(0), mapping(NULL) {
    if (mapped) {
        HANDLE file = CreateFileW(wide(path).c_str(), GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
        require(file != INVALID_HANDLE_VALUE, "FPK open " + path);
        LARGE_INTEGER size; BOOL sized = GetFileSizeEx(file, &size);
        mapping = sized && size.QuadPart > 0 ? CreateFileMappingW(file, NULL, PAGE_READONLY, 0, 0, NULL) : NULL;
        CloseHandle(file);
        require(mapping != NULL, "FPK mapping " + path);
        base = (const Byte *)MapViewOfFile(mapping, FILE_MAP_READ, 0, 0, 0); length = (size_t)size.QuadPart;
        require(base != NULL, "FPK view " + path);
    } else {
        data = readFile(path); base = data.empty() ? NULL : &data[0]; length = data.size();
    }
    parse();
}
Fpk::Fpk(const Bytes &bytes) : data(bytes), base(bytes.empty() ? NULL : &data[0]), length(data.size()), mapping(NULL) {
    parse();
}
Fpk::~Fpk() {
    if (mapping) { UnmapViewOfFile(base); CloseHandle(mapping); }
}
static unsigned le32(const Byte *b, size_t size, size_t at) {
    require(at + 4 <= size, "FPK u32 bounds");
    return b[at] | b[at + 1] << 8 | b[at + 2] << 16 | (unsigned)b[at + 3] << 24;
}
void Fpk::parse() {
    const Byte *d = base; const size_t size = length;
    require(size >= 14 && le32(d, size, 0) == 6 && memcmp(d + 4, "FPK_", 4) == 0 && (le32(d, size, 8) & 0xffff) == 0,
            "unsupported FPK header");
    unsigned count = le32(d, size, 10);
    require(count <= size / 20, "FPK entry count");
    size_t p = 14;
    std::set<std::string> names;
    for (unsigned i = 0; i < count; ++i) {
        Entry e;
        e.table = (unsigned)p;
        unsigned n = le32(d, size, p);
        p += 4;
        require(n && n <= 4096 && p + n <= size, "FPK name bounds");
        e.name = std::string((const char *)d + p, n);
        p += n;
        require(e.name.find_first_of("/\\\0", 0, 3) == std::string::npos && e.name == lower(e.name) &&
                    names.insert(e.name).second,
                "FPK name");
        for (size_t k = 0; k < e.name.size(); ++k)
            require((Byte)e.name[k] < 128, "unmeasured FPK non-ASCII name");
        unsigned pad = (-n) & 3;
        for (unsigned j = 0; j < pad; ++j)
            require(p < size && d[p++] == (j ? 0 : pad), "FPK name padding");
        e.low = le32(d, size, p);
        e.high = le32(d, size, p + 4);
        e.size = le32(d, size, p + 8);
        e.offset = le32(d, size, p + 12);
        p += 16;
        entries.push_back(e);
    }
    tableEnd = p;
    size_t expected = (p + 3) & ~size_t(3);
    for (size_t i = 0; i < entries.size(); ++i) {
        const Entry &e = entries[i];
        require(e.offset == expected && e.offset <= size && e.size <= size - e.offset,
                "FPK payload range/order");
        for (; p < e.offset; ++p)
            require(d[p] == 0, "FPK alignment bytes");
        p = (size_t)e.offset + e.size;
        expected = (p + 3) & ~size_t(3);
    }
    require(expected == size, "FPK final length");
    for (; p < size; ++p)
        require(d[p] == 0, "FPK final padding");
}
Bytes Fpk::extract(const std::string &name) const {
    for (size_t i = 0; i < entries.size(); ++i)
        if (entries[i].name == name)
            return Bytes(base + entries[i].offset, base + entries[i].offset + entries[i].size);
    throw std::runtime_error("FPK missing entry " + name);
}
static std::string hexBytes(const Bytes &b, size_t at, size_t count) {
    require(at + count <= b.size(), "hex range");
    std::string s;
    char t[3];
    for (size_t i = 0; i < count; ++i) {
        sprintf(t, "%02x", b[at + i]);
        s += t;
    }
    return s;
}
static void rgb565(unsigned c, Byte *p) {
    p[0] = Byte(((c >> 11) & 31) * 255 / 31);
    p[1] = Byte(((c >> 5) & 63) * 255 / 63);
    p[2] = Byte((c & 31) * 255 / 31);
    p[3] = 255;
}
// C2-TEXTURE-13/14: named public reference arithmetic, deliberately separate from runtime decodeDds.
J bc1Reference(const Bytes &block) {
    require(block.size() == 8, "BC1 reference block must be eight bytes");
    unsigned endpoints[2] = {u16(block, 0), u16(block, 2)}, selectors = u32(block, 4);
    unsigned palette[4][4] = {{0}};
    J out = J::object(); out["endpoints_rgb565"] = numbers(endpoints[0], endpoints[1]); out["endpoints_rgb8"] = J::array();
    for (int i = 0; i < 2; ++i) {
        unsigned r = endpoints[i] >> 11, g = (endpoints[i] >> 5) & 63, b = endpoints[i] & 31;
        palette[i][0] = (r << 3) + (r >> 2); palette[i][1] = (g << 2) + (g >> 4); palette[i][2] = (b << 3) + (b >> 2); palette[i][3] = 255;
        J rgb = J::array(); for (int k = 0; k < 3; ++k) rgb.add(palette[i][k]); out["endpoints_rgb8"].add(rgb);
    }
    bool four = endpoints[0] > endpoints[1]; out["mode"] = four ? "four-color" : "three-color-alpha";
    for (int k = 0; k < 3; ++k) {
        palette[2][k] = four ? (2 * palette[0][k] + palette[1][k]) / 3 : (palette[0][k] + palette[1][k]) / 2;
        if (four) palette[3][k] = (palette[0][k] + 2 * palette[1][k]) / 3;
    }
    palette[2][3] = 255; palette[3][3] = four ? 255 : 0;
    out["reference_palette_rgba8"] = J::array(); out["selectors_row_major"] = J::array(); out["reference_pixels_rgba8"] = J::array();
    for (int i = 0; i < 4; ++i) out["reference_palette_rgba8"].add(numbers(palette[i][0], palette[i][1], palette[i][2], palette[i][3]));
    for (int i = 0; i < 16; ++i) {
        unsigned index = (selectors >> (2 * i)) & 3;
        out["selectors_row_major"].add(index); out["reference_pixels_rgba8"].add(out["reference_palette_rgba8"][index]);
    }
    out["native_gpu_exact"] = false; return out;
}
Texture decodeDds(const Bytes &d, bool pixels) {
    require(d.size() >= 128 && memcmp(&d[0], "DDS ", 4) == 0, "DDS signature/size");
    Texture t;
    unsigned header = u32(d, 4), pf = u32(d, 80), four = u32(d, 84), bits = u32(d, 88);
    t.h = u32(d, 12);
    t.w = u32(d, 16);
    require((header == 124 || header == 24) && u32(d, 76) == 32 && t.w && t.h && t.w <= 16384 && t.h <= 16384,
            "DDS header/dimensions");
    if ((pf & 4) && four) {
        if (four == 0x31545844)
            t.format = "DXT1";
        else if (four == 0x33545844)
            t.format = "DXT3";
        else if (four == 0x35545844)
            t.format = "DXT5";
        else if (four == 36)
            t.format = "D3DFMT_36";
        else if (four == 114)
            t.format = "D3DFMT_114";
        else if (four < 256)
            t.format = "D3DFMT_" + J(four).dump();
        else
            throw std::runtime_error("unsupported DDS FourCC");
    } else if (pf == 2 && bits == 8 && u32(d, 104) == 255)
        t.format = "A8";
    else if ((pf & 0x20000) && bits == 8 && u32(d, 92) == 255)
        t.format = "L8";
    else if ((pf & 0x20000) && bits == 16 && u32(d, 92) == 65535)
        t.format = "L16";
    else if (bits == 32 && u32(d, 92) == 0xff0000 && u32(d, 96) == 0xff00 && u32(d, 100) == 0xff &&
             u32(d, 104) == 0xff000000)
        t.format = "BGRA8";
    else
        t.format = "MASKED_UNKNOWN";
    if (d[116] == 'B' && d[117] == 'C') {
        std::string n(d.begin() + 118, d.begin() + 121);
        char *end;
        t.tile = strtoul(n.c_str(), &end, 16);
        require(*end == 0 && t.tile && !(t.tile & (t.tile - 1)), "DDS tile marker");
    }
    t.header = J::object();
    const char *names[] = {"header_size",          "flags", "height",   "width",
                           "pitch_or_linear_size", "depth", "mip_count"};
    for (int i = 0; i < 7; ++i)
        t.header[names[i]] = u32(d, 4 + 4 * i);
    t.header["pixel_format_size"] = u32(d, 76);
    t.header["pixel_flags"] = pf;
    t.header["fourcc_hex"] = hexBytes(d, 84, 4);
    t.header["rgb_bit_count"] = bits;
    t.header["masks"] = numbers(u32(d, 92), u32(d, 96), u32(d, 100), u32(d, 104));
    t.header["caps"] = u32(d, 108);
    t.header["caps2"] = u32(d, 112);
    t.header["reserved_116_120_hex"] = hexBytes(d, 116, 5);
    t.header["format"] = t.format;
    if (t.tile)
        t.header["tile_size"] = t.tile;
    if (header != 124)
        t.header["nonstandard_header_size"] = true;
    if (!pixels)
        return t;
    require(t.format != "D3DFMT_114" && t.format != "D3DFMT_113" && t.format != "D3DFMT_116" &&
                t.format != "MASKED_UNKNOWN",
            "UNKNOWN DDS/FIC pixel interpretation; no success fallback");
    bool dxt = t.format.substr(0, 3) == "DXT";
    t.bpp = t.format == "BGRA8" ? 4 : t.format == "L16" ? 2 : t.format == "D3DFMT_36" ? 8 : 1;
    size_t count = dxt ? size_t((t.w + 3) / 4) * ((t.h + 3) / 4) * (t.format == "DXT1" ? 8 : 16)
                       : size_t(t.w) * t.h * t.bpp;
    require(count <= d.size() - 128, "DDS base payload truncated");
    t.raw = Bytes(d.begin() + 128, d.begin() + 128 + count);
    t.rgba.resize(size_t(t.w) * t.h * 4);
    if (!dxt) {
        for (size_t i = 0; i < size_t(t.w) * t.h; ++i) {
            Byte *out = &t.rgba[i * 4];
            const Byte *in = &t.raw[i * t.bpp];
            if (t.format == "BGRA8") {
                out[0] = in[2];
                out[1] = in[1];
                out[2] = in[0];
                out[3] = in[3];
            } else if (t.format == "A8") {
                out[0] = out[1] = out[2] = 255;
                out[3] = *in;
            } else if (t.format == "D3DFMT_36") {
                for (int k = 0; k < 4; ++k)
                    out[k] = in[k * 2 + 1];
            } else {
                out[0] = out[1] = out[2] = in[t.bpp - 1];
                out[3] = 255;
            }
        }
        return t;
    }
    for (unsigned by = 0; by < (t.h + 3) / 4; ++by)
        for (unsigned bx = 0; bx < (t.w + 3) / 4; ++bx) {
            size_t p = (by * ((t.w + 3) / 4) + bx) * (t.format == "DXT1" ? 8 : 16);
            size_t cp = p + (t.format == "DXT1" ? 0 : 8);
            unsigned c0 = u16(t.raw, cp), c1 = u16(t.raw, cp + 2), indices = u32(t.raw, cp + 4);
            Byte colors[4][4];
            rgb565(c0, colors[0]);
            rgb565(c1, colors[1]);
            if (c0 > c1 || t.format != "DXT1") {
                for (int k = 0; k < 3; ++k) {
                    colors[2][k] = (2 * colors[0][k] + colors[1][k]) / 3;
                    colors[3][k] = (colors[0][k] + 2 * colors[1][k]) / 3;
                }
                colors[2][3] = colors[3][3] = 255;
            } else {
                for (int k = 0; k < 3; ++k)
                    colors[2][k] = (colors[0][k] + colors[1][k]) / 2;
                colors[2][3] = 255;
                memset(colors[3], 0, 4);
            }
            Byte alpha[8];
            unsigned __int64 ai = 0;
            if (t.format == "DXT5") {
                alpha[0] = t.raw[p];
                alpha[1] = t.raw[p + 1];
                for (int k = 0; k < 6; ++k)
                    ai |= (unsigned __int64)t.raw[p + 2 + k] << (8 * k);
                if (alpha[0] > alpha[1])
                    for (int k = 1; k <= 6; ++k)
                        alpha[k + 1] = ((7 - k) * alpha[0] + k * alpha[1]) / 7;
                else {
                    for (int k = 1; k <= 4; ++k)
                        alpha[k + 1] = ((5 - k) * alpha[0] + k * alpha[1]) / 5;
                    alpha[6] = 0;
                    alpha[7] = 255;
                }
            }
            for (unsigned i = 0; i < 16; ++i) {
                unsigned x = bx * 4 + i % 4, y = by * 4 + i / 4;
                if (x >= t.w || y >= t.h)
                    continue;
                Byte *out = &t.rgba[(y * t.w + x) * 4];
                memcpy(out, colors[(indices >> (2 * i)) & 3], 4);
                if (t.format == "DXT3")
                    out[3] = ((t.raw[p + i / 2] >> (4 * (i % 2))) & 15) * 17;
                else if (t.format == "DXT5")
                    out[3] = alpha[(ai >> (3 * i)) & 7];
            }
        }
    return t;
}
Texture reconstruct(const Texture &a, const Texture &idx, bool zeroTransparent) {
    require(a.tile && idx.tile == a.tile && (a.format == "A8" || a.format == "BGRA8") && a.w % a.tile == 0 &&
                a.h % a.tile == 0 && (idx.format == "L8" || idx.format == "L16"),
            "tile pair dimensions/format");
    Texture t;
    t.w = idx.w * a.tile;
    t.h = idx.h * a.tile;
    t.format = a.format;
    t.bpp = a.bpp;
    require(t.w <= 16384 && t.h <= 16384, "logical texture limit");
    t.rgba.resize(size_t(t.w) * t.h * 4);
    t.raw.resize(size_t(t.w) * t.h * t.bpp);
    unsigned cols = a.w / a.tile;
    for (unsigned y = 0; y < idx.h; ++y)
        for (unsigned x = 0; x < idx.w; ++x) {
            size_t off = (y * idx.w + x) * idx.bpp;
            unsigned tile = idx.bpp == 1 ? idx.raw[off] : u16(idx.raw, off);
            require(tile < (a.w / a.tile) * (a.h / a.tile), "tile index bounds");
            for (unsigned yy = 0; yy < a.tile; ++yy)
                for (unsigned xx = 0; xx < a.tile; ++xx) {
                    size_t dest = (size_t(y * a.tile + yy) * t.w + x * a.tile + xx),
                           src = (size_t(tile / cols * a.tile + yy) * a.w + tile % cols * a.tile + xx);
                    if (tile == 0 && zeroTransparent)
                        continue;
                    memcpy(&t.rgba[dest * 4], &a.rgba[src * 4], 4);
                    memcpy(&t.raw[dest * t.bpp], &a.raw[src * a.bpp], t.bpp);
                }
        }
    return t;
}
static int number(const Xml &x, const char *name, int fallback = 0) {
    return x.has(name) ? atoi(x.get(name).c_str()) : fallback;
}
Font::Font(const Bytes &bytes) {
    xml = parseXml(std::string(bytes.begin(), bytes.end()));
    require(xml.tag == "glyphgen", "ggxml root");
    const Xml *tx = xml.child("textures"), *gs = xml.child("glyphs");
    require(tx && gs, "ggxml sections");
    w = number(*tx, "width");
    h = number(*tx, "height");
    require(w > 0 && h > 0, "ggxml dimensions");
    ascent = number(*gs, "ascent");
    descent = number(*gs, "descent");
    ascadj = number(*gs, "ascadj", 2);
    spacing = number(*gs, "spacing");
    declared = number(*gs, "count");
    for (size_t i = 0; i < gs->children.size(); ++i) {
        const Xml &x = gs->children[i];
        if (x.tag != "glyph")
            continue;
        Glyph g;
        g.ch = number(x, "ch");
        g.u = number(x, "u");
        g.v = number(x, "v");
        g.w = number(x, "width");
        g.h = number(x, "height");
        g.a = number(x, "a");
        g.b = number(x, "b");
        g.c = number(x, "c");
        g.ox = number(x, "originx");
        g.oy = number(x, "originy");
        glyphs[g.ch] = g;
    }
    for (size_t i = 0; i < tx->children.size(); ++i)
        textures[tx->children[i].get("name")] = tx->children[i].get("src");
    const Xml *styles = xml.child("styles");
    if (styles)
        for (size_t i = 0; i < styles->children.size(); ++i) {
            const Xml &st = styles->children[i];
            const Xml *ls = st.child("layers");
            styleNames.push_back(st.get("name"));
            if (ls && !layers.count(st.get("name")))
                layers[st.get("name")] = ls->children;
        }
}
const Glyph &Font::glyph(unsigned ch) const {
    std::map<unsigned, Glyph>::const_iterator i = glyphs.find(ch);
    if (i == glyphs.end())
        i = glyphs.find(32);
    require(i != glyphs.end(), "font lacks requested and fallback space glyph");
    return i->second;
}
// C2-LOAD-25: eligibility precedes rank; Common art has no UI-skin predicate.
bool eligibleSkin(const J &a, const std::string &selectedSet, const std::string &platform, const J &criteria) {
    if (!a.has("set") || !a.has("platform")) return false;
    if (a["set"].str() != "BaseGame" && (selectedSet.empty() || a["set"].str() != selectedSet)) return false;
    if (a["platform"].str() != "Common" && a["platform"].str() != platform) return false;
    for (std::map<std::string, J>::const_iterator i = criteria.o.begin(); i != criteria.o.end(); ++i)
        if (!a.has(i->first) || a[i->first].dump() != i->second.dump()) return false;
    return true;
}
J eligibleMounts(const J &registered, const J &profile) {
    J out = J::array();
    for (size_t i = 0; i < registered.a.size(); ++i) {
        const J &m = registered[i];
        if (!profile.has("selected_ui_set") || !m.has("skin") ||
            eligibleSkin(m["skin"], profile["selected_ui_set"].str(), profile["current_platform"].str(),
                         profile["skin_criteria"])) out.add(m);
    }
    return out;
}
J orderMounts(const J &registered) {
    J out = J::array();
    for (size_t i = 0; i < registered.a.size(); ++i) {
        J m = registered[i];
        if (!m["active"].boolean(true)) continue;
        if (m.has("mod_record") && !(m["mod_record"]["activated"].boolean() &&
                                      m["mod_record"]["import_into_vfs"].boolean())) continue;
        size_t at = out.a.size();
        if (m.has("ui_priority")) {
            double rank = 2 * m["ui_priority"].num() + m["submount"].num();
            m["rank"] = rank;
            for (size_t j = 0; j < out.a.size(); ++j)
                if (out[j].has("rank") && out[j]["rank"].num() > rank) { at = j; break; }
        }
        out.a.insert(out.a.begin() + at, m);
    }
    return out;
}
static J mountHit(const J &entries, const std::string &key) {
    for (size_t i = 0; i < entries.a.size(); ++i) {
        J entry = entries[i].type == J::String ? J::object() : entries[i];
        if (entries[i].type == J::String) entry["path"] = entries[i];
        if (basename(entry["path"].str()) == key) return entry;
    }
    return J();
}
J resolveMounted(const J &mounts, const J &root, const std::string &request) {
    std::string key = basename(request);
    J fallback;
    for (size_t i = mounts.a.size(); i > 0; --i) {
        const J &mount = mounts[i - 1];
        J found = mountHit(mount["entries"], key);
        if (found.type == J::Null) continue;
        found["mount"] = mount["name"];
        if (mount["override"].boolean(true) && found["override"].boolean(true)) return found;
        if (fallback.type == J::Null) fallback = found;
    }
    J found = mountHit(root, key);
    if (found.type != J::Null) { found["mount"] = "Assets"; return found; }
    return fallback;
}
J enumerateLua(const J &mounts, const J &root) {
    J out = J::array();
    for (size_t i = mounts.a.size() + 1; i > 0; --i) {
        const J &entries = i == 1 ? root : mounts[i - 2].has("qualified_include_order")
            ? mounts[i - 2]["qualified_include_order"] : mounts[i - 2]["entries"];
        for (size_t j = 0; j < entries.a.size(); ++j) {
            std::string path = entries[j].type == J::String ? entries[j].str() : entries[j]["path"].str();
            std::string key = lower(path);
            if (key.size() >= 4 && key.substr(key.size() - 4) == ".lua") out.add(path);
        }
    }
    return out;
}
Vfs::Vfs(const std::string &game, const std::string &mod, const std::string &spec, const J &input)
    : install(game), mods(mod), manifest(jsonFile(spec + (input["m2"].boolean() ? "/m2-hud-assets.json" : "/m1-main-menu-assets.json"))), reads(J::array()),
      profile(input), selections(J::array()), unresolvedIncludes(J::array()) {
    size_t slash = mods.find_last_of("/\\");
    user = slash == std::string::npos ? "" : mods.substr(0, slash);
    for (size_t i = 0; i < manifest["files"].a.size(); ++i) {
        const J &f = manifest["files"][i];
        candidates[basename(f["path"].str())].push_back(f);
    }
    if (profile.type != J::Null) configureMounts(profile);
}
void Vfs::configureMounts(const J &input) {
    resolved.clear();
    profile = selectClientMods(input);
    profile.o.erase("c4m_secondary_include_index");
    mounts = orderMounts(eligibleMounts(profile["mounts_in_registration_order"], profile));
    for (size_t i = 0; i < mounts.a.size(); ++i) {
        J &mount = mounts[i];
        if (mount.has("qualified_import_rows")) {
            J index = importIndex(mount["qualified_import_rows"]);
            mount["entries"] = index["ordered_entries"];
            mount["qualified_include_order"] = bucketLuaEntries(mount["entries"]);
            if (mount["name"].str() == "Modding") profile["c4m_secondary_include_index"] = mount["qualified_include_order"];
        }
        if (mount.has("qualified_common_index")) {
            require(mount.has("active") && mount.has("override") && mount.has("ui_priority"), "qualified Common eligibility/rank required");
            mount["entries"] = commonPackageIndex(mount["qualified_common_index"]);
        }
    }
    rootEntries = profile["root_entries"];
    refreshIncludes();
}
void Vfs::refreshIncludes() {
    includeList.clear();
    unresolvedIncludes = J::array();
    J paths;
    if (profile.has("c4j_vfs")) {
        J luaMounts = orderMounts(profile["c4j_vfs"]["lua_mounts"]);
        for (size_t i = 0; i < luaMounts.a.size(); ++i) {
            if (luaMounts[i]["name"].str() == "Modding" && profile.has("c4m_secondary_include_index"))
                luaMounts[i]["qualified_include_order"] = profile["c4m_secondary_include_index"];
            else luaMounts[i]["qualified_include_order"] = bucketLuaEntries(luaMounts[i]["entries"]);
        }
        paths = enumerateLua(luaMounts, bucketLuaEntries(profile["c4j_vfs"]["root_lua"]));
    } else paths = enumerateLua(mounts, rootEntries);
    for (size_t i = 0; i < profile["c4m_secondary_include_index"].a.size(); ++i) paths.add(profile["c4m_secondary_include_index"][i]);
    for (size_t i = 0; i < paths.a.size(); ++i) includeList.push_back(paths[i].str());
    if (profile["m2"].boolean()) unresolvedIncludes = profile["source_conflicts"];
}
J Vfs::mountReport() const {
    J r = J::object();
    r["profile"] = profile;
    r["ordered_mounts"] = mounts;
    r["selected_ui_set"] = profile["selected_ui_set"];
    r["current_platform"] = profile["current_platform"];
    r["root_entries"] = rootEntries;
    r["include_file_list"] = J::array();
    for (size_t i = 0; i < includeList.size(); ++i) r["include_file_list"].add(includeList[i]);
    r["selections"] = selections;
    r["reads"] = reads;
    r["reference_acceptance"] = "NOT VERIFIED: MEASURE-C2B-LOAD";
    return r;
}
Vfs::~Vfs() {
    for (std::map<std::string, Fpk *>::iterator i = packages.begin(); i != packages.end(); ++i)
        delete i->second;
    for (std::map<std::string, Texture *>::iterator i = images.begin(); i != images.end(); ++i)
        delete i->second;
    for (std::map<std::string, Font *>::iterator i = fonts.begin(); i != fonts.end(); ++i)
        delete i->second;
}
std::string Vfs::physical(const std::string &p) const {
    require(p.find("..") == std::string::npos, "VFS parent path forbidden");
    if (p.substr(0, 5) == "game/")
        return install + "/" + p.substr(5);
    if (p.substr(0, 5) == "mods/")
        return mods + "/" + p.substr(5);
    if (p.substr(0, 5) == "user/")
        return user + "/" + p.substr(5);
    throw std::runtime_error("VFS unknown root " + p);
}
Bytes Vfs::read(const std::string &path) {
    std::string name = basename(path);
    size_t dot = name.find_last_of('.');
    std::string ext = dot == std::string::npos ? "" : name.substr(dot);
    require(ext == ".xml" || ext == ".lua" || ext == ".ggxml" || ext == ".dds" || ext == ".db" ||
                ext == ".sql" || ext == ".fic" || ext == ".fpk" || ext == ".civ5pkg" ||
                ext == ".modinfo" || ext == ".civ5map",
            "VFS refuses non-data input " + path);
    Bytes data;
    size_t sep = path.find("::");
    if (sep != std::string::npos) {
        std::string pkg = path.substr(0, sep);
        Fpk *&p = packages[pkg];
        if (!p)
            p = new Fpk(physical(pkg), true);  // C5w: mapped, not copied into private memory
        data = p->extract(path.substr(sep + 2));
    } else
        data = readFile(physical(path));
    std::string digest = hash(data);
    if (profile["source_hashes"].has(path))
        require(profile["source_hashes"][path].str() == digest, "M2 source identity changed: " + path);
    const std::vector<J> &expected = candidates[name];
    for (size_t i = 0; i < expected.size(); ++i)
        if (expected[i]["path"].str() == path)
            require(expected[i]["sha256"].str() == digest && expected[i]["bytes"].num() == data.size(),
                    "C2 source identity changed: " + path);
    if (recorded.insert(path).second) {
        J r = J::object();
        r["path"] = path;
        r["bytes"] = (double)data.size();
        r["sha256"] = digest;
        r["selection"] = "C2-LOAD supplied eligible mounts; owner-session winner NOT VERIFIED";
        reads.add(r);
    }
    return data;
}
std::string Vfs::resolve(const std::string &request) {
    if (profile["m2"].boolean() && request.size() >= 3 && request[1] == ':') {
        if (profile.has("c4j_vfs") && resolveMounted(mounts, rootEntries, request).type != J::Null)
            return resolve(basename(request));
        std::string normalized = lower(request); std::replace(normalized.begin(), normalized.end(), '\\', '/');
        std::string cache = "absolute:" + normalized;
        if (resolved.count(cache)) return resolved[cache];
        std::string found;
        const J &sources = profile["source_hashes"];
        for (auto i = sources.o.begin(); i != sources.o.end(); ++i) {
            if (i->first.find("::") != std::string::npos) continue;
            std::string candidate = lower(physical(i->first)); std::replace(candidate.begin(), candidate.end(), '\\', '/');
            if (candidate != normalized) continue;
            require(found.empty(), "CL-C4G-MOD-REGISTRY: ambiguous physical source identity"); found = i->first;
        }
        require(!found.empty(), "CL-C4G-MOD-REGISTRY: evaluated path outside the declared source envelope: " + request);
        J selected = J::object(); selected["request"] = request; selected["path"] = found;
        selected["sha256"] = hash(read(found)); selected["selection"] = "C4-LOAD-05 exact evaluated source; no basename winner selected";
        selections.add(selected); resolved[cache] = found; return found;
    }
    if (profile.type != J::Null) {
        std::string key = basename(request);
        for (size_t i = 0; i < profile["source_conflicts"].a.size(); ++i)
            require(profile["source_conflicts"][i]["key"].str() != key, "UNKNOWN M2 import winner: " + request);
        if (resolved.count(key)) return resolved[key];
        J selected = resolveMounted(mounts, rootEntries, request);
        require(selected.type != J::Null, "asset absent from eligible mounts: " + request);
        selected["request"] = request;
        std::string path = selected["path"].str();
        selected["sha256"] = hash(read(path));
        selections.add(selected);
        resolved[key] = path;
        return path;
    }
    const std::vector<J> &c = candidates[basename(request)];
    require(!c.empty(), "asset absent from M1 manifest: " + request);
    for (size_t i = 1; i < c.size(); ++i)
        require(c[i]["sha256"].str() == c[0]["sha256"].str(), "UNKNOWN mount winner; supply --profile: " + request);
    return c[0]["path"].str();
}
std::string Vfs::includeSource(const std::string &path) {
    if (profile.has("c4j_vfs")) {
        bool indexed = false;
        const J &roots = profile["c4j_vfs"]["indexed_roots"];
        for (size_t i = 0; i < roots.a.size(); ++i) {
            std::string prefix = roots[i].str() + "/";
            if (path.substr(0, prefix.size()) == prefix) indexed = true;
        }
        bool exists = GetFileAttributesW(wide(physical(path)).c_str()) != INVALID_FILE_ATTRIBUTES;
        J hit = resolveMounted(mounts, rootEntries, path);
        return openedSource(path, indexed, exists, hit["path"].str());
    }
    return path;
}
Texture &Vfs::texture(const std::string &request) {
    std::string p = resolve(request);
    Texture *&t = images[p];
    if (!t) {
        Texture a = decodeDds(read(p));
        a.header["paired"] = false;
        if (a.tile) {
            size_t dot = request.find_last_of('.');
            require(dot != std::string::npos, "tiled texture extension missing");
            std::string indexName = request.substr(0, dot) + "-index" + request.substr(dot);
            a.header["companion_request"] = indexName;
            bool known = profile.type != J::Null ? resolveMounted(mounts, rootEntries, indexName).type != J::Null
                                                : !candidates[basename(indexName)].empty();
            if (known) {
                // A companion has its own VFS winner. Identity failures remain fatal;
                // only a failed companion descriptor falls back to the decoded base.
                std::string indexPath = resolve(indexName);
                Bytes bytes = read(indexPath);
                a.header["companion_source"] = indexPath;
                try {
                    Texture result = reconstruct(a, decodeDds(bytes));
                    result.tile = a.tile; result.header = a.header; result.header["paired"] = true;
                    a = result;
                } catch (const std::runtime_error &e) {
                    a.header["companion_failure"] = e.what();
                }
            }
        }
        t = new Texture(a);
    }
    return *t;
}
Font &Vfs::font(const std::string &name) {
    std::string p = resolve(name + ".ggxml");
    Font *&f = fonts[p];
    if (!f)
        f = new Font(read(p));
    return *f;
}
Xml Vfs::xml(const std::string &path) {
    Bytes b = read(path);
    return parseXml(std::string(b.begin(), b.end()));
}
const J *Vfs::context(const std::string &instance) const {
    const J &list = manifest["startup_postorder_conditional"];
    for (size_t i = 0; i < list.a.size(); ++i)
        if (list[i]["instance_path"].str() == instance)
            return &list[i];
    return NULL;
}
void assetSelfTest() {
    require(basename("game/Resource/DX9/UI.fpk::Folder/TopFrame.DDS") == "topframe.dds", "packed entry lookup key");
    require(resolveMounted(J::array(), parseJson("[\"game/UI.fpk::Logo.dds\"]"), "Art/LOGO.dds")["path"].str()
            == "game/UI.fpk::Logo.dds", "packed basename resolves through mount index");
    J mounts = parseJson("[{\"name\":\"high\",\"ui_priority\":251,\"entries\":[\"h/A.lua\"]},"
                         "{\"name\":\"low\",\"ui_priority\":250,\"entries\":[\"l/A.lua\"]}]");
    J roots = parseJson("[\"root/A.lua\"]");
    J ordered = orderMounts(mounts);
    require(resolveMounted(ordered, roots, "dir/a.LUA")["mount"].str() == "high", "mount priority");
    require(enumerateLua(ordered, roots).dump() == "[\"h/A.lua\",\"l/A.lua\",\"root/A.lua\"]",
            "include reverse mounts without dedup");
    ordered[1]["override"] = false;
    require(resolveMounted(ordered, roots, "A.lua")["mount"].str() == "low", "fallback cannot mask override");
    ordered[0]["override"] = false;
    require(resolveMounted(ordered, roots, "A.lua")["mount"].str() == "Assets", "root before fallback");
    require(parseXml("<Grid Offset='38,54' Offset='14,0'/>").get("Offset") == "38,54",
            "duplicate XML first wins");
    require(parseJson("{\"x\":[true,1,\"\\u0041\"]}")["x"][2].str() == "A", "JSON parser");
    bool rejected = false;
    try {
        parseJson("{\"x\":1,\"x\":2}");
    } catch (...) {
        rejected = true;
    }
    require(rejected, "duplicate JSON rejected");
    rejected = false;
    try {
        Fpk bad(Bytes(14));
    } catch (...) {
        rejected = true;
    }
    require(rejected, "bad FPK rejected");
    rejected = false;
    try {
        decodeDds(Bytes(128));
    } catch (...) {
        rejected = true;
    }
    require(rejected, "bad DDS rejected");
    require(hash(Bytes()) == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "SHA256 empty");
    for (unsigned kind = 1; kind <= 5; kind += 2) {
        Bytes d(128 + (kind == 1 ? 8 : 16), 0);
        memcpy(&d[0], "DDS ", 4);
        d[4] = 124;
        d[12] = d[16] = 4;
        d[76] = 32;
        d[80] = 4;
        memcpy(&d[84], "DXT1", 4);
        d[87] = Byte('0' + kind);
        size_t color = kind == 1 ? 128 : 136;
        d[color + 1] = 248;
        if (kind == 3)
            for (size_t i = 128; i < 136; ++i)
                d[i] = 255;
        if (kind == 5)
            d[128] = 255;
        Texture decoded = decodeDds(d);
        require(decoded.rgba.size() == 64 && decoded.rgba[0] == 255 && decoded.rgba[1] == 0 &&
                    decoded.rgba[2] == 0 && decoded.rgba[3] == 255,
                "DXT synthetic red block");
        d.resize(128);
        bool shortRejected = false;
        try {
            decodeDds(d);
        } catch (...) {
            shortRejected = true;
        }
        require(shortRejected, "truncated DXT block rejected");
    }
    std::string metric =
        "<glyphgen><textures width='8' height='8'/><glyphs ascent='11' descent='2'><glyph ch='32' "
        "b='3'/><glyph ch='65' a='1' b='4' c='2' width='4' height='5'/></glyphs></glyphgen>";
    Font f(Bytes(metric.begin(), metric.end()));
    require(f.baseline() == 9 && f.glyph(65).advance() == 7 && f.glyph(9731).ch == 32,
            "ggxml defaults and fallback");
}
} // namespace c3
namespace c3 {
static double textureBytes(const Texture &t) {
    double b = (double)t.raw.capacity() + (double)t.rgba.capacity();
    for (size_t i = 0; i < t.rgbaMips.size(); ++i) b += (double)t.rgbaMips[i].capacity();
    return b;
}
J Vfs::memoryStats() const {
    double fpk = 0, decoded = 0;
    for (std::map<std::string, Fpk *>::const_iterator i = packages.begin(); i != packages.end(); ++i) if (i->second) fpk += (double)i->second->data.capacity();  // mapped packages: 0 private bytes
    for (std::map<std::string, Texture *>::const_iterator i = images.begin(); i != images.end(); ++i) if (i->second) decoded += textureBytes(*i->second);
    J row = J::object(); row["fpk_files"] = (double)packages.size(); row["fpk_mb"] = std::floor(fpk / 104857.6) / 10;
    row["images"] = (double)images.size(); row["images_mb"] = std::floor(decoded / 104857.6) / 10;
    return row;
}
double svArtTextureBytes(const std::map<std::string, std::vector<Texture> > &textures) {
    double b = 0;
    for (std::map<std::string, std::vector<Texture> >::const_iterator i = textures.begin(); i != textures.end(); ++i)
        for (size_t k = 0; k < i->second.size(); ++k) b += textureBytes(i->second[k]);
    return b;
}
}
