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
Database::Database(const std::string &path, bool write, bool create, const J &engine) : library(NULL), db(NULL), modWrites(false) {
    if (write || create) requireOutputPath(path);
    wchar_t system[MAX_PATH];
    GetSystemDirectoryW(system, MAX_PATH);
    if (engine.type != J::Null) {
        require(engine["path"].type == J::String && engine["sha256"].type == J::String &&
                hash(readFile(engine["path"].str())) == engine["sha256"].str(), "qualified SQLite library identity mismatch");
        library = LoadLibraryW(wide(engine["path"].str()).c_str());
    } else library = LoadLibraryW((std::wstring(system) + L"\\winsqlite3.dll").c_str());
    require(library != NULL, "system SQLite unavailable");
    if (engine.type != J::Null) {
        typedef const char *(__cdecl *Version)();
        Version version = (Version)GetProcAddress(library, "sqlite3_libversion");
        if (!version || std::string(version()) != "3.7.17") { FreeLibrary(library); throw std::runtime_error("C4j requires SQLite 3.7.17"); }
        typedef int(__cdecl *Initialize)();
        Initialize initialize = (Initialize)GetProcAddress(library, "sqlite3_initialize");
        // The pinned reader is built with SQLITE_OMIT_AUTOINIT, including outside a loaded core.
        if (!initialize || initialize() != 0) { FreeLibrary(library); throw std::runtime_error("qualified SQLite initialization failed"); }
    }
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
Statement::Statement(Database &db, const std::string &sql) : database(db), statement(NULL), columns(J::object()) {
    size_t start = sql.find_first_not_of(" \t\r\n");
    std::string prefix = start == std::string::npos ? "" : lower(sql.substr(start));
    require(db.modWrites || prefix.find("select ") == 0 || prefix.find("select\n") == 0 || prefix.find("with ") == 0 ||
            prefix.find("pragma table_info(") == 0, "M1 read-only SQL: SELECT/WITH/table_info only");
    typedef int(__cdecl *Prepare)(void *, const char *, int, void **, const char **);
    const char *tail = NULL;
    int rc = ((Prepare)GetProcAddress(db.library, "sqlite3_prepare_v2"))(db.db, sql.c_str(), -1, &statement, &tail);
    try {
        require(rc == 0 && statement, "profile/schema error preparing SQL: " + sql);
        require(!tail || std::string(tail).find_first_not_of(" \t\r\n") == std::string::npos, "M1 SQL multiple statements forbidden");
        require(db.modWrites || ((int(__cdecl *)(void *))GetProcAddress(db.library, "sqlite3_stmt_readonly"))(statement) != 0,
                "M1 SQL writes forbidden");
        int count = ((int(__cdecl *)(void *))GetProcAddress(db.library, "sqlite3_column_count"))(statement);
        for (int i = 0; i < count; ++i) {
            const char *name = ((const char *(__cdecl *)(void *, int))GetProcAddress(db.library, "sqlite3_column_name"))(statement, i);
            columns[name] = true;
        }
    } catch (...) {
        if (statement) ((int(__cdecl *)(void *))GetProcAddress(db.library, "sqlite3_finalize"))(statement);
        throw;
    }
}
Statement::~Statement() {
    ((int(__cdecl *)(void *))GetProcAddress(database.library, "sqlite3_finalize"))(statement);
}
void Statement::reset() {
    require(((int(__cdecl *)(void *))GetProcAddress(database.library, "sqlite3_reset"))(statement) == 0, "SQLite reset failed");
}
void Statement::bind(const J &args) {
    reset();
    ((int(__cdecl *)(void *))GetProcAddress(database.library, "sqlite3_clear_bindings"))(statement);
    int count = ((int(__cdecl *)(void *))GetProcAddress(database.library, "sqlite3_bind_parameter_count"))(statement);
    require(args.a.size() == (size_t)count, "SQLite binding count mismatch");
    for (size_t i = 0; i < args.a.size(); ++i) {
        const J &a = args[i];
        require(a.type <= J::String, "Lua argument error: unsupported database binding type");
        int index = (int)i + 1, rc;
        if (a.type == J::Null)
            rc = ((int(__cdecl *)(void *, int))GetProcAddress(database.library, "sqlite3_bind_null"))(statement, index);
        else if (a.type == J::String)
            rc = ((int(__cdecl *)(void *, int, const char *, int, void(__cdecl *)(void *)))
                GetProcAddress(database.library, "sqlite3_bind_text"))(statement, index, a.s.data(), (int)a.s.size(), (void(__cdecl *)(void *))-1);
        else
            rc = ((int(__cdecl *)(void *, int, double))GetProcAddress(database.library, "sqlite3_bind_double"))(statement, index, a.n);
        require(rc == 0, "SQLite bind failed");
    }
}
bool Statement::next(J &row) {
    int rc = ((int(__cdecl *)(void *))GetProcAddress(database.library, "sqlite3_step"))(statement);
    if (rc == 101) return false;
    require(rc == 100, "profile/schema SQLite step failed rc=" + J(rc).dump());
    row = J::object();
    int count = ((int(__cdecl *)(void *))GetProcAddress(database.library, "sqlite3_column_count"))(statement);
    for (int i = 0; i < count; ++i) {
        int type = ((int(__cdecl *)(void *, int))GetProcAddress(database.library, "sqlite3_column_type"))(statement, i);
        const char *name = ((const char *(__cdecl *)(void *, int))GetProcAddress(database.library, "sqlite3_column_name"))(statement, i);
        const char *decl = ((const char *(__cdecl *)(void *, int))GetProcAddress(database.library, "sqlite3_column_decltype"))(statement, i);
        if (type == 5) row[name] = J();
        else if (type == 3) {
            const char *text = ((const char *(__cdecl *)(void *, int))GetProcAddress(database.library, "sqlite3_column_text"))(statement, i);
            int length = ((int(__cdecl *)(void *, int))GetProcAddress(database.library, "sqlite3_column_bytes"))(statement, i);
            row[name] = std::string(text, length);
        } else if (type == 1 || type == 2) {
            double value = ((double(__cdecl *)(void *, int))GetProcAddress(database.library, "sqlite3_column_double"))(statement, i);
            row[name] = type == 1 && decl && std::string(decl) == "boolean" ? J(value != 0) : J(value);
        } else throw std::runtime_error("UNKNOWN SQLite column type (blob)");
    }
    return true;
}
}
