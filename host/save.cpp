/*  Loading a .Civ5Save the way the exe does. Layout (save_format.md, verified on four saves):
    exe header -> CvPreGame block (ICvPreGame1::read) -> u32 2 -> one zlib stream cut into chunks of [u32 length]
    [<= 65536 bytes], ending with a sync flush (no Z_FINISH). Inside the stream: game, map, 64 teams, 64 players,
    supporting class data. The exe's parts are checked here, so a bad file fails before the DLL reads a byte of it. */
#include "CvGameCoreDLLPCH.h"
#include "CvDllInterfaces2.h"
#include <FireWorks/FMemoryStream.h>
#include <intrin.h>
#include <cstdio>
#include <string>
#include <vector>
#include "stream_trace.h"
#ifdef CIV5_HOST_X64
#include "r1_journal.h"
#endif

extern std::string g_logDir;                            // host.cpp: the run's --out

static const size_t kMaxSave = 64u << 20;               // the 135-turn quick save is 1.8 MB
static const size_t kMaxGameData = 256u << 20;          // its inflated stream is 48 MB

// ---- zlib through the game's own zlib1.dll (no headers in the toolchain; the struct and ABI are zlib's)
struct z_stream {
    const unsigned char* next_in; unsigned avail_in; unsigned long total_in;
    unsigned char* next_out; unsigned avail_out; unsigned long total_out;
    const char* msg; void* state; void* zalloc; void* zfree; void* opaque;
    int data_type; unsigned long adler; unsigned long reserved;
};

// The game ends its stream with Z_SYNC_FLUSH (an empty stored block, 00 00 ff ff) and never with Z_FINISH, so
// "complete" = all input consumed, the last 4 bytes are that marker, and inflate did not stop inside a block.
static bool inflateGame(const unsigned char* data, size_t size, std::vector<unsigned char>& out, std::string& error) {
    HMODULE z = LoadLibraryA("zlib1.dll");
    struct ModuleRelease {
        HMODULE module;
        explicit ModuleRelease(HMODULE value) : module(value) {}
        ~ModuleRelease() { if (module) FreeLibrary(module); }
    } release(z);
    int (*init)(z_stream*, const char*, int) = z ? (int (*)(z_stream*, const char*, int))GetProcAddress(z, "inflateInit_") : NULL;
    int (*run)(z_stream*, int) = z ? (int (*)(z_stream*, int))GetProcAddress(z, "inflate") : NULL;
    int (*done)(z_stream*) = z ? (int (*)(z_stream*))GetProcAddress(z, "inflateEnd") : NULL;
    if (!init || !run || !done) { error = "zlib1.dll from the game folder is not usable"; return false; }
    if (size < 6 || memcmp(data + size - 4, "\0\0\xff\xff", 4)) { error = "game data stream is truncated (does not end with the game's sync-flush marker)"; return false; }
    z_stream s = {};
    s.next_in = data; s.avail_in = size;
    if (init(&s, "1.2.3", sizeof s) != 0) { error = "inflateInit failed"; return false; }
    out.resize(size * 8 < kMaxGameData ? size * 8 : kMaxGameData);
    int r;
    for (;;) {
        s.next_out = &out[s.total_out]; s.avail_out = out.size() - s.total_out;
        r = run(&s, 2);                                 // Z_SYNC_FLUSH: hand out everything decodable
        if (r == 1 || (r != 0 && r != -5)) break;       // Z_STREAM_END, or not Z_OK / Z_BUF_ERROR
        if (s.avail_out) break;                         // space left: inflate has nothing more to give
        if (out.size() >= kMaxGameData) { r = -100; break; }
        out.resize(out.size() * 2 < kMaxGameData ? out.size() * 2 : kMaxGameData);
    }
    bool atBlockEnd = (s.data_type & 128) != 0;         // zlib: waiting for the next block header, not inside one
    std::string zmsg = s.msg ? s.msg : "error";
    out.resize(s.total_out);
    done(&s);
    if (r == -100) { error = "game data inflates beyond 256 MB"; return false; }
    if (r != 0 && r != 1 && r != -5) { error = "game data stream is corrupt (zlib: " + zmsg + ")"; return false; }
    if (s.avail_in) { error = "data after the end of the game data stream"; return false; }
    if (r != 1 && !atBlockEnd) { error = "game data stream is truncated (ends inside a deflate block)"; return false; }
    if (out.empty()) { error = "game data stream is empty"; return false; }
    return true;
}

