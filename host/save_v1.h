// Included by save.cpp on AMD64 only. Wire contract: save_format.md.
#include <wincrypt.h>
#include <psapi.h>
#include <stdexcept>
#include <map>
#include "save_history.h"

static std::map<std::string, std::string> runtimeSaveIdentity;
static bool loadedRuntimeSave = false;
static std::string runtimeSaveParent;
static unsigned runtimeSaveVersion = 2;
static HMODULE runtimeSaveModule = NULL;

void configureRuntimeSaveVersion(unsigned version) { runtimeSaveVersion = version; }

struct RuntimeSaveMode {
    typedef void (*SetMode)(bool);
    SetMode mode;
    explicit RuntimeSaveMode(unsigned version) : mode(NULL) {
        if (version == 2) {
            mode = (SetMode)GetProcAddress(runtimeSaveModule, "Civ5RuntimeSaveMode");
            if (!mode) throw std::runtime_error("runtime save v2 native export unavailable");
            mode(true);
        }
    }
    ~RuntimeSaveMode() { if (mode) mode(false); }
};
static void validateRuntimeSavePublication(const std::vector<unsigned char>& bytes);

class SaveSha256 {
    HCRYPTPROV provider;
    HCRYPTHASH hash;
public:
    SaveSha256() : provider(0), hash(0) {
        if (!CryptAcquireContextA(&provider, NULL, NULL, PROV_RSA_AES, CRYPT_VERIFYCONTEXT))
            throw std::runtime_error("save SHA256 provider unavailable");
        if (!CryptCreateHash(provider, CALG_SHA_256, 0, 0, &hash)) {
            CryptReleaseContext(provider, 0);
            throw std::runtime_error("save SHA256 initialization failed");
        }
    }
    ~SaveSha256() { CryptDestroyHash(hash); CryptReleaseContext(provider, 0); }
    void add(const void* bytes, size_t size) {
        if (size > UINT_MAX || !CryptHashData(hash, (const BYTE*)bytes, (DWORD)size, 0))
            throw std::runtime_error("save SHA256 update failed");
    }
    std::string finish() {
        BYTE bytes[32]; DWORD size = sizeof bytes;
        if (!CryptGetHashParam(hash, HP_HASHVAL, bytes, &size, 0) || size != sizeof bytes)
            throw std::runtime_error("save SHA256 result failed");
        char text[65];
        for (unsigned i = 0; i < sizeof bytes; ++i) sprintf(text + i * 2, "%02x", bytes[i]);
        return text;
    }
private:
    SaveSha256(const SaveSha256&);
    SaveSha256& operator=(const SaveSha256&);
};

static std::string saveBytesHash(const void* data, size_t size) {
    SaveSha256 hash; hash.add(data, size); return hash.finish();
}

static std::string saveFileHash(const char* path) {
    SaveSha256 hash;
    FILE* f = fopen(path, "rb");
    if (!f) throw std::runtime_error(std::string("cannot hash save input: ") + path);
    try {
        unsigned char bytes[65536]; size_t n;
        while ((n = fread(bytes, 1, sizeof bytes, f)) != 0) hash.add(bytes, n);
        bool ok = !ferror(f); int closed = fclose(f); f = NULL;
        if (!ok || closed) throw std::runtime_error("save input hash read failed");
        return hash.finish();
    } catch (...) { if (f) fclose(f); throw; }
}

static HMODULE runtimeSaveDependency(const char* name) {
    HMODULE module = GetModuleHandleA(name);
    if (module) return module;
    // An embedding caller need not have the DLL's VC90 activation context.
    HMODULE modules[1024]; DWORD bytes = 0;
    if (!EnumProcessModules(GetCurrentProcess(), modules, sizeof modules, &bytes) || bytes > sizeof modules)
        throw std::runtime_error("cannot enumerate loaded save runtime dependencies");
    for (unsigned i = 0; i < bytes / sizeof modules[0]; ++i) {
        char path[MAX_PATH]; DWORD n = GetModuleFileNameA(modules[i], path, MAX_PATH);
        if (!n || n >= MAX_PATH) throw std::runtime_error("cannot identify loaded runtime dependency");
        const char* file = strrchr(path, '\\'); file = file ? file + 1 : path;
        if (_stricmp(file, name)) continue;
        if (module) throw std::runtime_error("ambiguous loaded save runtime dependency");
        module = modules[i];
    }
    return module;
}

