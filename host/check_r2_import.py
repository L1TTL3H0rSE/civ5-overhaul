"""AMD64 save-reader checks on literal bytes and malformed input; never loads VP."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

import build
import r1_stubs

SOURCE = r'''
#include "save.cpp"
#include "r2_stream.h"
#include "r2_file.h"
#include <FireWorks/FStlContainerSerialization.h>
#include "CvTeamFlagsSerialization.h"
#include "CvTraitYieldFlags.h"
#include "CvAStarNode.h"
#include "CvInfosSerializationHelper.h"
// R2_PATH_SERIALIZERS
// R2_ESPIONAGE_COUNT
std::string g_logDir;
extern "C" __declspec(noreturn) void __cdecl __std_terminate(void) { abort(); }
struct CaptureStream : FDataStream {
    std::vector<unsigned char> bytes;
    unsigned WriteIt(unsigned n, const void* p) override {
        const unsigned char* b = (const unsigned char*)p; bytes.insert(bytes.end(),b,b+n); return n;
    }
    unsigned ReadIt(unsigned,void*) override { r1_unsupported("probe.read_writeonly"); }
    void Skip(unsigned) override { r1_unsupported("probe.skip"); }
    void Rewind() override { r1_unsupported("probe.rewind"); }
    bool AtEnd() const override { return true; }
    void FastFwd() override { r1_unsupported("probe.fast_forward"); }
};
struct OversizeContainer { size_t size() const { return (size_t)UINT_MAX + 1; } };
int main(int argc, char** argv) {
    const unsigned char literal[] = {0x78,0x56,0x34,0x12,1,3,0,0,0,3,0,0,0,97,0,98};
    std::vector<unsigned char> bytes(literal, literal + sizeof literal);
    SaveStream stream(bytes);
    const char* mode = argc > 1 ? argv[1] : "valid";
    if (!strcmp(mode, "info_count32")) {
        CaptureStream written;
        std::vector<MinorCivTypes> minors; std::vector<PlayerColorTypes> colors;
        CvInfosSerializationHelper::WriteTypeArray(written, minors);
        CvInfosSerializationHelper::WriteTypeArray(written, colors);
        return written.bytes != std::vector<unsigned char>(8, 0) ? 32 : 0;
    }
    if (!strcmp(mode, "espionage_count32")) {
        CaptureStream written;
        WriteEspionageCount(written, 0); WriteEspionageCount(written, 1); WriteEspionageCount(written, INT_MAX);
        const unsigned char expected[] = {0,0,0,0,1,0,0,0,255,255,255,127};
        if (written.bytes != std::vector<unsigned char>(expected, expected + sizeof expected)) return 33;
        try { WriteEspionageCount(written, (size_t)INT_MAX + 1); return 34; }
        catch (const std::length_error&) {}
        return written.bytes.size() != sizeof expected ? 35 : 0;
    }
    if (!strncmp(mode, "cache_", 6)) {
        wchar_t journal[32768]; GetEnvironmentVariableW(L"CIV5_R1_JOURNAL", journal, 32768);
        std::wstring path(journal); path = path.substr(0,path.find_last_of(L"\\/")+1);
        path += !strcmp(mode,"cache_escape") ? L"..\\Civ5SavedGameDatabase.db" : L"Civ5SavedGameDatabase.db";
        FIFile* file = FIFileSystem::GetInstance().Create(path.c_str(), !strcmp(mode,"cache_mode") ? FIFile::modeRead : FIFile::modeWrite);
        const unsigned char content[] = {83,81,76,105,116,101,0,1,255};
        if (!file || file->Write(content,sizeof content)!=sizeof content || file->Close()!=FILE_OK) return 17;
        if (!strcmp(mode,"cache_closed")) { file->Write(content,1); return 18; }
        delete file;
        FILE* input = _wfopen(path.c_str(),L"rb"); unsigned char actual[sizeof content+1];
        if (!input) return 19;
        size_t bytesRead=fread(actual,1,sizeof actual,input); fclose(input);
        return bytesRead!=sizeof content || memcmp(content,actual,sizeof content) ? 20 : 0;
    }
    if (!strcmp(mode, "path32")) {
        const unsigned char saved[] = {1,0,0,0,2,0,0,0,3,0,0,0,4,0,5,0};
        bytes.assign(saved,saved+sizeof saved); CvPathNodeArray nodes; stream >> nodes;
        if (!stream.AtEnd() || nodes.size()!=1 || nodes[0].m_iMoves!=2 || nodes[0].m_iTurns!=3 || nodes[0].m_iX!=4 || nodes[0].m_iY!=5) return 30;
        CaptureStream written; written << nodes; return written.bytes!=bytes ? 31 : 0;
    }
    if (!strcmp(mode, "trait_flags")) {
        const unsigned char saved[] = {116,0,255}; bytes.assign(saved,saved+3);
        bool bomb=false, earn=true, buy=false; CvStreamLoadVisitor load(stream);
        load.as<unsigned char>(bomb); load.as<unsigned char>(earn); load.as<unsigned char>(buy);
        if (!stream.AtEnd() || !bomb || earn || !buy) return 24;
        std::vector<Firaxis::Array<int,NUM_YIELD_TYPES> > yields;
        if (HasPositiveTileYield(yields)) return 25;
        yields.resize(2);
        for (unsigned t=0;t<yields.size();++t) for(int y=0;y<NUM_YIELD_TYPES;++y) yields[t][y]=0;
        if (HasPositiveTileYield(yields)) return 26;
        yields[0][0]=-1; if (HasPositiveTileYield(yields)) return 27;
        yields[1][NUM_YIELD_TYPES-1]=1; if (!HasPositiveTileYield(yields)) return 28;
        yields[1][NUM_YIELD_TYPES-1]=0; return HasPositiveTileYield(yields) ? 29 : 0;
    }
    if (!strcmp(mode, "team_flags") || !strcmp(mode, "team_live_bool")) {
        bytes.assign(REALLY_MAX_TEAMS, 0); bytes[0] = 1; bytes[MAX_TEAMS-1] = 1;
        for (unsigned i=MAX_TEAMS;i<REALLY_MAX_TEAMS;++i) bytes[i] = (unsigned char)(55+i);
        if (!strcmp(mode,"team_live_bool")) bytes[MAX_TEAMS-1] = 55;
        Firaxis::Array<bool,REALLY_MAX_TEAMS> flags; CvStreamLoadVisitor load(stream);
        SerializeTeamFlags(flags,load);
        if (!stream.AtEnd() || !flags[0] || !flags[MAX_TEAMS-1]) return 21;
        for (unsigned i=MAX_TEAMS;i<REALLY_MAX_TEAMS;++i) if(flags[i]) return 22;
        CaptureStream written; CvStreamSaveVisitor save(written);
        const Firaxis::Array<bool,REALLY_MAX_TEAMS>& frozen = flags;
        SerializeTeamFlags(frozen,save);
        for (unsigned i=MAX_TEAMS;i<REALLY_MAX_TEAMS;++i) bytes[i] = 0;
        return written.bytes!=bytes ? 23 : 0;
    }
    if (!strcmp(mode, "enum_widths")) {
        const unsigned char saved[] = {0xff,3,1,0,0,0}; bytes.assign(saved,saved+sizeof saved);
        GameTypes absent, email; GameMapTypes map;
        stream >> absent >> email >> map;
        if (absent!=GAME_TYPE_NONE || email!=GAME_EMAIL_MULTIPLAYER || map!=GAME_SCENARIO || !stream.AtEnd()) return 15;
        CaptureStream written; written << absent << email << map;
        return written.bytes!=bytes ? 16 : 0;
    }
    if (!strcmp(mode, "container32")) {
        const unsigned char saved[] = {2,0,0,0,1,0,0,0,2,0,0,0};
        bytes.assign(saved,saved+sizeof saved); std::vector<int> values; stream >> values;
        if (values.size()!=2 || values[0]!=1 || values[1]!=2 || !stream.AtEnd()) return 8;
        CaptureStream written; written << values;
        if (written.bytes!=bytes) return 9;
        const unsigned char pairs[] = {1,0,0,0,7,0,0,0,9,0,0,0};
        bytes.assign(pairs,pairs+sizeof pairs); stream.Rewind(); std::map<int,int> mapping; stream >> mapping;
        if (mapping.size()!=1 || mapping[7]!=9 || !stream.AtEnd()) return 10;
        written.bytes.clear(); written << mapping;
        if (written.bytes!=bytes) return 11;
        OversizeContainer oversized;
        try { SerializeFromSequenceContainer<int,OversizeContainer> rejected(written,oversized); return 12; }
        catch (const std::length_error&) {}
        try { SerializeFromAssociativeContainer<int,OversizeContainer> rejected(written,oversized); return 13; }
        catch (const std::length_error&) {}
        const unsigned char wide[] = {8,7,6,5,4,3,2,1}; bytes.assign(wide,wide+8); stream.Rewind();
        unsigned __int64 seed=0; stream >> seed;
        return seed!=0x0102030405060708ULL || !stream.AtEnd() ? 14 : 0;
    }
    if (!strcmp(mode, "short")) { stream.FastFwd(); int v; stream >> v; return 1; }
    if (!strcmp(mode, "length")) { std::string v; stream >> v; return 1; }
    if (!strcmp(mode, "endian")) { stream.SetDesiredEndianNess(FEndian::ENDIAN_BIG); int v; stream >> v; return 1; }
    if (!strcmp(mode, "bool")) { bool v; stream >> v; return 1; }
    if (!strcmp(mode, "seek")) { stream.SetPosition(17); return 1; }
    if (!strcmp(mode, "skip")) { stream.Skip(UINT_MAX); return 1; }
    if (!strcmp(mode, "write")) { stream << 1; return 1; }
    int number = 0; bool flag = false; UnitTypes unit = NO_UNIT; std::string text;
    stream >> number >> flag >> unit >> text;
    if (number != 0x12345678 || !flag || unit != (UnitTypes)3 || text != std::string("a\0b",3)
        || !stream.AtEnd() || stream.GetPosition() != sizeof literal || stream.GetSizeLeft()) return 2;
    stream.Rewind(); stream.Skip(5); stream >> unit;
    if (unit != (UnitTypes)3 || stream.GetPosition() != 9) return 3;
    unsigned char overrun[8]; stream.FastFwd(); memset(overrun,1,sizeof overrun);
    if (stream.ReadIt(sizeof overrun,overrun) || stream.overrunAt != sizeof literal) return 4;
    for (unsigned i=0;i<sizeof overrun;++i) if (overrun[i]) return 5;
    std::vector<unsigned char> empty; SaveStream emptyStream(empty);
    if (!emptyStream.AtEnd() || emptyStream.GetSizeLeft() || emptyStream.ReadIt(0,NULL)) return 6;
    const unsigned char zero[] = {0,0,0,0}; empty.assign(zero,zero+4);
    emptyStream >> text;
    return !text.empty() || !emptyStream.AtEnd() ? 7 : 0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-dir', type=Path, required=True)
    args = parser.parse_args()
    out = args.build_dir.resolve()
    metadata = json.loads((out / 'build.json').read_text())
    recipe = next(c.get('command', c.get('argv')) for c in metadata['commands'] if c['name'] == 'save')
    tc, vc, sdk = Path(build.TC), Path(build.VC), Path(build.SDK)
    env = dict(os.environ, INCLUDE=str(sdk/'Include')+';'+str(vc/'include'))
    results = []
    with tempfile.TemporaryDirectory(dir=Path(build.HERE)/'work/r2') as temporary:
        work = Path(temporary)/'probe'; work.mkdir()
        source = work/'probe.cpp'
        vp_include = Path(next(x[2:] for x in recipe if x.startswith('/I') and x.endswith('CvGameCoreDLL_Expansion2')))
        path_source = (vp_include/'CvAStar.cpp').read_text()
        functions = []
        for signature in ['FDataStream& operator>>(FDataStream& kStream, CvPathNodeArray&', 'FDataStream& operator<<(FDataStream& kStream, const CvPathNodeArray&', 'FDataStream & operator >> (FDataStream & kStream, CvPathNode &', 'FDataStream & operator << (FDataStream & kStream, const CvPathNode &']:
            start = path_source.index(signature); end = path_source.index('\n}', start) + 2
            functions.append(path_source[start:end])
        espionage = (vp_include/'CvEspionageClasses.cpp').read_text()
        start = espionage.index('static void WriteEspionageCount(')
        count_function = espionage[start:espionage.index('\n}', start) + 2]
        assert espionage.count('WriteEspionageCount(saveTo, ') == 14
        source.write_text(SOURCE.replace('// R2_PATH_SERIALIZERS', '\n'.join(functions)).replace('// R2_ESPIONAGE_COUNT', count_function))
        command = [str(source) if x.endswith('host\\save.cpp') else '/Fo'+str(work/'probe.obj') if x.startswith('/Fo') else x for x in recipe]
        subprocess.run(command,env=env,capture_output=True,check=True)
        link = [tc/'llvm19/bin/lld-link.exe','/MACHINE:x64','/SUBSYSTEM:CONSOLE','/OPT:REF','/ERRORLIMIT:0','/demangle:no','/OUT:'+str(work/'probe.exe'),
                '/MANIFEST:EMBED','/MANIFESTINPUT:'+str(Path(build.HERE)/'out/x64/host-amd64.manifest'),
                '/LIBPATH:'+str(vc/'lib/amd64'),'/LIBPATH:'+str(sdk/'Lib/x64'),
                'msvcrt.lib','msvcprt.lib','kernel32.lib','advapi32.lib',work/'probe.obj',Path(build.HERE)/'out/x64/r1_journal.obj']
        result = subprocess.run(link,env=env,capture_output=True,text=True)
        if result.returncode:
            assembly=work/'abort.s'
            r1_stubs.generate(r1_stubs.unresolved(result.stdout+result.stderr),assembly)
            subprocess.run([tc/'llvm19/bin/clang.exe','-target','x86_64-pc-windows-msvc','-c',assembly,'-o',work/'abort.obj'],capture_output=True,check=True)
            subprocess.run(link+[work/'abort.obj'],env=env,capture_output=True,check=True)
        for mode in ('valid','container32','enum_widths','team_flags','trait_flags','path32','info_count32','espionage_count32','cache_valid','cache_escape','cache_mode','cache_closed','team_live_bool','short','length','endian','bool','seek','skip','write'):
            journal=work/(mode+'.jsonl')
            result=subprocess.run([work/'probe.exe',mode],env=dict(env,CIV5_R1_JOURNAL=str(journal)),capture_output=True,timeout=20)
            expected=0 if mode in ('valid','container32','enum_widths','team_flags','trait_flags','path32','info_count32','espionage_count32','cache_valid') else 78
            records=[json.loads(s) for s in journal.read_text().splitlines()]
            assert result.returncode==expected,(mode,result.returncode,result.stderr)
            if expected: assert records[-1]['event']=='unsupported',records[-1]
            if mode == 'cache_escape': assert not (work.parent/'Civ5SavedGameDatabase.db').exists()
            results.append(dict(mode=mode,exit=result.returncode,last=records[-1]))
    print(json.dumps(results,indent=2))


if __name__ == '__main__':
    main()
