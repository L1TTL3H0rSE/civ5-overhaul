/*  Loading a .Civ5Save the way the exe does: header written by the exe, then CvPreGame's block, then the game
    state as one zlib stream the DLL interfaces read piece by piece. The order of the pieces after the game
    itself is the exe's; it is probed here (every Read reports how far it got). */
#include "CvGameCoreDLLPCH.h"
#include "CvDllInterfaces2.h"
#include <FireWorks/FMemoryStream.h>
#include <cstdio>
#include <string>
#include <vector>

// ---- zlib through the game's own zlib1.dll (no headers in the toolchain; the struct and ABI are zlib's)
struct z_stream {
    const unsigned char* next_in; unsigned avail_in; unsigned long total_in;
    unsigned char* next_out; unsigned avail_out; unsigned long total_out;
    const char* msg; void* state; void* zalloc; void* zfree; void* opaque;
    int data_type; unsigned long adler; unsigned long reserved;
};

static std::vector<unsigned char> inflateAll(const unsigned char* data, size_t size) {
    HMODULE z = LoadLibraryA("zlib1.dll");
    int (*init)(z_stream*, const char*, int) = z ? (int (*)(z_stream*, const char*, int))GetProcAddress(z, "inflateInit_") : NULL;
    int (*run)(z_stream*, int) = z ? (int (*)(z_stream*, int))GetProcAddress(z, "inflate") : NULL;
    int (*done)(z_stream*) = z ? (int (*)(z_stream*))GetProcAddress(z, "inflateEnd") : NULL;
    std::vector<unsigned char> out;
    if (!init || !run || !done) { printf("zlib1.dll not usable\n"); return out; }
    z_stream s = {};
    s.next_in = data; s.avail_in = size;
    if (init(&s, "1.2.3", sizeof s) != 0) return out;
    out.resize(size * 8);
    for (;;) {
        s.next_out = &out[s.total_out]; s.avail_out = out.size() - s.total_out;
        int r = run(&s, 0);
        if (r == 1 || (r == 0 && s.avail_in == 0)) break;         // Z_STREAM_END, or all input consumed (the game writes no end marker)
        if (r != 0 && r != -5) { printf("inflate error %d\n", r); out.clear(); break; }
        out.resize(out.size() * 2);
    }
    out.resize(s.total_out);
    done(&s);
    return out;
}

static unsigned u32(const unsigned char* p) { return p[0] | p[1] << 8 | p[2] << 16 | p[3] << 24; }

static void dump(const std::vector<unsigned char>& d, size_t at, const char* what) {
    printf("%s @%u:", what, at);
    for (size_t i = at; i < at + 48 && i < d.size(); ++i) printf(" %02x", d[i]);
    printf("\n   ints:");
    for (size_t i = at; i + 4 <= d.size() && i < at + 48; i += 4) printf(" %d", (int)u32(&d[i]));
    printf("\n");
}

// The exe's header is skipped by pattern: CvPreGame's block starts with version 3, speed, size and the map name.
// ponytail: parse the header properly when a second save layout turns up
static size_t findPreGame(const std::vector<unsigned char>& d) {
    for (size_t o = 16; o + 20 < d.size() && o < 65536; ++o) {
        if (u32(&d[o]) != 3 || u32(&d[o + 4]) > 16 || u32(&d[o + 8]) > 16) continue;
        unsigned len = u32(&d[o + 12]);
        if (len < 4 || len > 300 || o + 16 + len > d.size()) continue;
        bool text = true;
        for (unsigned i = 0; i < len && text; ++i) text = d[o + 16 + i] >= 32;
        if (text) return o;
    }
    return 0;
}

static size_t findZlib(const std::vector<unsigned char>& d, size_t from) {
    for (size_t o = from; o + 2 < d.size(); ++o)
        if (d[o] == 0x78 && (d[o + 1] == 0x9c || d[o + 1] == 0xda || d[o + 1] == 0x01 || d[o + 1] == 0x5e) && ((d[o] << 8 | d[o + 1]) % 31) == 0)
            return o;
    return 0;
}

// CONTRACT.md: false + error = the load stage fails with that message; the DLL's own asserts fail it on their own
bool loadSave(ICvGameContext1* ctx, const char* path, std::string& error) {
    FILE* f = fopen(path, "rb");
    if (!f) { error = std::string("cannot open ") + path; return false; }
    std::vector<unsigned char> d;
    fseek(f, 0, SEEK_END); d.resize(ftell(f)); fseek(f, 0, SEEK_SET);
    if (d.size()) fread(&d[0], 1, d.size(), f);
    fclose(f);
    if (d.size() < 16 || memcmp(&d[0], "CIV5", 4)) { error = "not a Civ5 save (no CIV5 header)"; return false; }
    size_t pre = findPreGame(d);
    if (!pre) { error = "pregame block not found"; return false; }
    size_t zoff = findZlib(d, pre);
    printf("save: %u bytes, header %u, pregame at %u, game data at %u\n", d.size(), pre, pre, zoff);

    FMemoryStream preStream(zoff - pre, &d[pre]);
    ctx->GetPreGame()->read(preStream, true);
    printf("pregame read: %u of %u bytes\n", preStream.GetPosition(), zoff - pre);

    std::vector<unsigned char> game = inflateAll(&d[zoff], d.size() - zoff);
    printf("game data: %u bytes\n", game.size());
    if (game.empty()) { error = "game data stream did not inflate"; return false; }
    FMemoryStream s(game.size(), &game[0]);
    ctx->GetGame()->Read(s);
    printf("game read: at %u\n", s.GetPosition());
    dump(game, s.GetPosition(), "after game");
    // between the game and the map the exe keeps a few bytes of its own; the map starts with its grid size
    for (unsigned k = s.GetPosition(); k + 20 < game.size() && k < s.GetPosition() + 64; ++k) {
        int w = (int)u32(&game[k]), h = (int)u32(&game[k + 4]), land = (int)u32(&game[k + 8]);
        if (w >= 10 && w <= 256 && h >= 10 && h <= 256 && land > 0 && land <= w * h) { s.Skip(k - s.GetPosition()); printf("map header at %u (%dx%d)\n", k, w, h); break; }
    }
    ctx->GetMap()->Read(s);
    printf("map read: at %u\n", s.GetPosition());
    dump(game, s.GetPosition(), "after map");
    for (int t = 0; t < MAX_TEAMS; ++t) {
        ctx->GetTeam((TeamTypes)t)->Read(s);
        if (t < 2) { printf("team %d read: at %u\n", t, s.GetPosition()); dump(game, s.GetPosition(), "after team"); }
    }
    printf("teams read: at %u\n", s.GetPosition());
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ctx->GetGame()->GetPlayer((PlayerTypes)p)->Read(s);
        if (p < 2) { printf("player %d read: at %u\n", p, s.GetPosition()); dump(game, s.GetPosition(), "after player"); }
    }
    printf("players read: at %u\n", s.GetPosition());
    ctx->GetGame()->ReadSupportingClassData(s);
    printf("supporting data read: at %u of %u\n", s.GetPosition(), game.size());
    return true;
}
