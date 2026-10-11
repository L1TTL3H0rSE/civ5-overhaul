#include "data.h"
namespace s1 {
void bounds(size_t at, size_t count, size_t length, const char *what) {
    require(at <= length && count <= length - at, what);
}
void append32(Bytes &b, unsigned v) {
    for (int i = 0; i < 4; ++i)
        b.push_back(Byte(v >> (i * 8)));
}
J array3(double x, double y, double z) {
    J a = numbers(x, y);
    a.add(z);
    return a;
}
unsigned crc32(const Bytes &b, size_t start) {
    require(start <= b.size(), "CRC extent");
    unsigned c = ~0u;
    for (size_t i = start; i < b.size(); ++i) {
        c ^= b[i];
        for (int bit = 0; bit < 8; ++bit)
            c = (c >> 1) ^ (0xedb88320u & (0u - (c & 1)));
    }
    return ~c;
}
Inputs::Inputs(const std::string &game, bool sceneOnly, bool containers) : install(game), ioBytes(0), hashedPayloadBytes(0) {
    manifest = jsonFile("client/spec/3d/assets.json");
    verified = J::array();
    std::map<std::string, Fpk *> packages;
    try {
        for (size_t i = 0; i < manifest["containers"].a.size(); ++i) {
            const J &item = manifest["containers"][i];
            std::string name = item["path"].str();
            require(name.substr(0, 5) == "game/" && name.find("..") == std::string::npos,
                    "manifest container path");
            packages[name] = new Fpk(install + "/" + name.substr(5));
            ioBytes += packages[name]->data.size();
            if (containers) {
                require(packages[name]->data.size() == item["bytes"].num() &&
                            hash(packages[name]->data) == item["sha256"].str(),
                        "container hash " + name);
                verified.add(item);
            }
        }
        for (size_t i = 0; i < manifest["files"].a.size(); ++i) {
            const J &item = manifest["files"][i];
            if (sceneOnly && !item["scene"].boolean())
                continue;
            std::string name = item["path"].str();
            require(name.substr(0, 5) == "game/" && name.find("..") == std::string::npos, "manifest path");
            Bytes b;
            if (item.has("container")) {
                require(packages.count(item["container"].str()) != 0, "unlisted container");
                b = packages[item["container"].str()]->extract(item["entry"].str());
            } else {
                b = readFile(install + "/" + name.substr(5));
                ioBytes += b.size();
            }
            require(b.size() == item["bytes"].num() && hash(b) == item["sha256"].str(),
                        "payload hash " + name);
            hashedPayloadBytes += b.size();
            payloads[name].swap(b);
            verified.add(item);
        }
    } catch (...) {
        for (std::map<std::string, Fpk *>::iterator i = packages.begin(); i != packages.end(); ++i)
            delete i->second;
        throw;
    }
    for (std::map<std::string, Fpk *>::iterator i = packages.begin(); i != packages.end(); ++i)
        delete i->second;
}
const Bytes &Inputs::get(const std::string &path) const {
    std::map<std::string, Bytes>::const_iterator i = payloads.find(path);
    require(i != payloads.end(), "unloaded manifest asset " + path);
    return i->second;
}
std::string Inputs::named(const std::string &name, const std::string &container) const {
    std::string found;
    for (size_t i = 0; i < manifest["files"].a.size(); ++i) {
        const J &v = manifest["files"][i];
        if (basename(v["path"].str()) == lower(name) &&
            (container.empty() || v["container"].str() == container)) {
            require(found.empty(), "ambiguous manifest basename " + name);
            found = v["path"].str();
        }
    }
    require(!found.empty(), "missing manifested basename " + name);
    return found;
}
} // namespace s1
