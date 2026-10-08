// P3.1 consumer: identical public Database calls in the real x86 host and native x64 probe.
#include <windows.h>
#include "CvGameDatabase.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <iomanip>
#include <map>
#include <vector>
#include <stdexcept>

namespace {
std::string quote(const char* value) {
    if (!value) return "null";
    std::string result = "\"";
    for (const unsigned char* p = (const unsigned char*)value; *p; ++p) {
        if (*p == '"' || *p == '\\') { result += '\\'; result += *p; }
        else if (*p < 32) { char b[7]; sprintf(b, "\\u%04x", *p); result += b; }
        else result += *p;
    }
    return result + "\"";
}
struct QuietLogger : Database::IDatabaseLogger {
    void Log(const char*, LogTypes = TYPE_MESSAGE) {} // errors are read synchronously through ErrorCode/ErrorMessage
};
std::string cell(Database::Results& r, int col) {
    // Read the runtime type before getters can perform SQLite conversions.
    int type = r.ColumnType(col);
    std::string typeName = quote(r.ColumnTypeName(col));
    int i32 = r.GetInt(col);
    __int64 i64 = r.GetInt64(col);
    double real = r.GetDouble(col);
    bool boolean = r.GetBool(col);
    unsigned __int64 bits;
    memcpy(&bits,&real,sizeof bits);
    std::ostringstream s;
    s << "{\"type\":" << type << ",\"type_name\":" << typeName << ",\"int32\":" << i32 << ",\"int64\":" << i64
      << ",\"float64_bits\":\"" << std::hex << std::setw(16) << std::setfill('0') << bits
      << "\",\"bool\":" << (boolean ? "true" : "false") << ",\"text\":" << quote(r.GetText(col)) << "}";
    return s.str();
}
}

int databaseReadMain(int argc, char** argv) {
    std::map<std::string, std::string> args;
    if ((argc-1)%2) return 3;
    for (int i=1; i<argc; i+=2) {
        std::string key=argv[i];
        if ((key!="--db-read" && key!="--db" && key!="--out" && key!="--game") || args.count(key)) return 3;
        args[key]=argv[i+1];
    }
    if (args.size()!=4 || args["--out"].empty() || args["--db"].empty()) return 3;
    if (GetFileAttributesA(args["--out"].c_str()) != INVALID_FILE_ATTRIBUTES) return 3;
    std::ifstream source(args["--db-read"].c_str(), std::ios::binary);
    if (!source) return 3;
    std::ostringstream sql; sql << source.rdbuf();
    if (sql.str().find('\0')!=std::string::npos) return 3;
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
#ifndef CIV5_DB_X64
    SetDllDirectoryA(args["--game"].c_str());
#endif
    std::string stage="open", message, version, passes;
    int error=0;
    bool closed=false, success=false;
    std::string exclusive="null";
    char module[MAX_PATH]={0};
    try {
        Database::Connection db;
        db.SetLogger(new QuietLogger);
        if (!db.Open(args["--db"].c_str(), Database::OPEN_READONLY)) {
            error=db.ErrorCode(); message=db.ErrorMessage();
        } else {
            Database::Results r;
            if (strcmp(r.GetColumns(),"*")) throw std::runtime_error("unexpected default Results columns");
            if (db.Execute(r, "SELECT sqlite_version()") && r.Step()) {
                const char* value=r.GetText(0); if (value) version=value;
            } // A malformed DB may open but reject even this prepare; preserve the actual query's error below.
            r.Release();
            for (int pass=0; pass<2; ++pass) {
                stage="execute";
                bool executed=db.Execute(r, sql.str().c_str());
                if (!executed) { error=db.ErrorCode(); message=db.ErrorMessage(); r.Release(); break; }
                std::ostringstream record;
                record << "{\"columns\":[";
                for (int i=0; i<r.ColumnCount(); ++i) {
                    if (i) record << ',';
                    record << "{\"name\":" << quote(r.ColumnName(i)) << "}";
                }
                record << "],\"rows\":[";
                stage="step";
                int rows=0;
                while (r.Step()) {
                    if (++rows>10000) throw std::runtime_error("query exceeds bounded probe row limit");
                    if (rows>1) record << ',';
                    record << '[';
                    for (int i=0; i<r.ColumnCount(); ++i) { if (i) record << ','; record << cell(r,i); }
                    record << ']';
                }
                error=db.ErrorCode(); message=db.ErrorMessage();
                record << "],\"terminal_code\":" << error << ",\"statements_before_release\":" << db.StatementCount();
                r.Release();
                record << ",\"statements_after_release\":" << db.StatementCount() << '}';
                if (!passes.empty()) passes+=',';
                passes+=record.str();
                if (error!=101) break;
                if (pass==1) { success=true; stage="complete"; }
            }
        }
        db.Close(); closed=true;
        if (GetFileAttributesA(args["--db"].c_str())!=INVALID_FILE_ATTRIBUTES) {
            HANDLE file=CreateFileA(args["--db"].c_str(),GENERIC_READ,0,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
            exclusive=file==INVALID_HANDLE_VALUE ? "false" : "true";
            if (file!=INVALID_HANDLE_VALUE) CloseHandle(file);
            else { success=false; stage="close"; error=-1; message="database still locked after Close"; }
        }
#ifdef CIV5_DB_X64
        HMODULE library=GetModuleHandleA(NULL); // P3.2 SQLite is statically linked into this native executable.
#else
        HMODULE library=GetModuleHandleA("CvGameDatabaseWin32Final Release.dll");
#endif
        if (library) GetModuleFileNameA(library,module,MAX_PATH);
    } catch (const std::exception& e) { message=e.what(); error=-1; }
    std::ofstream out(args["--out"].c_str(),std::ios::binary);
    if (!out) return 3;
    out << "{\"version\":1,\"pointer_bits\":" << sizeof(void*)*8 << ",\"module\":" << quote(module)
        << ",\"sqlite_version\":" << quote(version.c_str()) << ",\"status\":" << quote(success ? "pass" : "error")
        << ",\"stage\":" << quote(stage.c_str()) << ",\"error_code\":" << error << ",\"error_message\":" << quote(message.c_str())
        << ",\"closed\":" << (closed ? "true" : "false") << ",\"file_reopened_exclusively\":" << exclusive
        << ",\"passes\":[" << passes << "]}\n";
    out.close();
    return !out ? 3 : success ? 0 : 2;
}

#ifdef CIV5_DB_X64
int main(int argc, char** argv) { return databaseReadMain(argc,argv); }
#endif
