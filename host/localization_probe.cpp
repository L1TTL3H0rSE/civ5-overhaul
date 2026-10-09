// Fixed R1 library-only measurements: no VP DLL or engine entry point.
#define _SECURE_SCL 0
#define _HAS_ITERATOR_DEBUGGING 0
#include <windows.h>
#include "CvGameDatabase.h"
#include "CvLocalization.h"
#include <cstdio>
#include <cstring>
#include <fstream>

static std::string quote(const char* value) {
    if (!value) return "null";
    std::string result="\"";
    for (const unsigned char* p=(const unsigned char*)value;*p;++p) {
        if (*p=='"' || *p=='\\') { result+='\\'; result+=*p; }
        else if (*p<32) { char b[7]; sprintf(b,"\\u%04x",*p); result+=b; }
        else result+=*p;
    }
    return result+'"';
}

int main(int argc, char** argv) {
    if ((argc!=4 && (argc!=5 || (strcmp(argv[4], "arguments") && strcmp(argv[4], "composition") && strcmp(argv[4], "article_upper") && strcmp(argv[4], "plural") && strcmp(argv[4], "plural_is") && strcmp(argv[4], "null_text")))) || GetFileAttributesA(argv[3])!=INVALID_FILE_ATTRIBUTES) return 3;
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
    SetDllDirectoryA(argv[1]);
    Database::Connection db;
    if (!db.Open(argv[2],Database::OPEN_READONLY)) return 2;
    std::string game(argv[1]);
    std::wstring icu=std::wstring(game.begin(),game.end())+L"\\Locale\\icudt44l.dat";
#ifdef CIV5_HOST_X64
    const wchar_t* data=NULL;
#else
    const wchar_t* data=icu.c_str();
#endif
    if (!Localization::Initialize(data,db,"Languages","en_US",false)) return 2;
    if (GetModuleHandleA("CvGameCore_Expansion2.dll")) return 4;
    std::ofstream out(argv[3],std::ios::binary);
    if (argc == 5 && !strcmp(argv[4], "null_text")) {
        const char* keys[] = {"TXT_KEY_NOTIFICATION_MINOR_LOST_FRIENDS_GENERIC", "R4_NULL_TEXT", "R4_EMPTY_TEXT", "R4_UNDEFINED_KEY"};
        for (int i = 0; i < 4; ++i) {
            Localization::String text = Localization::Lookup(keys[i]);
            size_t baseBytes = 0, bytes = 0;
            const char* base = text.GetBaseString(baseBytes);
            const char* expected = i == 3 ? keys[i] : ""; // Measured original x86 NULL/empty/missing-key behavior.
            if (!base || strcmp(base, expected) || baseBytes != strlen(expected) || text.IsEmpty() != (i != 3)) return 5;
            out << "{\"key\":" << quote(keys[i]) << ",\"base\":" << quote(base) << ",\"base_bytes\":" << baseBytes;
            out << ",\"empty\":" << (text.IsEmpty() ? "true" : "false");
            const char* result = text.toUTF8(bytes);
            if (!result || strcmp(result, expected) || bytes != strlen(expected)) return 5;
            out << ",\"text\":" << quote(result) << ",\"bytes\":" << bytes;
            text.PushArgument("test city"); text.PushArgument(7);
            out << ",\"with_args\":" << quote(text.toUTF8()) << "}\n";
            if (strcmp(text.toUTF8(), expected)) return 5;
            out.flush();
        }
#ifndef CIV5_HOST_X64
        if (!Localization::Shutdown()) return 2;
#endif
        return out ? 0 : 3;
    }
    if (argc == 5 && (!strcmp(argv[4], "plural") || !strcmp(argv[4], "plural_is"))) {
        bool pluralIs = !strcmp(argv[4], "plural_is");
        const char* values[] = {"TXT_KEY_CIV_ROME_SHORT_DESC", "TXT_KEY_CIV_NETHERLANDS_SHORT_DESC", "Rome", "", "TXT_KEY_BUILDING_BARRACKS"};
        const int numbers[] = {1,2,3,0,-3};
        for (int i=0;i<(pluralIs ? 11 : 10);++i) {
            Localization::String text = i == 10 ? Localization::Lookup("TXT_KEY_NTFN_MINOR_BEST_RELATIONS_LOST_ALL") :
                Localization::String(pluralIs ? "{1: plural 1?is; 2?are;}" : "{1: plural 1?has; 2?have;}");
            if (i == 10) { text.PushArgument("TXT_KEY_CIV_VENICE_SHORT_DESC"); text.PushArgument("TXT_KEY_CITYSTATE_BRUSSELS"); }
            else if (i<5) text.PushArgument(values[i]); else text.PushArgument(numbers[i-5]);
            size_t bytes=0; const char* result=text.toUTF8(bytes);
            out << "{\"case\":" << i << ",\"text\":" << quote(result) << ",\"bytes\":" << bytes << "}\n";
            out.flush();
        }
#ifndef CIV5_HOST_X64
        if (!Localization::Shutdown()) return 2;
#endif
        return out ? 0 : 3;
    }
    if (argc == 5 && (!strcmp(argv[4], "composition") || !strcmp(argv[4], "article_upper"))) {
        bool upper = !strcmp(argv[4], "article_upper");
        const char* values[] = {"TXT_KEY_CIV_BARBARIAN_ADJECTIVE", "TXT_KEY_CIV_AUSTRIA_ADJECTIVE", "Barbarian", "Austrian", "English", "", "TXT_KEY_CIV_NETHERLANDS_ADJECTIVE", "TXT_KEY_BUILDING_ALHAMBRA", "TXT_KEY_BUILDING_BIG_BEN", "TXT_KEY_LEADER_BOUDICCA"};
        for (int i=0; i<(upper ? 11 : 10); ++i) {
            Localization::String text = Localization::Lookup(i == 10 ? "TXT_KEY_UNIT_CAPTURED_DETAILED" :
                upper ? "TXT_KEY_GRAMMAR_UPPER_A_AN" : "TXT_KEY_MISC_YOU_UNIT_WAS_DESTROYED");
            if (!upper) {
                text.PushArgument("TXT_KEY_UNIT_SHOSHONE_PATHFINDER");
                text.PushArgument("TXT_KEY_UNIT_BRUTE");
            }
            if (i == 10) { text.PushArgument("TXT_KEY_UNIT_WORKER"); text.PushArgument("TXT_KEY_LEADER_ASKIA"); }
            else text.PushArgument(values[i]);
            if (!upper) text.PushArgument(7);
            size_t bytes=0;
            const char* result=text.toUTF8(bytes);
            out << "{\"argument\":" << quote(i == 10 ? "actual Worker/Askia capture" : values[i]) << ",\"text\":" << quote(result) << ",\"bytes\":" << bytes << "}\n";
            out.flush();
        }
#ifndef CIV5_HOST_X64
        if (!Localization::Shutdown()) return 2;
#endif
        return out ? 0 : 3;
    }
    if (argc == 5) {
        const char* values[] = {"TXT_KEY_CIV_ROME_SHORT_DESC", "Rome", "Romans", "", "TXT_KEY_UNIT_WARRIOR", "TXT_KEY_CITYSTATE_CAPE_TOWN", "TXT_KEY_SPECIALIST_CITIZEN", "TXT_KEY_BUILDING_BARRACKS", "rome"};
        const char* formats[] = {"{1_CivName} {1_CivName: plural 1?is; other?are;} ready for a new construction project.",
            "{1_Name}/{1_Name}", "< {1_Name} >", "{2_Name}:{1_Name}", "{1_Num:number} / {1_Num: plural 1?one; other?many;}", "{@1_CityName} is founded.", "{1_Name:textkey} has Grown!"};
        for (int f=0; f<7; ++f) for (int i=0; i<(f==4?4:9); ++i) {
            Localization::String text(formats[f]);
            int numbers[] = {1,2,1000,-3};
            bool pushed = f == 4 ? text.PushArgument(numbers[i]) : text.PushArgument(values[i]);
            if (f == 3) pushed = text.PushArgument("second") && pushed;
            size_t bytes=0;
            const char* result=text.toUTF8(bytes);
            out << "{\"format\":" << quote(formats[f]) << ",\"argument\":";
            if (f==4) out << numbers[i]; else out << quote(values[i]);
            out << ",\"pushed\":" << (pushed?"true":"false") << ",\"text\":" << quote(result) << ",\"bytes\":" << bytes << "}\n";
            out.flush();
        }
#ifndef CIV5_HOST_X64
        if (!Localization::Shutdown()) return 2;
#endif
        return out ? 0 : 3;
    }
    const char* keys[]={"TXT_KEY_BUILD_TERRACE_FARM","TXT_KEY_IMPROVEMENT_TERRACE_FARM",
        "R1_UNDEFINED_KEY"};
    const char* literals[]={"before {TXT_KEY_IMPROVEMENT_TERRACE_FARM} after",
        "{TXT_KEY_IMPROVEMENT_TERRACE_FARM}/{TXT_KEY_IMPROVEMENT_TERRACE_FARM}",
        "nested {TXT_KEY_BUILD_TERRACE_FARM}","missing {R1_UNDEFINED_KEY}","plain text"};
    for (int i=0;i<8;++i) {
        const char* input=i<3 ? keys[i] : literals[i-3];
        Localization::String text=i<3 ? Localization::Lookup(input) : Localization::String(input);
        size_t baseBytes=0, bytes=0;
        std::string base=text.GetBaseString(baseBytes);
        out << "{\"input\":" << quote(input) << ",\"base\":" << quote(base.c_str()) << ",\"base_bytes\":" << baseBytes;
        out.flush();
        const char* result=text.toUTF8(bytes);
        out << ",\"text\":" << quote(result) << ",\"bytes\":" << bytes << ",\"repeat\":" << quote(text.toUTF8()) << "}\n";
        out.flush();
        if (!out) return 3;
    }
#ifndef CIV5_HOST_X64
    if (!Localization::Shutdown()) return 2;
#endif
    return 0;
}
