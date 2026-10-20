#pragma once
#include "common.h"
namespace c3 {
struct Entry {
    std::string name;
    unsigned offset, size, low, high, table;
};
struct Fpk {
    Bytes data;
    std::vector<Entry> entries;
    size_t tableEnd;
    // C5w: the VFS maps packages read-only (file-backed pages, not private commit); data stays empty then.
    const Byte *base;
    size_t length;
    void *mapping;
    explicit Fpk(const std::string &path, bool mapped = false);
    explicit Fpk(const Bytes &bytes);
    ~Fpk();
    Fpk(const Fpk &) = delete;
    Fpk &operator=(const Fpk &) = delete;
    void parse();
    Bytes extract(const std::string &name) const;
};
struct Texture {
    unsigned w, h, tile, bpp;
    std::string format;
    Bytes raw, rgba;
    std::vector<Bytes> rgbaMips; // Optional lower levels, loaded only for regular progress resources.
    J header;
    Texture() : w(0), h(0), tile(0), bpp(0) {}
};
Texture decodeDds(const Bytes &bytes, bool pixels = true);
J bc1Reference(const Bytes &block);
Texture reconstruct(const Texture &atlas, const Texture &index, bool zeroTransparent = false);
struct Glyph {
    int ch, u, v, w, h, a, b, c, ox, oy;
    int advance() const { return a + b + c; }
};
struct Font {
    Xml xml;
    int w, h, ascent, descent, ascadj, spacing, declared;
    std::map<unsigned, Glyph> glyphs;
    std::map<std::string, std::string> textures;
    std::map<std::string, std::vector<Xml>> layers;
    std::vector<std::string> styleNames;
    explicit Font(const Bytes &bytes);
    const Glyph &glyph(unsigned ch) const;
    int baseline() const { return ascent - ascadj; }
    int lineStep() const { return int((ascent + descent) * 1.2); }
};
class Vfs {
    std::map<std::string, Fpk *> packages;
    std::map<std::string, Texture *> images;
    std::map<std::string, Font *> fonts;
    std::map<std::string, std::vector<J>> candidates;
    std::set<std::string> recorded;
    std::map<std::string, std::string> resolved;

  public:
    std::string install, mods, user;
    J manifest, reads, profile, mounts, rootEntries, selections;
    std::vector<std::string> includeList;
    J unresolvedIncludes;
    Vfs(const std::string &game, const std::string &mod, const std::string &spec, const J &profile = J());
    ~Vfs();
    std::string physical(const std::string &path) const;
    Bytes read(const std::string &path);
    std::string resolve(const std::string &request);
    std::string includeSource(const std::string &path);
    void refreshIncludes();
    void configureMounts(const J &state);
    J mountReport() const;
    Texture &texture(const std::string &request);
    Texture &progressTexture(const std::string &request);
    Font &font(const std::string &name);
    Xml xml(const std::string &path);
    const J *context(const std::string &instance) const;
    J memoryStats() const; // C5w: whole FPK files and decoded textures kept (MB)
};
J orderMounts(const J &registered);
int namedStyleIndex(const std::vector<std::string> &names, const std::string &requested);
J importIndex(const J &rows);
J commonPackageIndex(const J &input);
unsigned luaIndexBucket(const std::string &path);
J bucketLuaEntries(const J &entries);
J modActionOrder(const J &original, const J &closures);
std::string openedSource(const std::string &matched, bool indexed, bool physicalExists, const std::string &winner);
bool eligibleSkin(const J &attributes, const std::string &selectedSet, const std::string &platform,
                  const J &criteria = J());
J eligibleMounts(const J &registered, const J &profile);
J resolveMounted(const J &mounts, const J &root, const std::string &request);
J enumerateLua(const J &mounts, const J &root);
void assetSelfTest();
J clientModExclusions();
bool clientModExcluded(const J &profile, const J &id, const J &version);
J selectClientMods(const J &profile);
void clientModSelectionSelfTest();
} // namespace c3