// ---- the exe's header: length-prefixed strings and little-endian u32, bounds-checked
struct Reader {
    const std::vector<unsigned char>& d; size_t o; bool ok;
    Reader(const std::vector<unsigned char>& data, size_t at) : d(data), o(at), ok(true) {}
    bool need(size_t n) { if (!ok || n > d.size() - o) ok = false; return ok; }
    unsigned u32() { if (!need(4)) return 0; unsigned v = d[o] | d[o + 1] << 8 | d[o + 2] << 16 | d[o + 3] << 24; o += 4; return v; }
    void skip(size_t n) { if (need(n)) o += n; }
    std::string str() { unsigned n = u32(); if (n > 4096 || !need(n)) { ok = false; return ""; } std::string s((const char*)&d[o], n); o += n; return s; }
};

// Returns the offset of CvPreGame's block. Field names are the community's reading of the format; the ones after
// the mods list are only known by their shape (same in every save seen).
static size_t parseHeader(const std::vector<unsigned char>& d, std::string& info, std::string& error) {
    Reader r(d, 0);
    if (d.size() < 8 || memcmp(&d[0], "CIV5", 4)) { error = "not a Civ5 save (no CIV5 header)"; return 0; }
    r.skip(4);
    unsigned version = r.u32();
    if (version != 8) { char b[64]; sprintf(b, "unsupported save version %u (supported: 8)", version); error = b; return 0; }
    std::string game = r.str();
    r.str();                                            // build number
    unsigned turn = r.u32();
    r.skip(1);
    std::string civ = r.str();
    for (int i = 0; i < 6; ++i) r.str();                // handicap, start era, era, speed, world size, map script
    unsigned dlcs = r.u32();
    for (unsigned i = 0; i < dlcs && i < 256 && r.ok; ++i) { r.skip(16); r.u32(); r.str(); }      // guid, enabled, name
    unsigned mods = r.u32();
    for (unsigned i = 0; i < mods && i < 256 && r.ok; ++i) { r.str(); r.u32(); r.str(); }         // id, version, name
    r.u32(); r.u32(); r.str(); r.skip(16); r.str(); r.skip(16); r.u32();      // 0, 0, player colour, 16 bytes, "1.0.0", 16 bytes, 0
    if (!r.ok || dlcs >= 256 || mods >= 256) { error = "save header is truncated or malformed"; return 0; }
    char b[64]; sprintf(b, ", turn %u, ", turn);
    info = "game " + game + b + civ;
    return r.o;
}

// ---- the stream the DLL reads from: never past the end (zero-fills and remembers instead), optional read trace
class SaveStream : public
#ifdef CIV5_HOST_X64
    FDataStream {
    const std::vector<unsigned char>& data;
#else
    FMemoryStream {
#endif
public:
    unsigned overrunAt;                                 // first position a read went past the end; ~0u = none
    FILE* trace; unsigned traceFrom, traceTo; size_t dllBase, dllSize;
    SaveStream(std::vector<unsigned char>& d) :
#ifdef CIV5_HOST_X64
        data(d),
#else
        FMemoryStream(d.size(), d.empty() ? NULL : &d[0]),
#endif
        overrunAt(~0u), trace(NULL), traceFrom(0), traceTo(0), dllBase(0), dllSize(0) {}
#ifdef CIV5_HOST_X64
    // The import borrows a validated buffer; it does not need the closed, growable FMemoryStream.
    unsigned WriteIt(unsigned, const void*) override { r1_unsupported("SaveStream.write_readonly"); }
    unsigned GetPosition() const override { return m_uiPosition; }
    unsigned GetEOF() const override { return (unsigned)data.size(); }
    unsigned GetSizeLeft() const override { return GetEOF() - GetPosition(); }
    unsigned GetBytesUsed() const override { return GetEOF(); }
    void SetPosition(unsigned pos) override {
        if (pos > GetEOF()) r1_unsupported("SaveStream.seek_past_end");
        m_uiPosition = pos;
    }
    void Skip(unsigned n) override {
        if (n > GetSizeLeft()) r1_unsupported("SaveStream.skip_past_end");
        m_uiPosition += n;
    }
    void Rewind() override { m_uiPosition = 0; }
    bool AtEnd() const override { return GetPosition() == GetEOF(); }
    void FastFwd() override { m_uiPosition = GetEOF(); }
#endif
    virtual unsigned int ReadIt(unsigned int n, void* buf) {
        unsigned pos = GetPosition(), size = GetEOF();
        if (trace && pos >= traceFrom && pos < traceTo) {               // position, size, DLL rvas of the callers, bytes
            // FireWorks' Read(int&) has no frame pointer, so walk the raw stack: the first values that point into the
            // DLL right after a call instruction are the return addresses (diagnostic heuristic, not used for loading)
            fprintf(trace, "%u %u ", pos, n);
#ifdef CIV5_HOST_X64
            traceX64Callers(trace, dllBase, dllSize);
#else
            unsigned* sp = (unsigned*)_AddressOfReturnAddress();
            for (int i = 0, found = 0; i < 512 && found < 4; ++i) {
                unsigned a = sp[i];
                if (a < dllBase + 0x1000 || a >= dllBase + dllSize) continue;
                const unsigned char* c = (const unsigned char*)a;
                if (c[-5] != 0xe8 && !(c[-6] == 0xff && (c[-5] & 0x38) == 0x10) && !(c[-2] == 0xff && (c[-1] & 0x38) == 0x10) && !(c[-3] == 0xff && (c[-2] & 0x38) == 0x10)) continue;
                fprintf(trace, found++ ? ",%x" : "%x", a - (unsigned)dllBase);
            }
#endif
            for (unsigned i = 0; i < n && i < 8 && pos + i < size; ++i) fprintf(trace, i ? "%02x" : " %02x",
#ifdef CIV5_HOST_X64
                data[pos + i]);
#else
                (unsigned char)m_pStart[pos + i]);
#endif
            fprintf(trace, "\n");
        }
        if (n > size - pos) {
            if (overrunAt == ~0u) overrunAt = pos;
            memset(buf, 0, n);
#ifdef CIV5_HOST_X64
            m_uiPosition = size;
#else
            m_pData = m_pStop;
#endif
            return 0;
        }
#ifdef CIV5_HOST_X64
        if (n) memcpy(buf, &data[pos], n);
        m_uiPosition += n;
        return n;
#else
        return FMemoryStream::ReadIt(n, buf);
#endif
    }
    // FireWorks is built without exceptions (its version takes stdext::exception and is not linkable from here);
    // nothing reaches it while ReadIt stops reads at the end, and if something does it counts as an overrun
    virtual void RaiseException(std::exception&) const { if (overrunAt == ~0u) const_cast<SaveStream*>(this)->overrunAt = GetPosition(); }
};

