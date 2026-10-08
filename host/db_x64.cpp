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

// Same old-CRT/clang bridge as toolchain/clang.cpp, without its x86-only VP intrinsics.
extern "C" __declspec(noreturn) void __cdecl __std_terminate(void) { abort(); }

namespace Database {
Connection::Connection() : m_db(NULL) {
    // Firaxis uses OMIT_AUTOINIT. Explicit initialization is idempotent and must precede Open.
    if (sqlite3_initialize()!=SQLITE_OK) throw std::runtime_error("sqlite3_initialize failed");
}
Connection::~Connection() { Close(); }
bool Connection::Open(const char* filename,int flags) {
    if (flags!=OPEN_READONLY) throw std::runtime_error("P3.1 connection supports OPEN_READONLY only");
    Close();
    return sqlite3_open_v2(filename,&m_db,flags,NULL)==SQLITE_OK;
}
void Connection::Close() {
    if (m_db) {
        // Firaxis Close owns finalization. Existing Results must not be used afterward.
        while (sqlite3_stmt* statement=sqlite3_next_stmt(m_db,NULL)) sqlite3_finalize(statement);
        if (sqlite3_close(m_db)!=SQLITE_OK) throw std::runtime_error("database close failed");
        m_db=NULL;
    }
}
bool Connection::Execute(Results& results,const char* query,int length) const {
    Command command(this);
    if (sqlite3_prepare_v2(m_db,query,length,&command.stmt,NULL)!=SQLITE_OK) return false;
    if (!command.stmt) return false; // Empty/comment-only SQL: Firaxis returns false with error code 0.
    return results.SetCommand(command);
}
int Connection::ErrorCode() const { return m_db ? sqlite3_errcode(m_db) : -1; }
const char* Connection::ErrorMessage() const { return m_db ? sqlite3_errmsg(m_db) : NULL; }
int Connection::StatementCount() const {
    int count=0;
    for (sqlite3_stmt* statement=sqlite3_next_stmt(m_db,NULL);statement;statement=sqlite3_next_stmt(m_db,statement)) ++count;
    return count;
}
void Connection::SetLogger(IDatabaseLogger* logger) { m_pkDatabaseLogger.reset(logger); }

Results::Results(const char* columns) : m_szColumns(NULL),m_bSingleQuery(false) {
    if (columns) throw std::runtime_error("P3.1 Results supports default columns only");
}
Results::~Results() { Release(); }
const char* Results::GetColumns() const { return m_szColumns ? m_szColumns : "*"; }
bool Results::SetCommand(Command& command) { Release(); m_Command=command; return true; }
bool Results::Step() { return sqlite3_step(m_Command.stmt)==SQLITE_ROW; }
bool Results::Bind(int index,const char* value,int length,bool copy) {
    return sqlite3_bind_text(m_Command.stmt,index,value,length,copy ? SQLITE_TRANSIENT : SQLITE_STATIC)==SQLITE_OK;
}
bool Results::Bind(int index,const char* value,bool copy) { return Bind(index,value,-1,copy); }
bool Results::Reset() {
    if (!m_Command.stmt || sqlite3_reset(m_Command.stmt)!=SQLITE_OK) return false;
    return sqlite3_clear_bindings(m_Command.stmt)==SQLITE_OK;
}
bool Results::TryReset() {
    if (!m_Command.stmt) return false;
    sqlite3_reset(m_Command.stmt); // Firaxis ignores the previous execution error here, unlike Reset.
    return sqlite3_clear_bindings(m_Command.stmt)==SQLITE_OK;
}
void Results::Release() {
    if (m_Command.stmt) { sqlite3_finalize(m_Command.stmt); m_Command=Command(); }
}
int Results::ColumnCount() const { return sqlite3_column_count(m_Command.stmt); }
const char* Results::ColumnName(int index) { return sqlite3_column_name(m_Command.stmt,index); }
ColumnTypes Results::ColumnType(int index) {
    int type=sqlite3_column_type(m_Command.stmt,index);
    const char* declared=sqlite3_column_decltype(m_Command.stmt,index);
    if (type==1 && declared && !strcmp(declared,"boolean")) type=6;
    return static_cast<ColumnTypes>(type);
}
const char* Results::ColumnTypeName(int index) {
    switch(ColumnType(index)) {
        case COLTYPE_INT:return "integer";
        case COLTYPE_FLOAT:return "float";
        case COLTYPE_TEXT:return "text";
        case COLTYPE_NULL:return "null";
        case COLTYPE_BOOL:return "boolean";
        default:return NULL;
    }
}
int Results::GetInt(int index) { return sqlite3_column_int(m_Command.stmt,index); }
__int64 Results::GetInt64(int index) { return sqlite3_column_int64(m_Command.stmt,index); }
double Results::GetDouble(int index) { return sqlite3_column_double(m_Command.stmt,index); }
const char* Results::GetText(int index) { return (const char*)sqlite3_column_text(m_Command.stmt,index); }
bool Results::GetBool(int index) {
    ColumnTypes type=ColumnType(index);
    if (type==COLTYPE_INT || type==COLTYPE_BOOL) return GetInt(index)!=0;
    if (type==COLTYPE_TEXT) { const char* text=GetText(index); return text && (*text=='t' || *text=='T'); }
    return false;
}
void* Connection::operator new(size_t size) { return ::operator new(size); }
void Connection::operator delete(void* memory) { ::operator delete(memory); }
void* Results::operator new(size_t size) { return ::operator new(size); }
void Results::operator delete(void* memory) { ::operator delete(memory); }
}
