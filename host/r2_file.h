// R2 legacy import: CvGame::readSaveGameDB writes only the current run's embedded database.
#include <FireWorks/FIFile.h>
struct R2CacheFile : FIFile {
    FILE* file;
    explicit R2CacheFile(const wchar_t* path) : file(_wfopen(path, L"wb")) {
        if (!file) r1_unsupported("FIFileSystem::Create.io");
    }
    ~R2CacheFile() { Close(); }
    FileErr Close() override {
        r1_call("FIFile::Close");
        if (file && fclose(file)) r1_unsupported("FIFile::Close.io");
        file = NULL; return FILE_OK;
    }
    uint Write(const void* data, uint bytes) override {
        r1_call("FIFile::Write");
        if (!file || (!data && bytes)) r1_unsupported("FIFile::Write.closed_or_null");
        if (fwrite(data, 1, bytes, file) != bytes) r1_unsupported("FIFile::Write.short_write");
        return bytes;
    }
#define R2_FILE_REFUSE(T, NAME, ARGS) T NAME ARGS override { r1_unsupported("FIFile::" #NAME); }
    R2_FILE_REFUSE(FileErr, Open, (const char*, OpenMode, dword, uint))
    R2_FILE_REFUSE(FileErr, Open, (const wchar*, OpenMode, dword, uint))
    R2_FILE_REFUSE(const wchar_t*, GetFileName, ())
    R2_FILE_REFUSE(byte*, GetViewCaret, () const)
    R2_FILE_REFUSE(byte*, GetViewEnd, () const)
    R2_FILE_REFUSE(byte*, GetViewPtr, () const)
    R2_FILE_REFUSE(uint, GetLength, () const)
    R2_FILE_REFUSE(void, SetLength, (uint))
    R2_FILE_REFUSE(bool, IsOpen, () const)
    R2_FILE_REFUSE(bool, IsMapped, () const)
    R2_FILE_REFUSE(uint, Seek, (long, SeekMode))
    R2_FILE_REFUSE(uint, SeekToBegin, ())
    R2_FILE_REFUSE(uint, SeekToEnd, ())
    R2_FILE_REFUSE(uint, GetPosition, ())
    R2_FILE_REFUSE(void, Rewind, ())
    R2_FILE_REFUSE(bool, IsEOF, ())
    R2_FILE_REFUSE(uint, Read, (void*, uint))
    R2_FILE_REFUSE(uint, Flush, ())
#undef R2_FILE_REFUSE
};
struct R2CacheFileSystem : FIFileSystem {
    FIFile* Create(const wchar* name, FIFile::OpenMode mode, dword flags, uint buffer) override {
        r1_call("FIFileSystem::Create.cache");
        if (!name || mode != FIFile::modeWrite || flags != FFILE_FLAG_DEFAULT || buffer != FFILE_DEFAULT_BUFFER_SIZE)
            r1_unsupported("FIFileSystem::Create.profile");
        wchar_t journal[32768], actual[32768], expected[32768];
        DWORD size = GetEnvironmentVariableW(L"CIV5_R1_JOURNAL", journal, 32768);
        if (!size || size >= 32768) r1_unsupported("FIFileSystem::Create.journal");
        std::wstring target(journal); size_t slash = target.find_last_of(L"\\/");
        if (slash == std::wstring::npos) r1_unsupported("FIFileSystem::Create.directory");
        target = target.substr(0, slash + 1) + L"Civ5SavedGameDatabase.db";
        DWORD a = GetFullPathNameW(name, 32768, actual, NULL), b = GetFullPathNameW(target.c_str(), 32768, expected, NULL);
        if (!a || a >= 32768 || !b || b >= 32768 || _wcsicmp(actual, expected))
            r1_unsupported("FIFileSystem::Create.path");
        return new R2CacheFile(actual);
    }
#define R2_FS_REFUSE(T, NAME, ARGS) T NAME ARGS override { r1_unsupported("FIFileSystem::" #NAME); }
    R2_FS_REFUSE(FIFile*, Create, (const char*, FIFile::OpenMode, dword, uint))
    R2_FS_REFUSE(FileErr, Delete, (const char*))
    R2_FS_REFUSE(FileErr, Delete, (const wchar*))
    R2_FS_REFUSE(FileErr, ReadAll, (const char*, byte**, size_t*, dword))
    R2_FS_REFUSE(FileErr, ReadAll, (const wchar*, byte**, size_t*, dword))
    R2_FS_REFUSE(FileErr, ReadAll, (const char*, byte**, size_t*, dword, FIFile::Allocator&))
    R2_FS_REFUSE(FileErr, ReadAll, (const wchar*, byte**, size_t*, dword, FIFile::Allocator&))
    R2_FS_REFUSE(bool, Exist, (const char*))
    R2_FS_REFUSE(bool, Exist, (const wchar*))
    R2_FS_REFUSE(uint, GetLength, (const char*))
    R2_FS_REFUSE(uint, GetLength, (const wchar*))
    R2_FS_REFUSE(FFileTimestamp, GetLastWriteTime, (const char*))
    R2_FS_REFUSE(bool, IsFileCatalogEnabled, ())
    R2_FS_REFUSE(FFileErrorHandler*, GetErrorHandler, ())
#undef R2_FS_REFUSE
};
FIFileSystem& FIFileSystem::GetInstance() {
    r1_call("FIFileSystem::GetInstance");
    static R2CacheFileSystem system;
    return system;
}
