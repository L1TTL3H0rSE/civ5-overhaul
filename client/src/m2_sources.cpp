#include "ui.h"
namespace c3 {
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
    int skipped = 0;
    for (size_t i = 0; i < rows.a.size(); ++i) {
        const J &row = rows[i];
        require(row.has("exists") && row["evaluated_path"].type == J::String, "qualified evaluated row required");
        if (!row["exists"].boolean()) { ++skipped; continue; }
        out["index_by_normalized_basename"][basename(row["evaluated_path"].str())] = row["evaluated_path"];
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
        // shortcut: C4-SOURCES supplies the UI subtree; other native exclusion patterns still need a contract.
        require(key.substr(0, 3) == "ui/", "UNKNOWN native Common speech/scenario exclusion outside supplied UI subtree");
        out.add(in.has("package_root") ? in["package_root"].str() + "/" + path : path);
    }
    return out;
}
} // namespace c3
