#include "ui.h"
namespace c3 {
std::string openedSource(const std::string &matched, bool indexed, bool physicalExists, const std::string &winner) {
    if ((indexed || !physicalExists) && !winner.empty()) return winner;
    require(physicalExists, "VFS and physical source unavailable: " + matched); return matched;
}
unsigned luaIndexBucket(const std::string &path) {
    std::string key = basename(path); unsigned crc = ~0u;
    for (size_t i = 0; i < key.size(); ++i) {
        require((unsigned char)key[i] < 128, "MEASURE-C4J-VFS-EDGE: ASCII index keys required");
        crc ^= (unsigned char)key[i];
        for (int bit = 0; bit < 8; ++bit) crc = (crc >> 1) ^ ((crc & 1) ? 0xedb88320u : 0);
    }
    return (crc * 127u) % 16383u;
}
J bucketLuaEntries(const J &entries) {
    J result = J::array();
    for (size_t i = 0; i < entries.a.size(); ++i) {
        std::string path = entries[i].type == J::String ? entries[i].str() : entries[i]["path"].str();
        std::string key = basename(path); if (key.size() >= 4 && key.substr(key.size()-4) == ".lua") result.add(path);
    }
    std::stable_sort(result.a.begin(), result.a.end(), [](const J &a, const J &b) { return luaIndexBucket(a.str()) < luaIndexBucket(b.str()); });
    return result;
}
J modActionOrder(const J &original, const J &closures) {
    J result = J::array(); std::map<std::string, int> counts; std::set<std::string> appended;
    for (size_t i = 0; i < original.a.size(); ++i) {
        std::string id = original[i].str(); require(closures[id].type == J::Array, "qualified finite dependency closure required");
        counts[id] = (int)closures[id].a.size();
        if (!counts[id]) { result.add(id); appended.insert(id); }
    }
    for (size_t i = 0; i < original.a.size(); ++i) for (size_t j = 0; j < closures[original[i].str()].a.size(); ++j) {
        std::string id = closures[original[i].str()][j].str(); require(counts.count(id), "dependency outside active query rows");
        if (--counts[id] == 0 && appended.insert(id).second) result.add(id);
    }
    for (size_t i = 0; i < original.a.size(); ++i) if (appended.insert(original[i].str()).second) result.add(original[i]);
    return result;
}
int namedStyleIndex(const std::vector<std::string> &names, const std::string &requested) {
    require(!names.empty(), "UNKNOWN font with no styles");
    for (size_t i = 0; i < names.size(); ++i) if (names[i] == requested) return (int)i;
    return 0;
}
Rect inlineGlyphQuad(const Glyph &g, int spacing, int mainBaseline, int iconBaseline, Vec pen) {
    return Rect(pen.x + g.a - spacing, pen.y + mainBaseline + iconBaseline - g.oy - spacing,
                g.w + 2*spacing, g.h + 2*spacing);
}
J importIndex(const J &rows) {
    J out = J::object(); out["index_by_normalized_basename"] = J::object();
    out["ordered_entries"] = J::array();
    int skipped = 0;
    for (size_t i = 0; i < rows.a.size(); ++i) {
        const J &row = rows[i];
        require(row.has("exists") && row["evaluated_path"].type == J::String, "qualified evaluated row required");
        if (!row["exists"].boolean()) { ++skipped; continue; }
        std::string key = basename(row["evaluated_path"].str());
        auto &entries = out["ordered_entries"].a;
        entries.erase(std::remove_if(entries.begin(), entries.end(), [&](const J &entry) { return basename(entry.str()) == key; }), entries.end());
        out["ordered_entries"].add(row["evaluated_path"]);
        out["index_by_normalized_basename"][key] = row["evaluated_path"];
    }
    out["missing_rows_skipped"] = skipped; out["later_rows_attempted"] = true;
    return out;
}
J commonPackageIndex(const J &in) {
    require(in["explicit_directories"].a.empty(), "UNKNOWN explicit Common directory mode");
    J out = J::array();
    for (size_t i = 0; i < in["package_relative_files"].a.size(); ++i) {
        std::string path = in["package_relative_files"][i].str(), key = lower(path);
        std::replace(key.begin(), key.end(), '\\', '/');
        require(!key.empty() && key[0] != '/' && key.find("..") == std::string::npos, "Common package-relative path required");
        bool excluded = false;
        for (size_t j = 0; j < in["other_mode_directories"].a.size(); ++j) {
            std::string prefix = lower(in["other_mode_directories"][j].str());
            std::replace(prefix.begin(), prefix.end(), '\\', '/');
            if (!prefix.empty() && prefix[prefix.size()-1] != '/') prefix += '/';
            excluded |= key.substr(0, prefix.size()) == prefix;
        }
        if (excluded) continue;
        if (in["c4j_common"].boolean() && (key.substr(0, 10) == "scenarios/" || key.find("/scenarios/") != std::string::npos ||
            key.substr(0, 7) == "speech/" || key.find("/speech/") != std::string::npos)) continue;
        // shortcut: C4-SOURCES supplies the UI subtree; other native exclusion patterns still need a contract.
        require(in["c4j_common"].boolean() || key.substr(0, 3) == "ui/", "UNKNOWN native Common speech/scenario exclusion outside supplied UI subtree");
        out.add(in.has("package_root") ? in["package_root"].str() + "/" + path : path);
    }
    return out;
}
} // namespace c3
