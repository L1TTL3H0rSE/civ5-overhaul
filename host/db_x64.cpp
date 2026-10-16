// Selected public Database operations with unmodified Firaxis headers and SQLite 3.7.17.
// No engine integration or full C++ ABI compatibility is claimed.
#define _SECURE_SCL 0
#define _HAS_ITERATOR_DEBUGGING 0
#include <windows.h>
#include "CvGameDatabase.h"
#include "sqlite3.h"
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#ifdef CIV5_HOST_X64
#include "r1_journal.h"
#define R1_DB_CALL(name) r1_call("Database::" name)
#else
#define R1_DB_CALL(name) ((void)0)
#endif

// Same old-CRT/clang bridge as toolchain/clang.cpp, without its x86-only VP intrinsics.
extern "C" __declspec(noreturn) void __cdecl __std_terminate(void) { abort(); }

namespace Database {
Connection::Connection() : m_db(NULL) { R1_DB_CALL("Connection::Connection");
    // Firaxis uses OMIT_AUTOINIT. Explicit initialization is idempotent and must precede Open.
    if (sqlite3_initialize()!=SQLITE_OK) throw std::runtime_error("sqlite3_initialize failed");
}
Connection::~Connection() { R1_DB_CALL("Connection::~Connection"); Close(); }
bool Connection::Open(const char* filename,int flags) { R1_DB_CALL("Connection::Open");
#ifdef CIV5_HOST_X64
    if (flags != OPEN_READONLY && flags != OPEN_READWRITE && flags != (OPEN_READWRITE | OPEN_CREATE | OPEN_FULLMUTEX)) {
        char args[32]; sprintf(args, "[%d]", flags);
        r1_unsupported("Database::Connection::Open.flags", args);
    }
#else
    if (flags!=OPEN_READONLY) throw std::runtime_error("P3.1 connection supports OPEN_READONLY only");
#endif
    Close();
    return sqlite3_open_v2(filename,&m_db,flags,NULL)==SQLITE_OK;
}
void Connection::Close() { R1_DB_CALL("Connection::Close");
    if (m_db) {
        // Firaxis Close owns finalization. Existing Results must not be used afterward.
        while (sqlite3_stmt* statement=sqlite3_next_stmt(m_db,NULL)) sqlite3_finalize(statement);
#ifdef CIV5_HOST_X64
        m_hshCountStatements.clear(); m_hshCountValues.clear();
#endif
        if (sqlite3_close(m_db)!=SQLITE_OK) throw std::runtime_error("database close failed");
        m_db=NULL;
    }
}
bool Connection::Execute(Results& results,const char* query,int length) const { R1_DB_CALL("Connection::Execute");
    Command command(this);
    if (sqlite3_prepare_v2(m_db,query,length,&command.stmt,NULL)!=SQLITE_OK) return false;
    if (!command.stmt) return false; // Empty/comment-only SQL: Firaxis returns false with error code 0.
    return results.SetCommand(command);
}
int Connection::ErrorCode() const { R1_DB_CALL("Connection::ErrorCode"); return m_db ? sqlite3_errcode(m_db) : -1; }
sqlite3* Connection::GetSQLite3() const { return m_db; }
#ifdef CIV5_HOST_X64
int Connection::Count(const char* table, bool cache) {
    R1_DB_CALL("Connection::Count");
    if (!m_db || !table || !*table) r1_unsupported("Database::Connection::Count.arguments");
    std::tr1::unordered_map<std::string, int>::const_iterator value = m_hshCountValues.find(table);
    // Firaxis checks the last statement's changes, even when cache=false (x86 Count 0x100060a8).
    if (value != m_hshCountValues.end() && sqlite3_changes(m_db) == 0) return value->second;
    std::tr1::unordered_map<std::string, sqlite3_stmt*>::const_iterator found = m_hshCountStatements.find(table);
    bool created = found == m_hshCountStatements.end();
    sqlite3_stmt* statement = created ? NULL : found->second;
    if (created) {
        char* query = sqlite3_mprintf("SELECT count(*) FROM \"%w\"", table);
        if (!query) throw std::bad_alloc();
        int status = sqlite3_prepare_v2(m_db, query, -1, &statement, NULL);
        sqlite3_free(query);
        if (status != SQLITE_OK) return -1;
        if (cache) m_hshCountStatements[table] = statement;
    } else sqlite3_reset(statement);
    int count = -1;
    if (sqlite3_step(statement) == SQLITE_ROW) {
        count = sqlite3_column_int(statement, 0);
        m_hshCountValues[table] = count;
    }
    if (created && !cache) sqlite3_finalize(statement);
    else { sqlite3_reset(statement); sqlite3_clear_bindings(statement); }
    return count;
}
void Connection::ClearCountCache() {
    R1_DB_CALL("Connection::ClearCountCache");
    for (std::tr1::unordered_map<std::string, sqlite3_stmt*>::const_iterator i = m_hshCountStatements.begin(); i != m_hshCountStatements.end(); ++i)
        sqlite3_finalize(i->second);
    m_hshCountStatements.clear(); m_hshCountValues.clear();
}
void Connection::Analyze() const {
    R1_DB_CALL("Connection::Analyze");
    if (!Execute("ANALYZE")) r1_unsupported("Database::Connection::Analyze.failed");
}
const char* Connection::CalculateMemoryStats() {
    R1_DB_CALL("Connection::CalculateMemoryStats");
    int cache = 0, statements = 0, high = 0;
    if (!m_db || sqlite3_db_status(m_db, SQLITE_DBSTATUS_CACHE_USED, &cache, &high, 0) != SQLITE_OK ||
        sqlite3_db_status(m_db, SQLITE_DBSTATUS_STMT_USED, &statements, &high, 0) != SQLITE_OK)
        r1_unsupported("Database::Connection::CalculateMemoryStats.failed");
    // Only CvDllDatabaseUtility logs this text; report the real x64 allocator, not legacy pool formatting.
    char text[192];
    sprintf(text, "SQLite memory bytes: total=%I64d cache=%d statements=%d", sqlite3_memory_used(), cache, statements);
    m_strMemoryStats = text;
    return m_strMemoryStats.c_str();
}
void Connection::BeginTransaction() {
    R1_DB_CALL("Connection::BeginTransaction");
    if (!Execute("BEGIN")) r1_unsupported("Database::Connection::BeginTransaction.failed");
}
void Connection::EndTransaction() {
    R1_DB_CALL("Connection::EndTransaction");
    if (!Execute("COMMIT")) r1_unsupported("Database::Connection::EndTransaction.failed");
}
bool Connection::SelectAll(Results& results, const char* table) {
    R1_DB_CALL("Connection::SelectAll");
    if (!table || !*table) r1_unsupported("Database::Connection::SelectAll.arguments");
    char* query = sqlite3_mprintf("SELECT %s FROM \"%w\"", results.GetColumns(), table);
    if (!query) throw std::bad_alloc();
    bool ok = Execute(results, query);
    sqlite3_free(query);
    return ok && (!results.SingleQuery() || results.Step());
}
bool Connection::SelectAt(Results& results, const char* table, const char* column, const char* value) {
    R1_DB_CALL("Connection::SelectAt.text");
    if (!table || !*table || !column || !*column) r1_unsupported("Database::Connection::SelectAt.arguments");
    char* query = sqlite3_mprintf("SELECT %s FROM \"%w\" WHERE \"%w\" = ?", results.GetColumns(), table, column);
    if (!query) throw std::bad_alloc();
    bool ok = Execute(results, query) && results.Bind(1, value);
    sqlite3_free(query);
    return ok && (!results.SingleQuery() || results.Step());
}
bool Connection::SelectAt(Results& results, const char* table, const char* column, int value) {
    R1_DB_CALL("Connection::SelectAt.int");
    if (!table || !*table || !column || !*column) r1_unsupported("Database::Connection::SelectAt.arguments");
    // The x86 probe retains the selected integer after Reset, which clears bound parameters.
    char* query = sqlite3_mprintf("SELECT %s FROM \"%w\" WHERE \"%w\" = %d", results.GetColumns(), table, column, value);
    if (!query) throw std::bad_alloc();
    bool ok = Execute(results, query);
    sqlite3_free(query);
    return ok && (!results.SingleQuery() || results.Step());
}
bool Connection::SelectAt(Results& results, const char* table, int rowID) {
    R1_DB_CALL("Connection::SelectAt.id");
    return SelectAt(results, table, "ID", rowID);
}
bool Connection::SelectWhere(Results& results, const char* table, const char* condition) {
    R1_DB_CALL("Connection::SelectWhere");
    if (!table || !*table || !condition || !*condition) r1_unsupported("Database::Connection::SelectWhere.arguments");
    char* query = sqlite3_mprintf("SELECT %s FROM \"%w\" WHERE %s", results.GetColumns(), table, condition);
    if (!query) throw std::bad_alloc();
    bool ok = Execute(results, query);
    sqlite3_free(query);
    return ok && (!results.SingleQuery() || results.Step());
}
bool Connection::Execute(const char* query, int length) const {
    R1_DB_CALL("Connection::Execute");
    Results statement;
    return Execute(statement, query, length) && statement.Execute();
}
#endif
const char* Connection::ErrorMessage() const { R1_DB_CALL("Connection::ErrorMessage"); return m_db ? sqlite3_errmsg(m_db) : NULL; }
int Connection::StatementCount() const { R1_DB_CALL("Connection::StatementCount");
    int count=0;
    for (sqlite3_stmt* statement=sqlite3_next_stmt(m_db,NULL);statement;statement=sqlite3_next_stmt(m_db,statement)) ++count;
    return count;
}
void Connection::SetLogger(IDatabaseLogger* logger) { R1_DB_CALL("Connection::SetLogger"); m_pkDatabaseLogger.reset(logger); }

Results::Results(const char* columns) : m_szColumns(NULL),m_bSingleQuery(false) { R1_DB_CALL("Results::Results");
#ifdef CIV5_HOST_X64
    if (columns && !(m_szColumns = _strdup(columns))) throw std::bad_alloc();
#else
    if (columns) throw std::runtime_error("P3.1 Results supports default columns only");
#endif
}
Results::~Results() { R1_DB_CALL("Results::~Results"); Release();
#ifdef CIV5_HOST_X64
    free(const_cast<char*>(m_szColumns));
#endif
}
#ifdef CIV5_HOST_X64
SingleResult::SingleResult(const char* columns) : Results(columns) { R1_DB_CALL("SingleResult::SingleResult"); SingleQuery(true); }
bool Results::SingleQuery() const { R1_DB_CALL("Results::SingleQuery.get"); return m_bSingleQuery; }
void Results::SingleQuery(bool single) { R1_DB_CALL("Results::SingleQuery.set"); m_bSingleQuery = single; }
#endif
const char* Results::GetColumns() const { R1_DB_CALL("Results::GetColumns"); return m_szColumns ? m_szColumns : "*"; }
bool Results::SetCommand(Command& command) { R1_DB_CALL("Results::SetCommand"); Release(); m_Command=command; return true; }
bool Results::Step() { R1_DB_CALL("Results::Step"); return sqlite3_step(m_Command.stmt)==SQLITE_ROW; }
#ifdef CIV5_HOST_X64
bool Results::Bind(int index, int value) { R1_DB_CALL("Results::Bind.int"); return sqlite3_bind_int(m_Command.stmt, index, value) == SQLITE_OK; }
bool Results::Execute() {
    R1_DB_CALL("Results::Execute");
    return sqlite3_step(m_Command.stmt) == SQLITE_DONE;
}
#endif
bool Results::Bind(int index,const char* value,int length,bool copy) { R1_DB_CALL("Results::Bind");
    return sqlite3_bind_text(m_Command.stmt,index,value,length,copy ? SQLITE_TRANSIENT : SQLITE_STATIC)==SQLITE_OK;
}
bool Results::Bind(int index,const char* value,bool copy) { R1_DB_CALL("Results::Bind"); return Bind(index,value,-1,copy); }
bool Results::Reset() { R1_DB_CALL("Results::Reset");
    if (!m_Command.stmt || sqlite3_reset(m_Command.stmt)!=SQLITE_OK) return false;
    return sqlite3_clear_bindings(m_Command.stmt)==SQLITE_OK;
}
bool Results::TryReset() { R1_DB_CALL("Results::TryReset");
    if (!m_Command.stmt) return false;
    sqlite3_reset(m_Command.stmt); // Firaxis ignores the previous execution error here, unlike Reset.
    return sqlite3_clear_bindings(m_Command.stmt)==SQLITE_OK;
}
void Results::Release() { R1_DB_CALL("Results::Release");
    if (m_Command.stmt) { sqlite3_finalize(m_Command.stmt); m_Command=Command(); }
#ifdef CIV5_HOST_X64
    m_hshColumnPositions.clear();
#endif
}
#ifdef CIV5_HOST_X64
float Results::GetFloat(int index) { R1_DB_CALL("Results::GetFloat"); return static_cast<float>(sqlite3_column_double(m_Command.stmt, index)); }
void Results::HashColumnPositions() {
    R1_DB_CALL("Results::HashColumnPositions");
    m_hshColumnPositions.clear();
    for (int i = 0; i < ColumnCount(); ++i) m_hshColumnPositions[ColumnName(i)] = i;
}
int Results::ColumnPosition(const char* name) {
    R1_DB_CALL("Results::ColumnPosition");
    if (!name) r1_unsupported("Database::Results::ColumnPosition.null");
    if (m_hshColumnPositions.empty()) HashColumnPositions();
    stdext::hash_map<std::string, int>::const_iterator found = m_hshColumnPositions.find(name);
    if (found == m_hshColumnPositions.end()) {
        r1_call("Database::Results::ColumnPosition.missing", ("[" + r1_quote(name) + "]").c_str());
        return -1; // Measured Firaxis contract: getters pass -1 to SQLite, setting SQLITE_RANGE.
    }
    return found->second;
}
bool Results::HasColumn(const char* name) {
    R1_DB_CALL("Results::HasColumn");
    if (!name) r1_unsupported("Database::Results::HasColumn.null");
    if (m_hshColumnPositions.empty()) HashColumnPositions();
    return m_hshColumnPositions.find(name) != m_hshColumnPositions.end();
}
const char* Results::GetText(const char* name) {
    R1_DB_CALL("Results::GetText.name");
    return GetText(ColumnPosition(name));
}
int Results::GetInt(const char* name) { R1_DB_CALL("Results::GetInt.name"); return GetInt(ColumnPosition(name)); }
bool Results::GetBool(const char* name) { R1_DB_CALL("Results::GetBool.name"); return GetBool(ColumnPosition(name)); }
float Results::GetFloat(const char* name) { R1_DB_CALL("Results::GetFloat.name"); return GetFloat(ColumnPosition(name)); }
void Results::GetValue(const char* name, int& value) { R1_DB_CALL("Results::GetValue.name.int"); value = GetInt(name); }
#endif
int Results::ColumnCount() const { R1_DB_CALL("Results::ColumnCount"); return sqlite3_column_count(m_Command.stmt); }
const char* Results::ColumnName(int index) { R1_DB_CALL("Results::ColumnName"); return sqlite3_column_name(m_Command.stmt,index); }
ColumnTypes Results::ColumnType(int index) { R1_DB_CALL("Results::ColumnType");
    int type=sqlite3_column_type(m_Command.stmt,index);
    const char* declared=sqlite3_column_decltype(m_Command.stmt,index);
    if (type==1 && declared && !strcmp(declared,"boolean")) type=6;
    return static_cast<ColumnTypes>(type);
}
const char* Results::ColumnTypeName(int index) { R1_DB_CALL("Results::ColumnTypeName");
    switch(ColumnType(index)) {
        case COLTYPE_INT:return "integer";
        case COLTYPE_FLOAT:return "float";
        case COLTYPE_TEXT:return "text";
        case COLTYPE_NULL:return "null";
        case COLTYPE_BOOL:return "boolean";
        default:return NULL;
    }
}
int Results::GetInt(int index) { R1_DB_CALL("Results::GetInt"); return sqlite3_column_int(m_Command.stmt,index); }
__int64 Results::GetInt64(int index) { R1_DB_CALL("Results::GetInt64"); return sqlite3_column_int64(m_Command.stmt,index); }
double Results::GetDouble(int index) { R1_DB_CALL("Results::GetDouble"); return sqlite3_column_double(m_Command.stmt,index); }
const char* Results::GetText(int index) { R1_DB_CALL("Results::GetText"); return (const char*)sqlite3_column_text(m_Command.stmt,index); }
bool Results::GetBool(int index) { R1_DB_CALL("Results::GetBool");
    ColumnTypes type=ColumnType(index);
    if (type==COLTYPE_INT || type==COLTYPE_BOOL) return GetInt(index)!=0;
    if (type==COLTYPE_TEXT) { const char* text=GetText(index); return text && (*text=='t' || *text=='T'); }
    return false;
}
void* Connection::operator new(size_t size) { R1_DB_CALL("Connection::operator new"); return ::operator new(size); }
void Connection::operator delete(void* memory) { R1_DB_CALL("Connection::operator delete"); ::operator delete(memory); }
void* Results::operator new(size_t size) { R1_DB_CALL("Results::operator new"); return ::operator new(size); }
void Results::operator delete(void* memory) { R1_DB_CALL("Results::operator delete"); ::operator delete(memory); }
}
