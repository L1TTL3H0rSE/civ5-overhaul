#include "database.h"
namespace c3 {
void requireOutputPath(const std::string &path) {
    wchar_t absolute[32768], root[32768];
    require(GetFullPathNameW(wide(path).c_str(), 32768, absolute, NULL) > 0 &&
            GetFullPathNameW(L"client/out", 32768, root, NULL) > 0, "output path resolution failed");
    std::wstring base(root), full(absolute);
    require(full.size() > base.size() + 1 && _wcsnicmp(full.c_str(), (base + L"\\").c_str(), base.size() + 1) == 0,
            "writable database must be a COPY beneath client/out");
    for (size_t i = 3; i <= full.size(); ++i)
        if (i == full.size() || full[i] == L'\\') {
            DWORD attrs = GetFileAttributesW(full.substr(0, i).c_str());
            require(attrs == INVALID_FILE_ATTRIBUTES || !(attrs & FILE_ATTRIBUTE_REPARSE_POINT),
                    "writable database cannot traverse a reparse point");
        }
}
Database::Database(const std::string &path, bool write, bool create) : library(NULL), db(NULL) {
    if (write || create) requireOutputPath(path);
    wchar_t system[MAX_PATH];
    GetSystemDirectoryW(system, MAX_PATH);
    library = LoadLibraryW((std::wstring(system) + L"\\winsqlite3.dll").c_str());
    require(library != NULL, "system SQLite unavailable");
    typedef int(__cdecl *Open)(const char *, void **, int, const char *);
    Open open = (Open)GetProcAddress(library, "sqlite3_open_v2");
    int rc = open ? open(path.c_str(), &db, (write ? 2 : 1) | (create ? 4 : 0), NULL) : -1;
    if (rc != 0) {
        if (db) ((int(__cdecl *)(void *))GetProcAddress(library, "sqlite3_close"))(db);
        FreeLibrary(library);
        throw std::runtime_error("SQLite open failed: " + path + " rc=" + J(rc).dump());
    }
}
Database::~Database() {
    ((int(__cdecl *)(void *))GetProcAddress(library, "sqlite3_close"))(db);
    FreeLibrary(library);
}
J Database::query(const std::string &sql, const J &args) {
    typedef int(__cdecl *Prepare)(void *, const char *, int, void **, const char **);
    typedef int(__cdecl *Step)(void *);
    typedef int(__cdecl *ColumnInt)(void *, int);
    typedef double(__cdecl *ColumnNumber)(void *, int);
    typedef const char *(__cdecl *ColumnText)(void *, int);
    typedef int(__cdecl *BindNull)(void *, int);
    typedef int(__cdecl *BindNumber)(void *, int, double);
    typedef int(__cdecl *BindText)(void *, int, const char *, int, void(__cdecl *)(void *));
    Prepare prepare = (Prepare)GetProcAddress(library, "sqlite3_prepare_v2");
    Step step = (Step)GetProcAddress(library, "sqlite3_step"), finish = (Step)GetProcAddress(library, "sqlite3_finalize"),
         count = (Step)GetProcAddress(library, "sqlite3_column_count");
    ColumnInt type = (ColumnInt)GetProcAddress(library, "sqlite3_column_type");
    ColumnNumber number = (ColumnNumber)GetProcAddress(library, "sqlite3_column_double");
    ColumnText text = (ColumnText)GetProcAddress(library, "sqlite3_column_text"),
               name = (ColumnText)GetProcAddress(library, "sqlite3_column_name");
    BindNull nil = (BindNull)GetProcAddress(library, "sqlite3_bind_null");
    BindNumber numeric = (BindNumber)GetProcAddress(library, "sqlite3_bind_double");
    BindText string = (BindText)GetProcAddress(library, "sqlite3_bind_text");
    void *statement = NULL;
    int rc = prepare(db, sql.c_str(), -1, &statement, NULL);
    require(rc == 0, "SQLite prepare failed rc=" + J(rc).dump());
    try {
        for (size_t i = 0; i < args.a.size(); ++i) {
            const J &a = args[i];
            require(a.type <= J::String, "unsupported database value");
            rc = a.type == J::Null ? nil(statement, (int)i + 1)
                 : a.type == J::String ? string(statement, (int)i + 1, a.s.data(), (int)a.s.size(), NULL)
                 : numeric(statement, (int)i + 1, a.n);
            require(rc == 0, "SQLite bind failed");
        }
        J rows = J::array();
        while ((rc = step(statement)) == 100) {
            J row = J::object();
            for (int c = 0; c < count(statement); ++c) {
                int t = type(statement, c);
                require(t != 4, "unsupported database blob value");
                row[name(statement, c)] = t == 5 ? J() : t == 3 ? J(text(statement, c)) : J(number(statement, c));
            }
            rows.add(row);
        }
        require(rc == 101, "SQLite execution failed rc=" + J(rc).dump());
        finish(statement);
        return rows;
    } catch (...) { finish(statement); throw; }
}
}
