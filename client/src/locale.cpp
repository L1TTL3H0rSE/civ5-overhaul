#include "ui.h"
namespace c3 {
void Locale::load(Vfs &vfs) {
    if (loaded)
        return;
    std::string path = "user/cache/Localization-Merged.db";
    Bytes identity = vfs.read(path);
    require(identity.size() > 16 && memcmp(&identity[0], "SQLite format 3", 15) == 0,
            "localization SQLite header");
    wchar_t sys[MAX_PATH];
    GetSystemDirectoryW(sys, MAX_PATH);
    HMODULE dll = LoadLibraryW((std::wstring(sys) + L"\\winsqlite3.dll").c_str());
    require(dll != NULL, "system SQLite unavailable");
    typedef int(__cdecl * Open)(const char *, void **, int, const char *);
    typedef int(__cdecl * Prepare)(void *, const char *, int, void **, const char **);
    typedef int(__cdecl * Step)(void *);
    typedef const unsigned char *(__cdecl * Text)(void *, int);
    typedef int(__cdecl * Finish)(void *);
    Open open = (Open)GetProcAddress(dll, "sqlite3_open_v2");
    Prepare prepare = (Prepare)GetProcAddress(dll, "sqlite3_prepare_v2");
    Step step = (Step)GetProcAddress(dll, "sqlite3_step");
    Text text = (Text)GetProcAddress(dll, "sqlite3_column_text");
    Finish finalize = (Finish)GetProcAddress(dll, "sqlite3_finalize"),
           close = (Finish)GetProcAddress(dll, "sqlite3_close");
    require(open && prepare && step && text && finalize && close, "system SQLite exports");
    void *db = NULL, *query = NULL;
    int rc = open(vfs.physical(path).c_str(), &db, 1, NULL);
    require(rc == 0, "localization readonly open");
    rc = prepare(db, "SELECT Tag, Text FROM Language_en_US", -1, &query, NULL);
    if (rc != 0)
        rc = prepare(db, "SELECT Tag, Text FROM LocalizedText", -1, &query, NULL);
    if (rc != 0) {
        close(db);
        FreeLibrary(dll);
        throw std::runtime_error("localization schema unavailable");
    }
    while ((rc = step(query)) == 100) {
        const unsigned char *key = text(query, 0), *value = text(query, 1);
        if (key && value)
            rows[(const char *)key] = (const char *)value;
    }
    finalize(query);
    close(db);
    FreeLibrary(dll);
    require(rc == 101, "localization query failed");
    loaded = true;
}
static std::string argString(const J &arg) {
    if (arg.type == J::String)
        return arg.s;
    if (arg.type == J::Number || arg.type == J::Bool)
        return arg.dump();
    throw std::runtime_error("Lua argument error");
}
std::string Locale::lookup(const std::string &key, const J &args) const {
    for (size_t i = 0; i < args.a.size(); ++i)
        argString(args[i]);
    std::map<std::string, std::string>::const_iterator row = rows.find(key);
    require(row != rows.end() || key.substr(0, 8) != "TXT_KEY_", "UNKNOWN missing localization key " + key);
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
        require(index > 0 && size_t(index) <= args.a.size(), "localization argument missing");
        const J &arg = args[size_t(index) - 1];
        std::string value = argString(arg);
        size_t colon = spec.find(':');
        if (colon != std::string::npos) {
            std::string mode = spec.substr(colon + 1);
            if (mode == "number") {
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
