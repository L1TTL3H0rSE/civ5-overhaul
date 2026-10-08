// P3.1 only: selected public Database operations, compiled with the unmodified Firaxis headers.
// No engine integration or full C++ ABI compatibility is claimed.
#include <windows.h>
#include "CvGameDatabase.h"
#include <cstdlib>
#include <cstring>
#include <stdexcept>

// Same old-CRT/clang bridge as toolchain/clang.cpp, without its x86-only VP intrinsics.
extern "C" __declspec(noreturn) void __cdecl __std_terminate(void) { abort(); }

namespace {
struct SQLite {
    HMODULE module;
    int (__cdecl *open_v2)(const char*,sqlite3**,int,const char*);
    int (__cdecl *close)(sqlite3*);
    int (__cdecl *prepare_v2)(sqlite3*,const char*,int,sqlite3_stmt**,const char**);
    int (__cdecl *step)(sqlite3_stmt*);
    int (__cdecl *finalize)(sqlite3_stmt*);
    int (__cdecl *errcode)(sqlite3*);
    const char* (__cdecl *errmsg)(sqlite3*);
    sqlite3_stmt* (__cdecl *next_stmt)(sqlite3*,sqlite3_stmt*);
    int (__cdecl *column_count)(sqlite3_stmt*);
    const char* (__cdecl *column_name)(sqlite3_stmt*,int);
    const char* (__cdecl *column_decltype)(sqlite3_stmt*,int);
    int (__cdecl *column_type)(sqlite3_stmt*,int);
    int (__cdecl *column_int)(sqlite3_stmt*,int);
    __int64 (__cdecl *column_int64)(sqlite3_stmt*,int);
    double (__cdecl *column_double)(sqlite3_stmt*,int);
    const unsigned char* (__cdecl *column_text)(sqlite3_stmt*,int);
    SQLite() : module(NULL) {
        char path[MAX_PATH]; UINT n=GetSystemDirectoryA(path,MAX_PATH);
        if (!n || n>MAX_PATH-20) throw std::runtime_error("cannot find system SQLite");
        strcat(path,"\\winsqlite3.dll");
        module=LoadLibraryA(path);
        if (!module) throw std::runtime_error("cannot load system SQLite");
#define LOAD(name) name=reinterpret_cast<decltype(name)>(GetProcAddress(module,"sqlite3_" #name)); if (!name) throw std::runtime_error("missing sqlite3_" #name)
        LOAD(open_v2); LOAD(close); LOAD(prepare_v2); LOAD(step); LOAD(finalize);
        LOAD(errcode); LOAD(errmsg); LOAD(next_stmt); LOAD(column_count); LOAD(column_name);
        LOAD(column_decltype); LOAD(column_type); LOAD(column_int); LOAD(column_int64); LOAD(column_double); LOAD(column_text);
#undef LOAD
    }
    ~SQLite() { if (module) FreeLibrary(module); }
};
SQLite& sql() { static SQLite api; return api; }
}

namespace Database {
Connection::Connection() : m_db(NULL) { sql(); }
Connection::~Connection() { Close(); }
bool Connection::Open(const char* filename,int flags) {
    if (flags!=OPEN_READONLY) throw std::runtime_error("P3.1 connection supports OPEN_READONLY only");
    Close();
    return sql().open_v2(filename,&m_db,flags,NULL)==0;
}
void Connection::Close() {
    if (m_db) {
        if (sql().close(m_db)!=0) throw std::runtime_error("closing database with outstanding statements");
        m_db=NULL;
    }
}
bool Connection::Execute(Results& results,const char* query,int length) const {
    Command command(this);
    if (sql().prepare_v2(m_db,query,length,&command.stmt,NULL)!=0) return false;
    if (!command.stmt) throw std::runtime_error("empty SQL is outside P3.1 query contract");
    return results.SetCommand(command);
}
int Connection::ErrorCode() const { return sql().errcode(m_db); }
const char* Connection::ErrorMessage() const { return sql().errmsg(m_db); }
int Connection::StatementCount() const {
    int count=0;
    for (sqlite3_stmt* statement=sql().next_stmt(m_db,NULL);statement;statement=sql().next_stmt(m_db,statement)) ++count;
    return count;
}
void Connection::SetLogger(IDatabaseLogger* logger) { m_pkDatabaseLogger.reset(logger); }

Results::Results(const char* columns) : m_szColumns(NULL),m_bSingleQuery(false) {
    if (columns) throw std::runtime_error("P3.1 Results supports default columns only");
}
Results::~Results() { Release(); }
const char* Results::GetColumns() const { return m_szColumns ? m_szColumns : "*"; }
bool Results::SetCommand(Command& command) { Release(); m_Command=command; return true; }
bool Results::Step() { return sql().step(m_Command.stmt)==100; }
void Results::Release() {
    if (m_Command.stmt) { sql().finalize(m_Command.stmt); m_Command=Command(); }
}
int Results::ColumnCount() const { return sql().column_count(m_Command.stmt); }
const char* Results::ColumnName(int index) { return sql().column_name(m_Command.stmt,index); }
ColumnTypes Results::ColumnType(int index) {
    int type=sql().column_type(m_Command.stmt,index);
    const char* declared=sql().column_decltype(m_Command.stmt,index);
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
int Results::GetInt(int index) { return sql().column_int(m_Command.stmt,index); }
__int64 Results::GetInt64(int index) { return sql().column_int64(m_Command.stmt,index); }
double Results::GetDouble(int index) { return sql().column_double(m_Command.stmt,index); }
const char* Results::GetText(int index) { return (const char*)sql().column_text(m_Command.stmt,index); }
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