bool prepareRuntimeSave(const char* executable, const char* dll, const char* db,
                        const char* text, const char* fixture, const char* mods, std::string& error) {
    try {
        loadedRuntimeSave = false;
        runtimeSaveParent.clear();
        runtimeSaveIdentity.clear();
        runtimeSaveModule = GetModuleHandleA(dll);
        runtimeSaveIdentity["runtime_version"] = "civ5-x64-save-v1";
        runtimeSaveIdentity["host_sha256"] = saveFileHash(executable);
        runtimeSaveIdentity["dll_sha256"] = saveFileHash(dll);
        runtimeSaveIdentity["db_sha256"] = saveFileHash(db);
        runtimeSaveIdentity["text_sha256"] = saveFileHash(text);
        runtimeSaveIdentity["fixture_sha256"] = saveFileHash(fixture);
        std::string bundle = "civ5-x64-save-v1\n" + runtimeSaveIdentity["host_sha256"] + "\n" + runtimeSaveIdentity["dll_sha256"];
        std::string directory(executable); directory.erase(directory.find_last_of("\\/") + 1);
        const char* libraries[] = {"r1_sqlite.dll", "r1_lua.dll", "zlib1.dll", "MSVCR90.dll", "MSVCP90.dll"};
        for (unsigned i = 0; i < sizeof libraries / sizeof *libraries; ++i) {
            char path[MAX_PATH];
            HMODULE module = runtimeSaveDependency(libraries[i]);
            if (module) {
                DWORD n = GetModuleFileNameA(module, path, MAX_PATH);
                if (!n || n >= MAX_PATH) throw std::runtime_error("cannot identify runtime library");
                bundle += "\n" + saveFileHash(path);
            } else {
                bundle += "\n" + saveFileHash((directory + libraries[i]).c_str());
            }
        }
        runtimeSaveIdentity["runtime_sha256"] = saveBytesHash(bundle.data(), bundle.size());
        runtimeSaveIdentity["rules"] = "VP-5.4.6-43;dll-sha256=" + runtimeSaveIdentity["dll_sha256"];
        runtimeSaveIdentity["mods"] = "modded.db-sha256=" + runtimeSaveIdentity["db_sha256"] + ";gameplay-lua=unsupported";
        if (*mods) runtimeSaveIdentity["mods"] += ";activated-registry-sha256=" + saveFileHash(mods);
        return true;
    } catch (const std::exception& e) { error = e.what(); return false; }
}

struct RuntimeSaveStream : FDataStream {
    std::vector<unsigned char> bytes;
    unsigned WriteIt(unsigned n, const void* data) override {
        if (n > kMaxGameData - bytes.size()) throw std::runtime_error("runtime save exceeds 256 MB inflated");
        const unsigned char* p = (const unsigned char*)data;
        if (n) bytes.insert(bytes.end(), p, p + n);
        return n;
    }
    unsigned ReadIt(unsigned, void*) override { throw std::runtime_error("runtime save stream is write-only"); }
    void Skip(unsigned) override { throw std::runtime_error("runtime save stream cannot skip"); }
    void Rewind() override { throw std::runtime_error("runtime save stream cannot rewind"); }
    void FastFwd() override { throw std::runtime_error("runtime save stream cannot seek"); }
    bool AtEnd() const override { return true; }
    unsigned GetPosition() const override { return (unsigned)bytes.size(); }
    unsigned GetEOF() const override { return (unsigned)bytes.size(); }
    unsigned GetBytesUsed() const override { return (unsigned)bytes.size(); }
    unsigned GetSizeLeft() const override { return 0; }
    void RaiseException(std::exception& e) const override { throw std::runtime_error(e.what()); }
};

static void saveU32(std::vector<unsigned char>& bytes, unsigned n) {
    for (unsigned i = 0; i < 4; ++i) bytes.push_back((unsigned char)(n >> (8 * i)));
}

