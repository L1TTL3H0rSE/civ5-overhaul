// Test-host only: real DLL Read/Write calls, with matching VP source layouts.
#include "CvDllPlayer.h"
#include "CvDllTeam.h"
#include "CvPlayerAI.h"
#include "CvTraitClasses.h"
#include "CvTeam.h"
#include <FireWorks/FMemoryStream.h>

struct V2Stream : FDataStream {
    std::vector<unsigned char> bytes;
    const void* marker;
    unsigned marked;
    V2Stream(const void* p = NULL) : marker(p), marked(~0u) {}
    unsigned WriteIt(unsigned n, const void* p) override {
        if (p == marker) marked = bytes.size();
        const unsigned char* b = static_cast<const unsigned char*>(p);
        bytes.insert(bytes.end(), b, b + n); return n;
    }
    unsigned ReadIt(unsigned, void*) override { abort(); return 0; }
    void Skip(unsigned) override { abort(); }
    void Rewind() override { abort(); }
    bool AtEnd() const override { return true; }
    void FastFwd() override { abort(); }
    void RaiseException(std::exception&) const override { abort(); }
};

static bool v2Write(const std::string& path, const std::vector<unsigned char>& bytes) {
    FILE* f = fopen(path.c_str(), "wb");
    if (!f) return false;
    bool ok = fwrite(&bytes[0], 1, bytes.size(), f) == bytes.size();
    return fclose(f) == 0 && ok;
}

static bool v2Probe(ICvGameContext1* ctx, const char* checkpoint) {
    if (strcmp(checkpoint, "initial")) return true;
    const char* mode = getenv("CIV5_V2_PROBE");
    if (!mode) return true;
    const std::string prefix = std::string(g.arg("out")) + "\\v2-";
    FILE* report = fopen((prefix + "probe.json").c_str(), "w");
    if (!report) return false;
    bool ok = true;
    if (!strcmp(mode, "teams")) {
        fprintf(report, "{\"teams\":[");
        for (int t = 0; t < MAX_TEAMS; ++t) {
            ICvTeam1* api = ctx->GetTeam((TeamTypes)t);
            CvTeam* team = static_cast<CvDllTeam*>(api)->m_pTeam;
            V2Stream stream(&team->m_abHasMet[0]);
            api->Write(stream);
            bool found = stream.marked != ~0u && stream.marked + REALLY_MAX_TEAMS <= stream.bytes.size();
            bool canonical = found;
            if (found) for (unsigned i = 0; i < REALLY_MAX_TEAMS; ++i)
                canonical &= stream.bytes[stream.marked+i] == (i < MAX_TEAMS ? (unsigned char)team->m_abHasMet[i] : 0);
            ok &= canonical;
            fprintf(report, "%s{\"id\":%d,\"has_met_offset\":%u,\"canonical\":%s}", t ? "," : "", t, stream.marked, canonical ? "true" : "false");
            if (t == 0) ok &= v2Write(prefix + "team0.bin", stream.bytes);
            api->Destroy();
        }
        fprintf(report, "],\"status\":\"%s\"}\n", ok ? "PASS" : "FAIL");
    } else {
        ICvPlayer1* api = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)0);
        CvPlayerTraits* traits = static_cast<CvDllPlayer*>(api)->m_pPlayer->m_pTraits;
        bool* flags[] = {&traits->m_bHasYieldFromTileCultureBomb, &traits->m_bHasYieldFromTileEarn, &traits->m_bHasYieldFromTilePurchase};
        if (!strcmp(mode, "load")) {
            const char* input = getenv("CIV5_V2_PLAYER_SAVE");
            FILE* f = input ? fopen(input, "rb") : NULL;
            if (!f) { fclose(report); return false; }
            fseek(f, 0, SEEK_END); long length = ftell(f); rewind(f);
            if (length <= 0 || length > 32*1024*1024) { fclose(f); fclose(report); return false; }
            std::vector<unsigned char> bytes(length);
            ok = fread(&bytes[0], 1, length, f) == (unsigned)length;
            fclose(f);
            if (!ok) { fclose(report); return false; }
            FMemoryStream stream(bytes.size(), &bytes[0]);
            api->Read(stream);
            ok &= stream.GetPosition() == bytes.size();
        }
        bool actual[] = {*flags[0], *flags[1], *flags[2]};
        V2Stream arrays;
        arrays << traits->m_ppiYieldFromTileCultureBomb << traits->m_ppiYieldFromTileEarnTerrainType << traits->m_ppiYieldFromTilePurchaseTerrainType;
        for (int i=0; i<NUM_YIELD_TYPES; ++i) arrays << traits->m_iYieldFromTileEarn[i] << traits->m_iYieldFromTilePurchase[i];
        ok &= v2Write(prefix + "arrays.bin", arrays.bytes);
        V2Stream saved;
        api->Write(saved);
        ok &= v2Write(prefix + "player.bin", saved.bytes);
        fprintf(report, "{\"civ\":%d,\"flags\":[%d,%d,%d]", (int)api->GetCivilizationType(), actual[0], actual[1], actual[2]);
        if (!strcmp(mode, "save")) {
            for (int i=0; i<3; ++i) *flags[i] = !actual[i];
            V2Stream poisoned; api->Write(poisoned);
            for (int i=0; i<3; ++i) *flags[i] = actual[i];
            ok &= poisoned.bytes.size() == saved.bytes.size();
            unsigned differences = 0;
            fprintf(report, ",\"flag_offsets\":[");
            if (poisoned.bytes.size() == saved.bytes.size()) for (unsigned i=0; i<saved.bytes.size(); ++i) {
                if (poisoned.bytes[i] == saved.bytes[i]) continue;
                fprintf(report, "%s%u", differences ? "," : "", i); ++differences;
            }
            fprintf(report, "]");
            ok &= differences == 3;
            ok &= v2Write(prefix + "poisoned.bin", poisoned.bytes);
        }
        fprintf(report, ",\"status\":\"%s\"}\n", ok ? "PASS" : "FAIL");
        api->Destroy();
    }
    return fclose(report) == 0 && ok;
}
