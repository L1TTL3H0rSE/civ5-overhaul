#include "ui.h"
#include "database.h"
namespace c3 {
void Locale::load(Vfs &vfs) {
    if (loaded)
        return;
    std::string path = "user/cache/Localization-Merged.db";
    const J &snapshot = vfs.profile["localization"];
    bool frozen = snapshot.type == J::Object;
    if (frozen) { path = snapshot["file"].str(); requireOutputPath(path); }
    Bytes identity = frozen ? readFile(path) : vfs.read(path);
    require(identity.size() > 16 && memcmp(&identity[0], "SQLite format 3", 15) == 0,
            "localization SQLite header");
    if (frozen) require(hash(identity) == snapshot["sha256"].str(), "localization snapshot hash mismatch");
    Database db(frozen ? path : vfs.physical(path));
    J values;
    try { values = db.query("SELECT Tag, Text FROM Language_en_US"); }
    catch (const std::exception &) {
        J args = J::array(); args.add(frozen ? snapshot["language"].str() : "en_US");
        values = db.query("SELECT Tag, Text FROM LocalizedText WHERE Language=?", args);
    }
    for (size_t i = 0; i < values.a.size(); ++i)
        if (values[i]["Tag"].type == J::String && values[i]["Text"].type == J::String)
            rows[values[i]["Tag"].str()] = values[i]["Text"].str();
    loaded = true;
}
static std::string argString(const J &arg) {
    if (arg.type == J::String)
        return arg.s;
    if (arg.type == J::Number || arg.type == J::Bool)
        return arg.dump();
    throw std::runtime_error("Lua argument error");
}
std::string Locale::lookup(const std::string &key, const J &args, int depth) const {
    if (!depth) diagnostic.clear();
    require(depth < 16, "UNKNOWN recursive localization expression");
    for (size_t i = 0; i < args.a.size(); ++i)
        argString(args[i]);
    std::map<std::string, std::string>::const_iterator row = rows.find(key);
    std::string format = row == rows.end() ? key : row->second, result;
    for (size_t p = 0; p < format.size();) {
        if (format[p] != '{') {
            result += format[p++];
            continue;
        }
        size_t end = format.find('}', p);
        require(end != std::string::npos, "UNKNOWN unclosed localization substitution");
        std::string spec = format.substr(p + 1, end - p - 1);
        size_t start = spec.size() && spec[0] == '@' ? 1 : 0;
        char *tail;
        long index = strtol(spec.c_str() + start, &tail, 10);
        size_t colon = spec.find(':');
        bool positional = tail != spec.c_str() + start && index > 0;
        if (positional && size_t(index) > args.a.size()) {
            diagnostic = "missing positional argument " + J((int)index).dump(); return "";
        }
        J arg = positional ? args[size_t(index) - 1] : J(lookup(spec.substr(0, colon), args, depth + 1));
        if (!diagnostic.empty()) return "";
        std::string value = argString(arg);
        if (colon != std::string::npos) {
            std::string mode = spec.substr(colon + 1);
            // C4-LOCALEBRIDGE-03 / C7-CASE-01 use the literal ": upper" spelling.
            size_t modeStart = mode.find_first_not_of(" \t\r\n");
            if (modeStart != std::string::npos) mode.erase(0, modeStart);
            if (mode == "upper") {
                for (size_t i = 0; i < value.size(); ++i) {
                    require((unsigned char)value[i] < 128, "UNKNOWN non-ASCII language case conversion");
                    value[i] = (char)toupper((unsigned char)value[i]);
                }
            } else if (mode == "number") {
                require(arg.type == J::Number && floor(arg.n) == arg.n,
                        "UNKNOWN noninteger localized number");
                size_t begin = !value.empty() && value[0] == '-' ? 1 : 0;
                for (int i = (int)value.size() - 3; i > (int)begin; i -= 3)
                    value.insert(i, ",");
            } else if (mode.find("plural") != std::string::npos) {
                std::string branch = arg.num() == 1 ? "1?" : "other?";
                size_t b = mode.find(branch);
                require(b != std::string::npos, "UNKNOWN plural form");
                b += branch.size();
                size_t e = mode.find(';', b);
                require(e != std::string::npos, "plural delimiter");
                value = mode.substr(b, e - b);
            } else
                throw std::runtime_error("UNKNOWN localization mode " + mode);
        }
        result += value;
        p = end + 1;
    }
    return result;
}
} // namespace c3
