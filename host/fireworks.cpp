/*  The FireWorks services the game exe exports and the DLL's copy of FireWorks resolves by name with
    GetProcAddress(GetModuleHandle(NULL), ...) during its static initialisation. Thirteen names are asked for
    (checked against the strings in the DLL); the rest of the exe's exports are not. */
#ifdef CIV5_HOST_X64
#include "fireworks_x64.h"
#else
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

// ---- file system: plain stdio files (no mapping, no catalog); who deletes what FIFile::Create returns is the caller
struct File : FIFile {
    FILE* f;
    std::wstring name;
    File() : f(NULL) {}
    ~File() { Close(); }
    FileErr Open(const char* n, OpenMode mode, dword, uint) override { return Open(std::wstring(n, n + strlen(n)).c_str(), mode, 0, 0); }
    FileErr Open(const wchar* n, OpenMode mode, dword, uint) override {
        Close();
        name = n;
        f = _wfopen(n, mode == modeRead ? L"rb" : mode == modeWrite ? L"wb" : L"r+b");
        return f ? FILE_OK : FILE_NOTFOUND;
    }
    FileErr Close() override { if (f) fclose(f); f = NULL; return FILE_OK; }
    const wchar_t* GetFileName() override { return name.c_str(); }
    byte* GetViewCaret() const override { return NULL; }
    byte* GetViewEnd() const override { return NULL; }
    byte* GetViewPtr() const override { return NULL; }
    uint GetLength() const override { if (!f) return 0; long at = ftell(f); fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, at, SEEK_SET); return n; }
    void SetLength(uint) override {}
    bool IsOpen() const override { return f != NULL; }
    bool IsMapped() const override { return false; }
    uint Seek(long off, SeekMode origin) override { if (f) fseek(f, off, origin == begin ? SEEK_SET : origin == current ? SEEK_CUR : SEEK_END); return GetPosition(); }
    uint SeekToBegin() override { return Seek(0, begin); }
    uint SeekToEnd() override { return Seek(0, end); }
    uint GetPosition() override { return f ? ftell(f) : 0; }
    void Rewind() override { SeekToBegin(); }
    bool IsEOF() override { return !f || feof(f); }
    uint Read(void* p, uint n) override { return f ? fread(p, 1, n, f) : 0; }
    uint Write(const void* p, uint n) override { return f ? fwrite(p, 1, n, f) : 0; }
    uint Flush() override { if (f) fflush(f); return 0; }
};

struct FileSystem : FIFileSystem {
    FIFile* Create(const char* n, FIFile::OpenMode mode, dword, uint) override {
        File* file = new File;
        if (n && file->Open(n, mode, 0, 0) != FILE_OK) { delete file; return NULL; }
        return file;
    }
    FIFile* Create(const wchar* n, FIFile::OpenMode mode, dword, uint) override {
        File* file = new File;
        if (n && file->Open(n, mode, 0, 0) != FILE_OK) { delete file; return NULL; }
        return file;
    }
    FileErr Delete(const char* n) override { return remove(n) == 0 ? FILE_OK : FILE_NOTFOUND; }
    FileErr Delete(const wchar* n) override { return _wremove(n) == 0 ? FILE_OK : FILE_NOTFOUND; }
    FileErr ReadAll(const char* n, byte** out, size_t* size, dword) override { return ReadAll(std::wstring(n, n + strlen(n)).c_str(), out, size, 0); }
    FileErr ReadAll(const wchar* n, byte** out, size_t* size, dword) override {
        File file;
        if (file.Open(n, FIFile::modeRead, 0, 0) != FILE_OK) return FILE_NOTFOUND;
        *size = file.GetLength();
        *out = new byte[*size + 1];
        file.Read(*out, *size);
        (*out)[*size] = 0;
        return FILE_OK;
    }
    FileErr ReadAll(const char* n, byte** out, size_t* size, dword, FIFile::Allocator& alloc) override { return ReadAll(std::wstring(n, n + strlen(n)).c_str(), out, size, 0, alloc); }
    FileErr ReadAll(const wchar* n, byte** out, size_t* size, dword, FIFile::Allocator& alloc) override {
        File file;
        if (file.Open(n, FIFile::modeRead, 0, 0) != FILE_OK) return FILE_NOTFOUND;
        *size = file.GetLength();
        *out = alloc.Allocate(*size + 1);
        file.Read(*out, *size);
        (*out)[*size] = 0;
        return FILE_OK;
    }
    bool Exist(const char* n) override { return GetFileAttributesA(n) != INVALID_FILE_ATTRIBUTES; }
    bool Exist(const wchar* n) override { return GetFileAttributesW(n) != INVALID_FILE_ATTRIBUTES; }
    uint GetLength(const char* n) override { File file; return file.Open(n, FIFile::modeRead, 0, 0) == FILE_OK ? file.GetLength() : 0; }
    uint GetLength(const wchar* n) override { File file; return file.Open(n, FIFile::modeRead, 0, 0) == FILE_OK ? file.GetLength() : 0; }
    FFileTimestamp GetLastWriteTime(const char*) override { return FFileTimestamp(); }
    bool IsFileCatalogEnabled() override { return false; }
    FFileErrorHandler* GetErrorHandler() override { return NULL; }
};
static FileSystem g_files;
EXPORT FIFileSystem* GetFileSystemMgr() { return &g_files; }
#endif
