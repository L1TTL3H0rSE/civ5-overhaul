// R1: only header-defined infrastructure contracts. Other closed functions abort.
#include "CvGameCoreDLLPCH.h"
#include <FireWorks/FString.h>
#include <FireWorks/FTimer.h>
#include <FireWorks/FCrc32.h>
#include <FireWorks/FAutoArchive.h>
#include "r1_journal.h"
#include <cstdio>
#include <ctime>
#include <map>
#include <climits>
#include <malloc.h>
#include "CvStringUtils.h"
#include "r2_stream.h"
#include "r2_file.h"

// CvGame::setGameTurn uses this only to print the actual new turn in its debug log.
std::string FSerialization::toString(const int& value) {
    char text[32]; sprintf(text, "%d", value);
    r1_call("FSerialization::toString.int", text);
    return text;
}

// FMemHooks/FDefNew pair these operations; CvAStar needs real 64-byte-aligned node storage.
void* FireMallocAlignedNoTracking(size_t size, size_t alignment, const char*, int line) {
    char args[96]; sprintf(args, "[%I64u,%I64u,%d]", (unsigned __int64)size, (unsigned __int64)alignment, line);
    r1_call("FireMallocAlignedNoTracking", args);
    if (!size || !alignment || (alignment & (alignment - 1))) r1_unsupported("FireMallocAlignedNoTracking.arguments", args);
    void* block = _aligned_malloc(size, alignment);
    if (!block) r1_unsupported("FireMallocAlignedNoTracking.allocation_failed", args);
    return block;
}
void FireFreeAlignedNoTracking(void* block) {
    r1_call("FireFreeAlignedNoTracking", block ? "[\"non-null pointer\"]" : "[null]");
    _aligned_free(block);
}

// FLuaTypes.h owns the registry reference; StackValue::Reference supplies the public ref/pop sequence.
FLua::Value::Value() : m_pkLuaState(NULL), m_iRef(LUA_NOREF) { r1_call("FLua::Value::Value"); }
FLua::Value::Value(lua_State* state, int index) : m_pkLuaState(NULL), m_iRef(LUA_NOREF) {
    r1_call("FLua::Value::Value.stack");
    Set(state, index);
}
void FLua::Value::Set(lua_State* state, int index) {
    r1_call("FLua::Value::Set.stack");
    if (!state || lua_type(state, index) == LUA_TNONE || !lua_checkstack(state, 1))
        r1_unsupported("FLua::Value::Set.stack.arguments");
    lua_pushvalue(state, index);
    int ref = luaL_ref(state, LUA_REGISTRYINDEX);
    Unref();
    m_pkLuaState = state; m_iRef = ref;
}
FLua::Value::Value(const Value& other) : m_pkLuaState(other.m_pkLuaState), m_iRef(LUA_NOREF) {
    r1_call("FLua::Value::Value.copy");
    if (other.Push()) m_iRef = luaL_ref(m_pkLuaState, LUA_REGISTRYINDEX);
}
FLua::Value::~Value() { r1_call("FLua::Value::~Value"); Unref(); }
void FLua::Value::Unref() {
    r1_call("FLua::Value::Unref");
    if (m_pkLuaState) luaL_unref(m_pkLuaState, LUA_REGISTRYINDEX, m_iRef);
    m_pkLuaState = NULL; m_iRef = LUA_NOREF;
}
bool FLua::Value::Push() const {
    r1_call("FLua::Value::Push");
    if (!Valid()) return false;
    if (!lua_checkstack(m_pkLuaState, 1)) r1_unsupported("FLua::Value::Push.stack");
    lua_rawgeti(m_pkLuaState, LUA_REGISTRYINDEX, m_iRef);
    return true;
}
bool FLua::Table::Push() const {
    r1_call("FLua::Table::Push");
    if (!m_kLuaVal.Push()) return false;
    if (!lua_istable(GetLuaState(), -1)) r1_unsupported("FLua::Table::Push.not_table");
    return true;
}

std::wstring CvStringUtils::FromUTF8ToUTF16(const std::string& text) {
    r1_call("CvStringUtils::FromUTF8ToUTF16");
    if (text.empty()) return std::wstring();
    if (text.size() > INT_MAX) r1_unsupported("CvStringUtils::FromUTF8ToUTF16.length");
    int length = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text.data(), (int)text.size(), NULL, 0);
    if (!length) r1_unsupported("CvStringUtils::FromUTF8ToUTF16.invalid_utf8");
    std::wstring result(length, L'\0');
    if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text.data(), (int)text.size(), &result[0], length) != length)
        r1_unsupported("CvStringUtils::FromUTF8ToUTF16.convert");
    return result;
}

