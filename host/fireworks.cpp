/*  The FireWorks services the game exe exports and the DLL's copy of FireWorks resolves by name with
    GetProcAddress(GetModuleHandle(NULL), ...) during its static initialisation. Thirteen names are asked for
    (checked against the strings in the DLL); the rest of the exe's exports are not. */
#include "CvGameCoreDLLPCH.h"
#include <FireWorks/FTempHeap.h>
#include <FireWorks/FIFile.h>
#include <FireWorks/FMemHooks.h>
#include <FireWorks/FString.h>
#include <cstdio>
#include <ctime>
#include <string>
#include <map>

extern std::string g_logDir;                        // set by main before the DLL is loaded

// host.def exports these under the exe's names: the DLL-mode FireWorks object linked into this exe has stubs
// under the real names, and the headers declare some of them with C++ linkage
#define HOSTEXPORT(name) extern "C"
#define EXPORT extern "C"

// ---- temp heap: the real TempHeap class lives in the prebuilt FireWorks object; it only needs memory
static TempHeap g_tempHeap;
HOSTEXPORT(GetTempHeap) TempHeap* HostGetTempHeap() {
    static bool started = false;
    if (!started) {
        const uint bytes = 64 << 20;                // ponytail: 64 MB, raise if the DLL asserts on exhaustion
        g_tempHeap.Startup(bytes, (byte*)malloc(bytes));
        started = true;
    }
    return &g_tempHeap;
}

// ---- small block allocator: absent, so the DLL keeps every allocation on its own heap
HOSTEXPORT(GetSmallObjectAllocator) void* HostGetSmallObjectAllocator(bool) { return NULL; }
HOSTEXPORT(FSBAAllocate) void* HostFSBAAllocate(size_t n) { return malloc(n); }
HOSTEXPORT(FSBADeallocate) bool HostFSBADeallocate(void*) { return false; }
HOSTEXPORT(FSBADisable) void HostFSBADisable(bool) {}
HOSTEXPORT(FSBAIsDisabled) bool HostFSBAIsDisabled() { return true; }
HOSTEXPORT(FSBAIsSmallBlock) bool HostFSBAIsSmallBlock(void*, size_t&) { return false; }
HOSTEXPORT(FSBAHasAllocatorForSize) bool HostFSBAHasAllocatorForSize(size_t) { return false; }
HOSTEXPORT(FSBAGetMaxAllocatorSize) size_t HostFSBAGetMaxAllocatorSize() { return 0; }
HOSTEXPORT(FSBAPreventCreation) bool HostFSBAPreventCreation(bool) { return true; }

// ---- the shared data block every empty FString points at (header + terminator, marked fixed)
static struct { int alloc, length; USHORT locked, fixed; char data[4]; } g_emptyA = { 0, 0, 0, 1, "" };
static struct { int alloc, length; USHORT locked, fixed; wchar_t data[2]; } g_emptyW = { 0, 0, 0, 1, L"" };
HOSTEXPORT(FStringA_GetStringInitData) void* HostFStringA_GetStringInitData() { return &g_emptyA; }
HOSTEXPORT(FStringW_GetStringInitData) void* HostFStringW_GetStringInitData() { return &g_emptyW; }