static void saveString(std::vector<unsigned char>& bytes, const std::string& value) {
    if (value.empty() || value.size() > 4096) throw std::runtime_error("runtime save header string out of bounds");
    saveU32(bytes, (unsigned)value.size()); bytes.insert(bytes.end(), value.begin(), value.end());
}

// A finished zlib stream gives our format a checksum and an unambiguous end, unlike legacy sync-flush saves.
static std::vector<unsigned char> compressRuntimeSave(const std::vector<unsigned char>& raw) {
    HMODULE z = LoadLibraryA("zlib1.dll");
    int (*compress)(unsigned char*, unsigned long*, const unsigned char*, unsigned long, int) = z ?
        (int (*)(unsigned char*, unsigned long*, const unsigned char*, unsigned long, int))GetProcAddress(z, "compress2") : NULL;
    if (!compress) { if (z) FreeLibrary(z); throw std::runtime_error("runtime save zlib compressor unavailable"); }
    unsigned long size = (unsigned long)(raw.size() + raw.size() / 1000 + 64);
    std::vector<unsigned char> compressed(size);
    int result = compress(&compressed[0], &size, &raw[0], (unsigned long)raw.size(), 6);
    FreeLibrary(z);
    if (result || size > kMaxSave - 65536) throw std::runtime_error("runtime save compression failed or exceeds 64 MB");
    compressed.resize(size); return compressed;
}

static void inflateRuntimeSave(const unsigned char* data, unsigned size, unsigned rawSize,
                               std::vector<unsigned char>& raw) {
    HMODULE z = LoadLibraryA("zlib1.dll");
    int (*init)(z_stream*, const char*, int) = z ? (int (*)(z_stream*, const char*, int))GetProcAddress(z, "inflateInit_") : NULL;
    int (*run)(z_stream*, int) = z ? (int (*)(z_stream*, int))GetProcAddress(z, "inflate") : NULL;
    int (*done)(z_stream*) = z ? (int (*)(z_stream*))GetProcAddress(z, "inflateEnd") : NULL;
    if (!init || !run || !done) { if (z) FreeLibrary(z); throw std::runtime_error("runtime save zlib inflater unavailable"); }
    raw.resize(rawSize); z_stream s = {};
    s.next_in = data; s.avail_in = size; s.next_out = &raw[0]; s.avail_out = rawSize;
    int result = init(&s, "1.2.3", sizeof s);
    if (result) { FreeLibrary(z); throw std::runtime_error("runtime save inflateInit failed"); }
    result = run(&s, 4); // Z_FINISH
    bool valid = result == 1 && s.total_in == size && s.total_out == rawSize;
    int ended = done(&s); FreeLibrary(z);
    if (!valid || ended) throw std::runtime_error("runtime save corrupt zlib stream or length");
}

static bool retainFailedPrivateSave=false;
static void writeNewRuntimeSave(const char* path, const std::vector<unsigned char>& bytes) {
    std::string temporary = std::string(path) + ".tmp";
    HANDLE file = CreateFileA(temporary.c_str(), GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) throw std::runtime_error("cannot create runtime save temporary file");
    DWORD written = 0;
    bool ok = WriteFile(file, &bytes[0], (DWORD)bytes.size(), &written, NULL) && written == bytes.size();
    if (ok) ok = FlushFileBuffers(file) != FALSE;
    if (!CloseHandle(file)) ok = false;
    if (ok) ok = MoveFileExA(temporary.c_str(), path, MOVEFILE_WRITE_THROUGH) != FALSE;
    if (!ok) {
        if(!retainFailedPrivateSave) DeleteFileA(temporary.c_str());
        throw std::runtime_error("runtime save write/flush/publish failed (destination must be new)");
    }
}