// Only real file-backed logging is supported; unused manager operations still refuse.
struct R1LogFile : FILogFile {
    FILE* file;
    std::wstring name;
    uint flags;
    R1LogFile(const wchar_t* filename, uint options) : file(NULL), name(filename), flags(options) { Open(); }
    ~R1LogFile() { Close(); }
    void line(const char* prefix, const char* format, va_list args) {
        r1_call("FILogFile::Msg");
        if (!file) r1_unsupported("FILogFile::Msg.closed");
        if (flags & ~uint(kDontTimeStamp | kDontFlushOnWrite)) r1_unsupported("FILogFile::Msg.flags");
        if (!(flags & kDontTimeStamp)) {
            time_t now = time(NULL); char stamp[32];
            if (!strftime(stamp, sizeof stamp, "[%H:%M:%S] ", localtime(&now)) || fputs(stamp, file) < 0)
                r1_unsupported("FILogFile::Msg.timestamp");
        }
        if (fputs(prefix, file) < 0 || vfprintf(file, format, args) < 0 || fputc('\n', file) == EOF ||
            (!(flags & kDontFlushOnWrite) && fflush(file))) r1_unsupported("FILogFile::Msg.write");
    }
    void Msg(const TCHAR* format, ...) { va_list args; va_start(args, format); line("", format, args); va_end(args); }
    void DebugMsg(const TCHAR*, ...) { r1_unsupported("FILogFile::DebugMsg"); }
    void WarningMsg(const TCHAR*, ...) { r1_unsupported("FILogFile::WarningMsg"); }
    void ErrorMsg(const TCHAR*, ...) { r1_unsupported("FILogFile::ErrorMsg"); }
    void SetFlags(uint value) { r1_call("FILogFile::SetFlags"); flags = value; }
    uint GetFlags() const { r1_call("FILogFile::GetFlags"); return flags; }
    void SetBufSize(int) { r1_unsupported("FILogFile::SetBufSize"); }
    LPCWSTR GetFileName() const { r1_call("FILogFile::GetFileName"); return name.c_str(); }
    void Close() {
        r1_call("FILogFile::Close");
        if (file && fclose(file)) r1_unsupported("FILogFile::Close.io");
        file = NULL;
    }
    void Open() {
        r1_call("FILogFile::Open");
        if (file) return;
        wchar_t journal[32768];
        DWORD size = GetEnvironmentVariableW(L"CIV5_R1_JOURNAL", journal, 32768);
        if (!size || size >= 32768 || name.empty() || name == L"." || name == L".." ||
            name.find_first_of(L"\\/:*") != std::wstring::npos) r1_unsupported("FILogFile::Open.path");
        std::wstring path(journal);
        size_t slash = path.find_last_of(L"\\/");
        if (slash == std::wstring::npos) r1_unsupported("FILogFile::Open.directory");
        path = path.substr(0, slash + 1) + name;
        file = _wfopen(path.c_str(), L"ab");
        if (!file) r1_unsupported("FILogFile::Open.io");
    }
    void Archive(LPCWSTR) { r1_unsupported("FILogFile::Archive"); }
};
struct R1LogMgr : FILogFileMgr {
    std::map<std::wstring, R1LogFile*> logs;
    ~R1LogMgr() {
        for (std::map<std::wstring, R1LogFile*>::iterator i = logs.begin(); i != logs.end(); ++i) delete i->second;
    }
    void EnableLogging() { r1_unsupported("FILogFileMgr::EnableLogging"); }
    void DisableLogging() { r1_unsupported("FILogFileMgr::DisableLogging"); }
    FILogFile* GetLog(LPCWSTR name, uint flags, const TCHAR* title) {
        r1_call("FILogFileMgr::GetLog");
        if (!name || title) r1_unsupported("FILogFileMgr::GetLog.arguments");
        R1LogFile*& log = logs[name];
        if (!log) log = new R1LogFile(name, flags);
        return log;
    }
    FILogFile* GetLog(LPCSTR name, uint flags, const TCHAR* title) {
        wchar_t wide[MAX_PATH];
        if (!name || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, name, -1, wide, MAX_PATH))
            r1_unsupported("FILogFileMgr::GetLog.filename");
        return GetLog(wide, flags, title);
    }
    bool DeleteLog(FILogFile*) { r1_unsupported("FILogFileMgr::DeleteLog"); }
    bool DeleteLog(LPCWSTR) { r1_unsupported("FILogFileMgr::DeleteLog"); }
    bool IsLoggingEnabled() { r1_unsupported("FILogFileMgr::IsLoggingEnabled"); }
};
static R1LogMgr* localLogManager = NULL;
extern "C" __declspec(dllexport) FILogFileMgr* r1_log_manager() {
    if (!localLogManager) localLogManager = new R1LogMgr;
    return localLogManager;
}
void r1_close_logs() { delete localLogManager; localLogManager = NULL; }
FILogFileMgr& FILogFileMgr::GetInstance() {
    r1_call("FILogFileMgr::GetInstance");
    // Keep embedding logs in the core until after VP's DllMain has written its shutdown line.
    typedef FILogFileMgr* (*Manager)();
    HMODULE core = GetModuleHandleA("civ5core64.dll");
    Manager manager = core ? (Manager)GetProcAddress(core, "r1_log_manager") : NULL;
    return *(manager ? manager() : r1_log_manager());
}