// ---- log files: one text file per name under g_logDir, like the game's Logs folder
struct LogFile : FILogFile {
    FILE* f;
    uint flags;
    std::wstring name;
    LogFile(const std::wstring& n, uint fl) : f(NULL), flags(fl), name(n) { Open(); }
    void line(const char* prefix, const TCHAR* format, va_list args) {
        if (!f) return;
        if (!(flags & kDontTimeStamp)) {
            time_t t = time(NULL);
            char stamp[32];
            strftime(stamp, sizeof stamp, "[%H:%M:%S] ", localtime(&t));
            fputs(stamp, f);
        }
        fputs(prefix, f);
        vfprintf(f, format, args);
        fputc('\n', f);
        if (!(flags & kDontFlushOnWrite)) fflush(f);
    }
    void Msg(const TCHAR* format, ...) override { va_list a; va_start(a, format); line("", format, a); va_end(a); }
    void DebugMsg(const TCHAR* format, ...) override { va_list a; va_start(a, format); line("DBG: ", format, a); va_end(a); }
    void WarningMsg(const TCHAR* format, ...) override { va_list a; va_start(a, format); line("WRN: ", format, a); va_end(a); }
    void ErrorMsg(const TCHAR* format, ...) override { va_list a; va_start(a, format); line("ERR: ", format, a); va_end(a); }
    void SetFlags(uint uiFlags) override { flags = uiFlags; }
    uint GetFlags() const override { return flags; }
    void SetBufSize(int) override {}
    LPCWSTR GetFileName() const override { return name.c_str(); }
    void Close() override { if (f) fclose(f); f = NULL; }
    void Open() override { if (!f) f = _wfopen((std::wstring(g_logDir.begin(), g_logDir.end()) + L"\\" + name).c_str(), L"a"); }
    void Archive(LPCWSTR) override {}
};

struct LogMgr : FILogFileMgr {
    std::map<std::wstring, LogFile*> logs;
    bool enabled;
    LogMgr() : enabled(true) {}
    void EnableLogging() override { enabled = true; }
    void DisableLogging() override { enabled = false; }
    FILogFile* GetLog(LPCWSTR name, uint flags, const TCHAR*) override {
        LogFile*& log = logs[name];
        if (!log) log = new LogFile(name, flags);
        return log;
    }
    FILogFile* GetLog(LPCSTR name, uint flags, const TCHAR* title) override {
        return GetLog(std::wstring(name, name + strlen(name)).c_str(), flags, title);
    }
    bool DeleteLog(FILogFile* log) override { return log ? DeleteLog(log->GetFileName()) : false; }
    bool DeleteLog(LPCWSTR name) override {
        std::map<std::wstring, LogFile*>::iterator it = logs.find(name);
        if (it == logs.end()) return false;
        delete it->second;
        logs.erase(it);
        return true;
    }
    bool IsLoggingEnabled() override { return enabled; }
};
static LogMgr& g_logs = *new LogMgr;                // never destroyed: the DLL still logs from DllMain at process exit
EXPORT FILogFileMgr* GetLogFileMgr() { return &g_logs; }
EXPORT FILogFileMgr* PeekLogFileMgr() { return &g_logs; }

// ---- file system: nothing yet; every call says "not found" so that the first real use shows up
struct FileSystem : FIFileSystem {
    FIFile* Create(const char*, FIFile::OpenMode, dword, uint) override { return NULL; }
    FIFile* Create(const wchar*, FIFile::OpenMode, dword, uint) override { return NULL; }
    FileErr Delete(const char*) override { return FILE_NOTFOUND; }
    FileErr Delete(const wchar*) override { return FILE_NOTFOUND; }
    FileErr ReadAll(const char*, byte**, size_t*, dword) override { return FILE_NOTFOUND; }
    FileErr ReadAll(const wchar*, byte**, size_t*, dword) override { return FILE_NOTFOUND; }
    FileErr ReadAll(const char*, byte**, size_t*, dword, FIFile::Allocator&) override { return FILE_NOTFOUND; }
    FileErr ReadAll(const wchar*, byte**, size_t*, dword, FIFile::Allocator&) override { return FILE_NOTFOUND; }
    bool Exist(const char*) override { return false; }
    bool Exist(const wchar*) override { return false; }
    uint GetLength(const char*) override { return 0; }
    uint GetLength(const wchar*) override { return 0; }
    FFileTimestamp GetLastWriteTime(const char*) override { return FFileTimestamp(); }
    bool IsFileCatalogEnabled() override { return false; }
    FFileErrorHandler* GetErrorHandler() override { return NULL; }
};
static FileSystem g_files;
EXPORT FIFileSystem* GetFileSystemMgr() { return &g_files; }
