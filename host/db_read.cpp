// P3.1 consumer: identical public Database calls in the real x86 host and native x64 probe.
// Match the VP PCH in the other host translation units and the Firaxis STL layout.
#define _SECURE_SCL 0
#define _HAS_ITERATOR_DEBUGGING 0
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
bool exclusiveFile(const char* path) {
    HANDLE file=CreateFileA(path,GENERIC_READ,0,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if (file==INVALID_HANDLE_VALUE) return false;
    CloseHandle(file); return true;
}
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

const char* prerequisiteSQL = "select Technologies.ID from Technology_PrereqTechs inner join Technologies on Technologies.Type = PrereqTech where TechType = ?";

// Fixed native sequences, not an action language. Persist the last completed step and
// the next call before entering the DLL, so even an original-DLL crash is evidence.
struct BindTrace {
    Database::Connection& db;
    std::string path, module, version, stage, steps, message;
    int error;
    bool closed, exclusive, nullMessage;
    BindTrace(Database::Connection& connection, const std::string& output)
        : db(connection),path(output),error(0),closed(false),exclusive(false),nullMessage(false) {}
    void save(const char* status) {
        std::ofstream out(path.c_str(),std::ios::binary);
        out << "{\"version\":1,\"pointer_bits\":" << sizeof(void*)*8 << ",\"module\":" << quote(module.c_str())
            << ",\"sqlite_version\":" << quote(version.c_str()) << ",\"status\":" << quote(status)
            << ",\"stage\":" << quote(stage.c_str()) << ",\"error_code\":" << error << ",\"error_message\":" << (nullMessage ? "null" : quote(message.c_str()))
            << ",\"closed\":" << (closed ? "true" : "false") << ",\"file_reopened_exclusively\":" << (exclusive ? "true" : "false")
            << ",\"steps\":[" << steps << "]}\n";
        out.close();
        if (!out) throw std::runtime_error("cannot persist bind trace");
    }
    void begin(const char* op) { stage=op; save("running"); }
    void record(const char* args, const char* returned, const std::string& rows="[]", bool connected=true) {
        // Error state is read immediately after the tested call, before other DB work.
        std::ostringstream s;
        error=db.ErrorCode(); const char* detail=db.ErrorMessage();
        nullMessage=detail==NULL; message=detail ? detail : "";
        s << "{\"op\":" << quote(stage.c_str()) << ",\"args\":" << args << ",\"returned\":" << returned
          << ",\"error_code\":";
        s << error;
        s << ",\"error_message\":" << quote(detail) << ",\"statement_count\":";
        if (connected) s << db.StatementCount(); else s << "null";
        s << ",\"rows\":" << rows << "}";
        if (!steps.empty()) steps+=',';
        steps+=s.str(); save("running");
    }
    void prepare(Database::Results& r, const std::string& sql) {
        begin("Execute"); bool ok=db.Execute(r,sql.c_str());
        record(("["+quote(sql.c_str())+"]").c_str(),ok ? "true" : "false");
        if (!ok) throw std::runtime_error("bind case prepare failed");
    }
    void bind(Database::Results& r, int index, const char* value, int length, bool copy, bool shortOverload=false) {
        std::ostringstream args;
        args << '[' << index << ',' << quote(value) << ',';
        if (!shortOverload) args << length << ',';
        args << (copy ? "true" : "false") << ']';
        begin(shortOverload ? "BindText" : "BindTextLength");
        bool ok=shortOverload ? r.Bind(index,value,copy) : r.Bind(index,value,length,copy);
        record(args.str().c_str(),ok ? "true" : "false");
    }
    void reset(Database::Results& r, bool attempt=false) {
        begin(attempt ? "TryReset" : "Reset"); bool ok=attempt ? r.TryReset() : r.Reset();
        record("[]",ok ? "true" : "false");
    }
    void drain(Database::Results& r) {
        for (int count=0; count<=10000; ++count) {
            begin("Step"); bool ok=r.Step();
            std::string rows="[]";
            if (ok) rows="[["+cell(r,0)+"]]";
            record("[]",ok ? "true" : "false",rows);
            if (!ok) return;
        }
        throw std::runtime_error("bind case row limit exceeded");
    }
    void release(Database::Results& r) { begin("Release"); r.Release(); record("[]","null"); }
};

#if !defined(CIV5_DB_X64) || defined(CIV5_HOST_X64)
// Each getter starts on the same real row; controls expose row advancement and reset effects.
void namedColumns(BindTrace& t, Database::Results& r) {
    const char* columns[]={"RouteBuilderCostMod","routebuildercostmod","ID","id"};
    const char* operations[]={"GetInt.name","GetBool.name","GetFloat.name","GetText.name",
        "GetValue.name.int","HasColumn","ColumnPosition"};
    for (int column=0;column<4;++column) for (int operation=0;operation<7;++operation)
    for (int resetFirst=0;resetFirst<2;++resetFirst) {
        t.prepare(r,"SELECT * FROM Policies WHERE ID >= 1 ORDER BY ID LIMIT 2");
        t.begin("Step"); bool row=r.Step(); t.record("[]",row ? "true" : "false");
        if (!row) throw std::runtime_error("named column probe needs a Policies row");
        std::string args="["+quote(columns[column])+"]";
        t.begin(operations[operation]);
        std::ostringstream value;
        switch (operation) {
            case 0: value << r.GetInt(columns[column]); break;
            case 1: value << (r.GetBool(columns[column]) ? "true" : "false"); break;
            case 2: {
                float result=r.GetFloat(columns[column]); unsigned bits;
                memcpy(&bits,&result,sizeof bits);
                value << "{\"float32_bits\":\"" << std::hex << std::setw(8) << std::setfill('0') << bits << "\"}";
                break;
            }
            case 3: value << quote(r.GetText(columns[column])); break;
            case 4: {
                int result=123456789; r.GetValue(columns[column],result);
                args="["+quote(columns[column])+",123456789]";
                value << "{\"return\":null,\"out_int\":" << result << "}";
                break;
            }
            case 5: value << (r.HasColumn(columns[column]) ? "true" : "false"); break;
            case 6: value << r.ColumnPosition(columns[column]); break;
        }
        t.record(args.c_str(),value.str().c_str());
        t.begin("CurrentRow.ID"); value.str(""); value.clear(); value << std::dec << r.GetInt(0);
        t.record("[]",value.str().c_str());
        if (!resetFirst) t.drain(r);
        t.reset(r);
        t.drain(r);
        t.release(r);
    }
}
void countRows(BindTrace& t, Database::Results& r) {
    const char* tables[]={"Policies","Policies","Policies","R1_NoSuchTable","Policies","Worlds"};
    for (int i=0;i<6;++i) {
        bool cache=i!=2 && i!=5;
        t.begin("Count"); int value=t.db.Count(tables[i],cache);
        std::ostringstream returned; returned << value;
        t.record(("["+quote(tables[i])+","+(cache ? "true" : "false")+"]").c_str(),returned.str().c_str());
    }
    t.prepare(r,"CREATE TEMP TABLE r1_count (ID INTEGER)"); t.drain(r); t.release(r);
    for (int pass=0;pass<4;++pass) {
        for (int i=0;i<3;++i) {
            t.begin("Count"); int value=t.db.Count("r1_count",i!=1);
            std::ostringstream returned; returned << value;
            t.record(i!=1 ? "[\"r1_count\",true]" : "[\"r1_count\",false]",returned.str().c_str());
        }
        if (!pass) {
            t.prepare(r,"INSERT INTO r1_count SELECT 1 UNION ALL SELECT 5"); t.drain(r); t.release(r);
        } else if (pass==1) {
            t.prepare(r,"INSERT INTO r1_count VALUES (9)"); t.drain(r); t.release(r);
        } else {
            t.begin("ClearCountCache"); t.db.ClearCountCache(); t.record("[]","null");
        }
    }
}
void selectInt(BindTrace& t, Database::Results& r) {
    for (int single=0;single<2;++single) for (int byID=0;byID<2;++byID)
    for (int missing=0;missing<2;++missing) {
        Database::SingleResult one;
        Database::Results& selected=single ? one : r;
        const char* table=byID ? "Worlds" : "TurnTimers";
        int id=missing ? 987654321 : 3;
        std::ostringstream args; args << '[' << quote(table) << ",\"ID\"," << id << ',' << (single ? "true" : "false") << ']';
        t.begin(byID ? "SelectAt.id" : "SelectAt.int");
        bool ok=byID ? t.db.SelectAt(selected,table,id) : t.db.SelectAt(selected,table,"ID",id);
        t.record(args.str().c_str(),ok ? "true" : "false");
        if (single && ok) {
            t.begin("CurrentRow.ID"); std::ostringstream value; value << selected.GetInt("ID");
            t.record("[]",value.str().c_str());
        } else if (!single) t.drain(selected);
        t.reset(selected); t.drain(selected); t.release(selected);
    }
}
#endif

int bindMain(const std::map<std::string,std::string>& args) {
    const std::string& name=args.find("--db-bind")->second;
    const char* names[]={"cached","ordered","borrowed","copied","borrowed_equal","copied_equal","short_length",
        "reset_error","try_reset_error","indices","unprepared_bind","unprepared_reset","unprepared_try_reset",
        "released_bind","released_reset","released_try_reset","close_pending"};
    bool known=false;
#if !defined(CIV5_DB_X64) || defined(CIV5_HOST_X64)
    if (name=="named_columns") known=true;
    if (name=="count_rows") known=true;
    if (name=="select_int") known=true;
#endif
    for (size_t i=0;i<sizeof(names)/sizeof(names[0]);++i) if (name==names[i]) known=true;
    if (!known) return 3;
    Database::Connection db;
    BindTrace t(db,args.find("--out")->second);
    try {
        db.SetLogger(new QuietLogger);
        t.begin("Open"); bool opened=db.Open(args.find("--db")->second.c_str(),Database::OPEN_READONLY);
#ifdef CIV5_DB_X64
        HMODULE library=GetModuleHandleA(NULL);
#else
        HMODULE library=GetModuleHandleA("CvGameDatabaseWin32Final Release.dll");
#endif
        char module[MAX_PATH]={0}; if (library) GetModuleFileNameA(library,module,MAX_PATH);
        t.module=module; t.record("[\"READONLY\"]",opened ? "true" : "false");
        if (!opened) throw std::runtime_error("bind case open failed");
        { Database::Results metadata;
          if (!db.Execute(metadata,"SELECT sqlite_version()") || !metadata.Step()) throw std::runtime_error("missing SQLite version");
          t.version=metadata.GetText(0); }
        t.begin("NewResults"); Database::Results* r=new Database::Results;
        t.record("[]","null");
#if !defined(CIV5_DB_X64) || defined(CIV5_HOST_X64)
        if (name=="named_columns") namedColumns(t,*r);
        else if (name=="count_rows") countRows(t,*r);
        else if (name=="select_int") selectInt(t,*r);
        else
#endif
        {
        bool unprepared=name.find("unprepared_")==0, released=name.find("released_")==0;
        if (!unprepared) {
            std::string sql=prerequisiteSQL;
            if (name=="ordered") sql+=" ORDER BY Technologies.ID";
            if (name=="reset_error" || name=="try_reset_error") sql="UPDATE Technologies SET Type = ? WHERE ID = 0";
            t.prepare(*r,sql);
        }
        if (released) t.release(*r);
        if (unprepared || released) {
            if (name.find("bind")!=std::string::npos) t.bind(*r,1,"TECH_POTTERY",-1,false);
            else t.reset(*r,name.find("try_reset")!=std::string::npos);
        } else if (name=="cached" || name=="ordered") {
            const char* types[]={"TECH_AGRICULTURE","TECH_POTTERY","TECH_FUTURE_TECH","TECH_NOT_IN_DB",""};
            for (int i=0;i<5;++i) {
                t.reset(*r); t.bind(*r,1,types[i],-1,false); t.drain(*r); t.reset(*r);
                t.drain(*r); // Reset clears the parameter, without finalizing the cached statement.
            }
        } else if (name=="borrowed" || name=="copied" || name=="borrowed_equal" || name=="copied_equal") {
            char buffer[32]={0}; bool equal=name.find("_equal")!=std::string::npos;
            bool copy=name.find("copied")==0;
            strcpy(buffer,equal ? "TECH_POTTERY" : "TECH_AGRICULTURE");
            t.bind(*r,1,buffer,-1,copy,equal);
            t.begin("OverwriteBuffer"); strcpy(buffer,equal ? "TECH_SAILING" : "TECH_POTTERY");
            t.record(("["+quote(buffer)+"]").c_str(),"null");
            t.drain(*r); t.reset(*r); // borrowed buffer remains alive through reset
        } else if (name=="short_length") {
            t.bind(*r,1,"TECH_POTTERY",4,false); t.drain(*r); t.reset(*r);
            t.bind(*r,1,"TECH_POTTERY",-1,false); t.drain(*r);
        } else if (name=="indices") {
            t.bind(*r,0,"TECH_POTTERY",-1,false); t.bind(*r,2,"TECH_POTTERY",-1,false);
            t.bind(*r,1,"TECH_POTTERY",-1,false); t.drain(*r);
        } else if (name=="reset_error" || name=="try_reset_error") {
            t.bind(*r,1,"TECH_POTTERY",-1,true); t.drain(*r); t.reset(*r,name=="try_reset_error");
            t.reset(*r); // subsequent successful reset, without concealing the first outcome
        } else if (name=="close_pending") {
            t.bind(*r,1,"TECH_FUTURE_TECH",-1,false);
            t.begin("Close"); db.Close(); t.closed=true; t.record("[]","null","[]",false);
            // Firaxis Close finalizes all statements; r now contains a dangling statement.
            // Do not call Release/delete on it. This isolated process relinquishes its heap on exit.
            r=NULL;
        }
        }
        if (r) {
            t.release(*r); t.begin("DeleteResults"); delete r; t.record("[]","null");
            t.begin("Close"); db.Close(); t.closed=true; t.record("[]","null","[]",false);
        }
        t.begin("ExclusiveReopen"); t.exclusive=exclusiveFile(args.find("--db")->second.c_str());
        t.record("[]",t.exclusive ? "true" : "false","[]",false);
        if (!t.exclusive) throw std::runtime_error("database still locked after Close");
        t.stage="complete"; t.save("pass"); return 0;
    } catch (const std::exception& e) {
        t.message=e.what(); t.nullMessage=false; t.error=-1; t.save("error"); return 2;
    }
}
}

int databaseReadMain(int argc, char** argv) {
    std::map<std::string, std::string> args;
    if ((argc-1)%2) return 3;
    for (int i=1; i<argc; i+=2) {
        std::string key=argv[i];
        if ((key!="--db-read" && key!="--db-bind" && key!="--db" && key!="--out" && key!="--game") || args.count(key)) return 3;
        args[key]=argv[i+1];
    }
    if (args.size()!=4 || args["--out"].empty() || args["--db"].empty() || !args.count("--game") ||
        args.count("--db-read")+args.count("--db-bind")!=1) return 3;
    if (GetFileAttributesA(args["--out"].c_str()) != INVALID_FILE_ATTRIBUTES) return 3;
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
#ifndef CIV5_DB_X64
    SetDllDirectoryA(args["--game"].c_str());
#endif
    if (args.count("--db-bind")) return bindMain(args);
    std::ifstream source(args["--db-read"].c_str(), std::ios::binary);
    if (!source) return 3;
    std::ostringstream sql; sql << source.rdbuf();
    if (sql.str().find('\0')!=std::string::npos) return 3;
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

#if defined(CIV5_DB_X64) && !defined(CIV5_HOST_X64)
int main(int argc, char** argv) { return databaseReadMain(argc,argv); }
#endif