FCriticalSection::FCriticalSection() { r1_call("FCriticalSection::FCriticalSection"); InitializeCriticalSection(&m_kCriticalSection); }
FCriticalSection::~FCriticalSection() { r1_call("FCriticalSection::~FCriticalSection"); DeleteCriticalSection(&m_kCriticalSection); }
void FCriticalSection::Enter() { r1_call("FCriticalSection::Enter"); EnterCriticalSection(&m_kCriticalSection); }
void FCriticalSection::Leave() { r1_call("FCriticalSection::Leave"); LeaveCriticalSection(&m_kCriticalSection); }
bool FCriticalSection::Try() { r1_call("FCriticalSection::Try"); return TryEnterCriticalSection(&m_kCriticalSection) != 0; }

FStringA::FStringAData* FStringA_GetStringInitData() {
    r1_call("FStringA_GetStringInitData");
    static struct { FStringA::FStringAData header; char data[1]; } empty = { {0, 0, 0, 1}, {0} };
    return &empty.header;
}
FStringW::FStringWData* FStringW_GetStringInitData() {
    r1_call("FStringW_GetStringInitData");
    static struct { FStringW::FStringWData header; wchar_t data[1]; } empty = { {0, 0, 0, 1}, {0} };
    return &empty.header;
}

__int64 FTimer::m_qMark = 0;
__int64 FTimer::m_qRate = 0;
double FTimer::m_fFreq = 0;
double FTimer::Read(__int64 offset) {
    r1_call("FTimer::Read", offset ? "[\"counter offset\"]" : "[0]");
    LARGE_INTEGER now, rate;
    if (!QueryPerformanceCounter(&now) || !QueryPerformanceFrequency(&rate) || rate.QuadPart <= 0)
        r1_unsupported("FTimer::Read.QueryPerformanceCounter");
    if (!m_qRate) { m_qMark = now.QuadPart; m_qRate = rate.QuadPart; m_fFreq = 1.0 / m_qRate; }
    return (now.QuadPart - (offset ? offset : m_qMark)) * m_fFreq;
}

FCRC g_CRC32;
FCRC::FCRC(dword polynomial) : m_polynomial(polynomial), m_magic(0) {
    r1_call("FCRC::FCRC");
    // m_magic is unused by Calc; the other CRC operations remain abort-only.
    for (unsigned i = 0; i < 256; ++i) {
        dword crc = i;
        for (int bit = 0; bit < 8; ++bit) crc = (crc >> 1) ^ ((crc & 1) ? polynomial : 0);
        m_table[i] = crc;
    }
}

// Both owning STL containers are initialized/destroyed by the compiler.
FAutoArchive::FAutoArchive() { r1_call("FAutoArchive::FAutoArchive"); }
FAutoArchive::~FAutoArchive() { r1_call("FAutoArchive::~FAutoArchive"); }
void FAutoArchive::reset() {
    r1_call("FAutoArchive::reset");
    // FAutoVariable/FAutoVector::reset reset values and their commands, preserving registration.
    for (size_t i = 0; i < m_contents.size(); ++i) m_contents[i]->reset();
    m_deltas.clear();
}
void FAutoArchive::clearDelta() {
    r1_call("FAutoArchive::clearDelta");
    for (std::set<FAutoVariableBase*>::iterator i = m_deltas.begin(); i != m_deltas.end(); ++i) (*i)->clearDelta();
    m_deltas.clear();
}
FCRC::~FCRC() {} // owns only its inline table
dword FCRC::Calc(const void* buffer, int size, dword crc) const {
    if (size < 0 || (!buffer && size)) r1_unsupported("FCRC::Calc.invalid_buffer");
    r1_call("FCRC::Calc");
    const byte* data = static_cast<const byte*>(buffer);
    for (int i = 0; i < size; ++i) crc = (crc >> 8) ^ m_table[(crc ^ data[i]) & 255];
    return crc; // FCrc32.h specifies the uncomplemented, chainable accumulator.
}