// CIV5_SAVE_TRACE=from-to: log every read the DLL makes inside that range of the game stream to <out>\save_trace.txt
// (host/save_format.md: tools to symbolize it). Flushed by an exception handler, since a failed assert traps.
static FILE* g_trace;
static LONG CALLBACK flushTrace(EXCEPTION_POINTERS*) { if (g_trace) fflush(g_trace); return EXCEPTION_CONTINUE_SEARCH; }
static PVOID startTrace(SaveStream& s) {
    const char* t = getenv("CIV5_SAVE_TRACE");
    if (!t || sscanf(t, "%u-%u", &s.traceFrom, &s.traceTo) != 2) return NULL;
    s.dllBase = (size_t)GetModuleHandleA("CvGameCore_Expansion2.dll");
    if (!s.dllBase) return NULL;
    s.dllSize = ((IMAGE_NT_HEADERS*)(s.dllBase + ((IMAGE_DOS_HEADER*)s.dllBase)->e_lfanew))->OptionalHeader.SizeOfImage;
    g_trace = s.trace = fopen((g_logDir + "\\save_trace.txt").c_str(), "w");
    return s.trace ? AddVectoredExceptionHandler(1, flushTrace) : NULL;
}

// Both normal returns and failed loads must release the process-wide exception hook.
struct SaveReadTrace {
    SaveStream& stream;
    PVOID handler;
    explicit SaveReadTrace(SaveStream& s) : stream(s), handler(startTrace(s)) {}
    ~SaveReadTrace() {
        if (g_trace == stream.trace) g_trace = NULL;
        if (handler) RemoveVectoredExceptionHandler(handler);
        if (stream.trace) { fclose(stream.trace); stream.trace = NULL; }
    }
};

static bool block(SaveStream& s, unsigned from, const char* what, std::string& error) {
    printf("  %-24s %10u .. %10u (%u bytes)\n", what, from, s.GetPosition(), s.GetPosition() - from);
    if (s.overrunAt == ~0u) return true;
    char b[160]; sprintf(b, "game data ends inside %s (read past the end at %u of %u)", what, s.overrunAt, s.GetEOF());
    error = b;
    return false;
}

