#pragma once
#include "assets.h"
#include <float.h>
#include <memory>
namespace s1 {
using namespace c3;
void bounds(size_t at, size_t count, size_t length, const char *what);
unsigned crc32(const Bytes &bytes, size_t start = 0);
void append32(Bytes &bytes, unsigned value);
J array3(double x, double y, double z);
struct Inputs {
    std::string install;
    J manifest, verified;
    size_t ioBytes, hashedPayloadBytes;
    std::map<std::string, Bytes> payloads;
    Inputs(const std::string &game, bool sceneOnly, bool containers = false);
    const Bytes &get(const std::string &path) const;
    std::string named(const std::string &basename, const std::string &container = "") const;
};
struct Ref {
    unsigned section, offset;
    Ref(unsigned s = ~0u, unsigned p = 0) : section(s), offset(p) {}
    bool valid() const { return section != ~0u; }
    bool operator<(const Ref &v) const {
        return section < v.section || (section == v.section && offset < v.offset);
    }
    Ref add(unsigned n) const {
        require(n <= ~0u - offset, "reference overflow");
        return Ref(section, offset + n);
    }
};
struct Section {
    unsigned mode, stop1, stop2;
    Bytes bytes, fixupBytes;
    std::map<unsigned, Ref> fixups;
};
struct Member {
    unsigned kind, count, size;
    std::string name;
    Ref child;
};
struct Gr2 {
    unsigned version, fileSize, crc, tag, marker;
    Ref rootType, rootRef;
    std::vector<Section> sections;
    std::map<unsigned, std::string> dictionary;
    std::map<Ref, std::vector<Member>> types;
    std::set<Ref> sizing;
    std::map<std::pair<Ref, Ref>, J> objects;
    std::set<std::pair<Ref, Ref>> traversing;
    Gr2(const Bytes &bytes, const std::map<unsigned, std::string> &dict = std::map<unsigned, std::string>());
    const Bytes &section(Ref r) const;
    unsigned word(Ref r) const;
    Ref pointer(Ref r) const;
    std::string string(Ref r) const;
    const std::vector<Member> &type(Ref r);
    unsigned size(Ref r);
    J object(Ref type, Ref data, unsigned depth = 0);
    J value(unsigned kind, Ref child, Ref data, unsigned depth);
    J root();
    J path(const std::string &path);
    Ref location(const J &obj) const;
    Ref descriptor(const J &obj) const;
    Bytes rawArray(const J &array, unsigned width = 0);
    J dictionaryReport();
};
} // namespace s1