bool writeRuntimeSave(ICvGameContext1* ctx, const char* path, std::string& error, int completedAITurn) {
    try {
        RuntimeSaveMode nativeMode(runtimeSaveVersion);
        if (runtimeSaveIdentity.size() != 9) throw std::runtime_error("runtime save identity unavailable");
        ICvGame1* game = ctx->GetGame();
        int turn = game->GetGameTurn(), player = game->GetActivePlayer();
        if (turn < 0 || player < 0 || player >= MAX_PLAYERS)
            throw std::runtime_error("runtime save checkpoint is invalid");
        if (completedAITurn >= 0) {
            // The caller certifies TURN_END checks; Update has handed the next round to a real AI player.
            if (completedAITurn != turn || turn == 0 || game->GetNumGameTurnActive() != 1)
                throw std::runtime_error("runtime save requires a completed AI round");
            int activeCount = 0;
            for (int p = 0; p < MAX_PLAYERS; ++p) {
                ICvPlayer1* participant = game->GetPlayer((PlayerTypes)p);
                bool alive = participant->IsAlive(), active = participant->IsTurnActive();
                bool invalid = (alive && participant->IsHuman()) || (active && !alive);
                if (active) ++activeCount;
                participant->Destroy();
                if (invalid) throw std::runtime_error("runtime save AI boundary has an invalid participant");
            }
            if (activeCount != 1) throw std::runtime_error("runtime save AI turn-active count disagrees");
        } else {
            ICvPlayer1* active = game->GetPlayer((PlayerTypes)player);
            bool ready = active->IsTurnActive(); active->Destroy();
            if (!ready) throw std::runtime_error("runtime save requires an active player checkpoint");
        }
        RuntimeSaveStream s;
        ctx->GetPreGame()->write(s);
        unsigned preSize = s.GetPosition();
        game->Write(s); ctx->GetMap()->Write(s);
        for (int t = 0; t < MAX_TEAMS; ++t) ctx->GetTeam((TeamTypes)t)->Write(s);
        for (int p = 0; p < MAX_PLAYERS; ++p) game->GetPlayer((PlayerTypes)p)->Write(s);
        game->WriteSupportingClassData(s);
        RuntimeSaveHistory history = captureRuntimeSaveHistory();
        history.validate(turn);
        std::vector<unsigned char> historyBytes;
        for (int kind = 0; kind < 2; ++kind) {
            const std::vector<std::string>& events = kind ? history.cityDamage : history.combat;
            saveU32(historyBytes, (unsigned)events.size());
            for (size_t i = 0; i < events.size(); ++i) saveString(historyBytes, events[i]);
        }
        if (runtimeSaveVersion == 2) {
            saveU32(historyBytes, (unsigned)history.selectedPlayer);
            saveU32(historyBytes, (unsigned)history.selectedUnit);
        }
        if (historyBytes.size() + 4 > kMaxGameData - s.bytes.size())
            throw std::runtime_error("runtime save with history exceeds 256 MB");
        s.bytes.insert(s.bytes.end(), historyBytes.begin(), historyBytes.end());
        saveU32(s.bytes, (unsigned)historyBytes.size());
        std::vector<unsigned char> compressed = compressRuntimeSave(s.bytes);
        std::map<std::string, std::string> header = runtimeSaveIdentity;
        header["diagnostic_history"] = runtimeSaveVersion == 2 ? "host-events-v2" : "host-events-v1";
        if (runtimeSaveVersion == 2) header["native_state"] = "vp-r10-v2";
        header["checkpoint"] = "final";
        char commands[MAX_PATH];
        DWORD n = GetFullPathNameA((g_logDir + "\\commands.jsonl").c_str(), MAX_PATH, commands, NULL);
        if (!n || n >= MAX_PATH) throw std::runtime_error("command journal path too long");
        // No commands is an empty journal, not a missing replay artifact.
        if (GetFileAttributesA(commands) == INVALID_FILE_ATTRIBUTES) {
            HANDLE f = CreateFileA(commands, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
            if (f == INVALID_HANDLE_VALUE) throw std::runtime_error("cannot create empty command journal");
            if (!CloseHandle(f)) throw std::runtime_error("cannot close empty command journal");
        }
        header["commands_path"] = commands;
        header["commands_sha256"] = saveFileHash(commands);
        header["parent_save_sha256"] = loadedRuntimeSave ? runtimeSaveParent : std::string(64, '0');
        std::vector<unsigned char> bytes;
        bytes.insert(bytes.end(), "C5RTSAVE", "C5RTSAVE" + 8);
        saveU32(bytes, runtimeSaveVersion); saveU32(bytes, (unsigned)header.size());
        for (std::map<std::string, std::string>::const_iterator it = header.begin(); it != header.end(); ++it) {
            saveString(bytes, it->first); saveString(bytes, it->second);
        }
        saveU32(bytes, turn); saveU32(bytes, player); saveU32(bytes, preSize);
        saveU32(bytes, (unsigned)s.bytes.size()); saveU32(bytes, (unsigned)compressed.size());
        bytes.insert(bytes.end(), compressed.begin(), compressed.end());
        std::string hash = saveBytesHash(&bytes[0], bytes.size()); bytes.insert(bytes.end(), hash.begin(), hash.end());
        validateRuntimeSavePublication(bytes);
        writeNewRuntimeSave(path, bytes);
        printf("runtime save v%u: turn %d player %d, %u bytes -> %s\n", runtimeSaveVersion, turn, player, (unsigned)bytes.size(), path);
        return true;
    } catch (const std::exception& e) { error = e.what(); return false; }
}

bool writePrivateRuntimeSave(ICvGameContext1* ctx,const char* path,std::string& error) {
    struct Retain {bool previous;Retain():previous(retainFailedPrivateSave) {retainFailedPrivateSave=true;}
        ~Retain() {retainFailedPrivateSave=previous;}} retain;
    return writeRuntimeSave(ctx,path,error,-1);
}

struct RuntimeSaveHeader {
    std::map<std::string, std::string> fields;
    unsigned version, turn, player, preSize, engineEnd;
    std::vector<unsigned char> raw;
    RuntimeSaveHistory history;
};

static RuntimeSaveHeader decodeRuntimeSave(const std::vector<unsigned char>& bytes) {
    if (bytes.size() < 100 || bytes.size() > kMaxSave || memcmp(&bytes[0], "C5RTSAVE", 8))
        throw std::runtime_error("invalid runtime save header");
    std::string expected((const char*)&bytes[bytes.size() - 64], 64);
    if (saveBytesHash(&bytes[0], bytes.size() - 64) != expected) throw std::runtime_error("runtime save SHA256 mismatch");
    Reader r(bytes, 8);
    unsigned version = r.u32();
    if (version != 1 && version != 2) throw std::runtime_error("unsupported runtime save format version");
    unsigned fieldCount = r.u32();
    if (version == 2 && fieldCount != 15) throw std::runtime_error("unsupported runtime save format version layout");
    if (version == 1 && fieldCount != 13 && fieldCount != 14) throw std::runtime_error("invalid runtime save field count");
    RuntimeSaveHeader header;
    header.version = version;
    for (unsigned i = 0; i < fieldCount && r.ok; ++i) {
        std::string key = r.str(), value = r.str();
        if (key.empty() || value.empty() || value.find('\0') != std::string::npos || !header.fields.insert(std::make_pair(key, value)).second)
            throw std::runtime_error("invalid or duplicate runtime save field");
    }
    const char* names[] = {"runtime_version", "runtime_sha256", "host_sha256", "dll_sha256", "db_sha256", "text_sha256",
        "fixture_sha256", "rules", "mods", "checkpoint", "commands_path", "commands_sha256", "parent_save_sha256"};
    for (unsigned i = 0; i < sizeof names / sizeof *names; ++i) {
        if (!header.fields.count(names[i])) throw std::runtime_error("missing runtime save field");
        if (strstr(names[i], "_sha256")) {
            const std::string& value = header.fields[names[i]];
            if (value.size() != 64 || value.find_first_not_of("0123456789abcdef") != std::string::npos)
                throw std::runtime_error("invalid runtime save identity hash");
        }
    }
    for (std::map<std::string, std::string>::const_iterator it = runtimeSaveIdentity.begin(); it != runtimeSaveIdentity.end(); ++it)
        if (it->first != "fixture_sha256" && header.fields[it->first] != it->second)
            throw std::runtime_error("incompatible runtime save " + it->first);
    if (version == 2 && (!header.fields.count("native_state") || header.fields["native_state"] != "vp-r10-v2"))
        throw std::runtime_error("unsupported runtime save native state");
    if (fieldCount >= 14 && (!header.fields.count("diagnostic_history") ||
        header.fields["diagnostic_history"] != (version == 2 ? "host-events-v2" : "host-events-v1")))
        throw std::runtime_error("unsupported runtime save diagnostic history");
    if (header.fields["checkpoint"] != "final" || runtimeSaveIdentity.size() != 9)
        throw std::runtime_error("unsupported runtime save checkpoint or missing identity");
    header.turn = r.u32(); header.player = r.u32(); header.preSize = r.u32();
    unsigned rawSize = r.u32(), compressedSize = r.u32();
    if (!r.ok || r.o > 65536 || header.turn > INT_MAX || header.player >= MAX_PLAYERS ||
        !header.preSize || rawSize <= header.preSize || rawSize > kMaxGameData ||
        !compressedSize || r.o > bytes.size() - 64 || compressedSize != bytes.size() - 64 - r.o)
        throw std::runtime_error("invalid runtime save lengths or checkpoint");
    inflateRuntimeSave(&bytes[r.o], compressedSize, rawSize, header.raw);
    header.engineEnd = rawSize;
    if (fieldCount >= 14) {
        if (rawSize < header.preSize + 12) throw std::runtime_error("invalid runtime save history lengths");
        Reader tail(header.raw, rawSize - 4);
        unsigned size = tail.u32();
        unsigned framing = version == 2 ? 16 : 8;
        if (size < framing || size > (16u << 20) + framing || size >= rawSize - header.preSize - 4)
            throw std::runtime_error("invalid runtime save history lengths");
        header.engineEnd = rawSize - size - 4;
        Reader events(header.raw, header.engineEnd);
        for (int kind = 0; kind < 2; ++kind) {
            unsigned count = events.u32();
            if (!events.ok || count > 100000) throw std::runtime_error("runtime save history count exceeds bound");
            std::vector<std::string>& destination = kind ? header.history.cityDamage : header.history.combat;
            for (unsigned i = 0; i < count && events.ok; ++i) destination.push_back(events.str());
        }
        if (version == 2) {
            header.history.selectedPlayer = (int)events.u32();
            header.history.selectedUnit = (int)events.u32();
        }
        if (!events.ok || events.o != rawSize - 4) throw std::runtime_error("invalid runtime save history framing");
        header.history.validate((int)header.turn);
    }
    return header;
}

static void validateRuntimeSavePublication(const std::vector<unsigned char>& bytes) {
    decodeRuntimeSave(bytes);
}

static bool loadRuntimeSave(ICvGameContext1* ctx, const std::vector<unsigned char>& bytes, std::string& error) {
    try {
        RuntimeSaveHeader header = decodeRuntimeSave(bytes);
        RuntimeSaveMode nativeMode(header.version);
        std::vector<unsigned char> pre(header.raw.begin(), header.raw.begin() + header.preSize);
        std::vector<unsigned char> game(header.raw.begin() + header.preSize, header.raw.begin() + header.engineEnd);
        if (!readSaveStreams(ctx, pre, game, error)) return false;
        if (CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn() != (int)header.turn || CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetActivePlayer() != (int)header.player)
            throw std::runtime_error("runtime save checkpoint disagrees with engine state");
        restoreRuntimeSaveHistory(header.history);
        printf("runtime save diagnostic history: %s (%u combat, %u city damage)\n",
            header.fields.count("diagnostic_history") ? "present" : "absent",
            (unsigned)header.history.combat.size(), (unsigned)header.history.cityDamage.size());
        runtimeSaveIdentity["fixture_sha256"] = header.fields["fixture_sha256"];
        runtimeSaveParent = saveBytesHash(&bytes[0], bytes.size());
        loadedRuntimeSave = true;
        runtimeSaveVersion = header.version;
        return true;
    } catch (const std::exception& e) { error = e.what(); return false; }
}