static bool readSaveStreams(ICvGameContext1* ctx, std::vector<unsigned char>& preData,
                            std::vector<unsigned char>& game, std::string& error) {
    SaveStream preStream(preData);
    ctx->GetPreGame()->read(preStream, true);
    if (preStream.overrunAt != ~0u || preStream.GetPosition() != preData.size()) {
        char b[128]; sprintf(b, "pregame block: the DLL read %u of %u bytes", preStream.GetPosition(), (unsigned)preData.size());
        error = b;
        return false;
    }

    SaveStream s(game);
    SaveReadTrace trace(s);
    unsigned at = 0;
    CvInterfacePtr<ICvGame1>(ctx->GetGame())->Read(s);
    if (!block(s, at, "game", error)) return false;
    at = s.GetPosition(); ctx->GetMap()->Read(s);
    if (!block(s, at, "map", error)) return false;
    for (int t = 0; t < MAX_TEAMS; ++t) {
        char what[32]; sprintf(what, "team %d", t);
        at = s.GetPosition(); ctx->GetTeam((TeamTypes)t)->Read(s);
        if (!block(s, at, what, error)) return false;
    }
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        char what[32]; sprintf(what, "player %d", p);
        at = s.GetPosition(); CvInterfacePtr<ICvPlayer1>(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)p))->Read(s);
        if (!block(s, at, what, error)) return false;
    }
    at = s.GetPosition(); CvInterfacePtr<ICvGame1>(ctx->GetGame())->ReadSupportingClassData(s);
    if (!block(s, at, "supporting class data", error)) return false;
    if (s.GetPosition() != game.size()) {
        char b[128]; sprintf(b, "game data: %u bytes left unread after the last block", (unsigned)game.size() - s.GetPosition());
        error = b;
        return false;
    }
    return true;
}

#ifdef CIV5_HOST_X64
#include "save_v1.h"
#include "private_save_io.cpp"
#endif

// CONTRACT.md: false + error = the load stage fails with that message; the DLL's own asserts fail it on their own
bool loadSave(ICvGameContext1* ctx, const char* path, std::string& error) {
    FILE* f = fopen(path, "rb");
    if (!f) { error = std::string("cannot open ") + path; return false; }
    std::vector<unsigned char> d;
    long size = fseek(f, 0, SEEK_END) == 0 ? ftell(f) : -1;
    if (size < 0 || (size_t)size > kMaxSave) { fclose(f); error = "save is larger than 64 MB or unreadable"; return false; }
    d.resize(size);
    bool readOk = fseek(f, 0, SEEK_SET) == 0 && (size == 0 || fread(&d[0], 1, d.size(), f) == d.size());
    fclose(f);
    if (!readOk) { error = std::string("cannot read ") + path; return false; }
    if (d.empty()) { error = "save file is empty"; return false; }
#ifdef CIV5_HOST_X64
    if (d.size() >= 8 && !memcmp(&d[0], "C5RTSAVE", 8)) return loadRuntimeSave(ctx, d, error);
#endif

    std::string info;
    size_t pre = parseHeader(d, info, error);
    if (!pre) return false;
    // After CvPreGame's block: u32 2, then the zlib stream cut into chunks, each [u32 length][length bytes], every
    // chunk 65536 bytes but the last, the last one ending at the end of the file. The pregame block's own length is
    // only known to the DLL, so candidates are found by shape here and the DLL's read must end exactly there.
    size_t pre_end = 0;
    std::vector<unsigned char> z;
    bool truncated = false;
    for (size_t o = pre; o + 10 <= d.size() && !pre_end; ++o) {
        if (memcmp(&d[o], "\x02\0\0\0", 4) || d[o + 8] != 0x78 || ((0x78 << 8 | d[o + 9]) % 31)) continue;
        Reader r(d, o + 4);
        z.clear();
        for (;;) {
            unsigned len = r.u32();
            if (len == 0 || len > 65536) { truncated |= !r.ok; break; }    // no chunk here (or the file ends in its header)
            if (!r.need(len)) { truncated = true; break; }
            z.insert(z.end(), d.begin() + r.o, d.begin() + r.o + len);
            r.o += len;
            if (r.o == d.size()) { pre_end = o; break; }  // the last chunk ends the file
            if (len != 65536) break;                    // only the last chunk may be short
        }
    }
    if (!pre_end) { error = truncated ? "save is truncated: the game data stream ends inside a chunk" : "save is truncated or malformed: no game data stream after the pregame block"; return false; }
    printf("save: %u bytes, %s; pregame at %u, game data at %u (%u compressed bytes in %u chunks)\n",
           d.size(), info.c_str(), pre, pre_end + 4, z.size(), (z.size() + 65535) / 65536);

    std::vector<unsigned char> game;                    // inflate (and so validate) before the DLL sees anything
    if (!inflateGame(&z[0], z.size(), game, error)) return false;
    printf("game data: %u bytes\n", game.size());

    std::vector<unsigned char> preData(d.begin() + pre, d.begin() + pre_end);
    return readSaveStreams(ctx, preData, game, error);
}
