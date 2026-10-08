// Minimal Localization lifetime from CvLocalization.h; composition stays unsupported.
#include "CvGameCoreDLLPCH.h"
#include "r1_journal.h"

static Database::Connection* textDatabase = NULL;
// R1's dictionary is shared by calling this DLL export, never a second host-local copy.
__declspec(dllexport) bool Localization::Initialize(const wchar_t* icu, Database::Connection& db,
    const char* table, const char* language, bool disableFallback) {
    std::string args = "[" + r1_quote(table) + "," + r1_quote(language) + "," + (disableFallback ? "true" : "false") + "]";
    r1_call("Localization::Initialize", args.c_str());
    if (icu || !table || strcmp(table, "Languages") || !language || strcmp(language, "en_US") || disableFallback)
        r1_unsupported("Localization::Initialize.profile", args.c_str());
    Database::Results row;
    if (!db.Execute(row, "SELECT TableName FROM Languages WHERE Type='en_US'") || !row.Step() ||
        !row.GetText(0) || strcmp(row.GetText(0), "Language_en_US")) return false;
    row.Release();
    if (!db.Execute(row, "SELECT Tag, Text FROM Language_en_US LIMIT 1") || !row.Step()) return false;
    textDatabase = &db;
    return true;
}

Localization::SharedString::SharedString() : m_BufferLength(0), m_offset(0), m_length(0) {
    r1_call("Localization::SharedString::SharedString");
}
Localization::String::String() : m_pkLanguage(NULL) {
    r1_call("Localization::String::String");
}
Localization::String::~String() { r1_call("Localization::String::~String"); }
Localization::String Localization::String::Empty;
