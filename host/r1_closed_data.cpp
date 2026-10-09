// R1 en_US adapter over the public String layout and the private localization database.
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
namespace {
struct DeleteText { void operator()(char* text) const { delete[] text; } };
}
Localization::SharedString::SharedString(const char* text, size_t length)
    : m_BufferLength(length), m_offset(0), m_length(length) {
    if (!text && length) r1_unsupported("Localization::SharedString.null");
    char* buffer = new char[length + 1];
    if (length) memcpy(buffer, text, length);
    buffer[length] = 0;
    m_Buffer = std::tr1::shared_ptr<char>(buffer, DeleteText());
}
Localization::SharedString::SharedString(const SharedString& other)
    : m_Buffer(other.m_Buffer), m_BufferLength(other.m_BufferLength), m_offset(other.m_offset), m_length(other.m_length) {}
Localization::SharedString& Localization::SharedString::operator=(const SharedString& other) {
    m_Buffer = other.m_Buffer; m_BufferLength = other.m_BufferLength;
    m_offset = other.m_offset; m_length = other.m_length;
    return *this;
}
const char* Localization::SharedString::GetString(size_t& length) const {
    length = m_length;
    return m_Buffer.get() ? m_Buffer.get() + m_offset : "";
}
Localization::String::String() : m_pkLanguage(NULL) {
    r1_call("Localization::String::String");
}
Localization::String::String(const char* text) : m_BaseString(text, text ? strlen(text) : 0), m_pkLanguage(NULL) {
    if (!text) r1_unsupported("Localization::String.null");
    r1_call("Localization::String::String.text", ("[" + r1_quote(text) + "]").c_str());
}
Localization::String::String(const String& other)
    : m_BaseString(other.m_BaseString), m_ComposedNullTerminated(other.m_ComposedNullTerminated),
      m_arguments(other.m_arguments), m_Forms(other.m_Forms), m_pkLanguage(other.m_pkLanguage) {
    r1_call("Localization::String::String.copy");
}
Localization::String& Localization::String::operator=(const String& other) {
    r1_call("Localization::String::operator=.copy");
    m_BaseString = other.m_BaseString; m_ComposedNullTerminated = other.m_ComposedNullTerminated;
    m_arguments = other.m_arguments; m_Forms = other.m_Forms; m_pkLanguage = other.m_pkLanguage;
    return *this;
}
Localization::String& Localization::String::operator=(const char* text) {
    return *this = String(text);
}
bool Localization::String::IsEmpty() const {
    r1_call("Localization::String::IsEmpty");
    size_t length; m_BaseString.GetString(length);
    return length == 0;
}
const char* Localization::String::GetBaseString(size_t& bytes) const {
    r1_call("Localization::String::GetBaseString");
    return m_BaseString.GetString(bytes);
}
static std::string composeReferences(const char* text, unsigned depth) {
    if (depth == 32) r1_unsupported("Localization::String::toUTF8.reference_depth");
    std::string composed;
    for (const char* p = text; *p;) {
        if (*p == '}') r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
        if (*p != '{') { composed += *p++; continue; }
        const char* end = strchr(p + 1, '}');
        if (!end || end == p + 1 || (p[1] >= '0' && p[1] <= '9'))
            r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
        std::string key(p + 1, end);
        if (key.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_") != std::string::npos)
            r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
        Localization::String nested = Localization::Lookup(key.c_str());
        size_t bytes;
        composed += composeReferences(nested.GetBaseString(bytes), depth + 1);
        if (composed.size() > 1024 * 1024) r1_unsupported("Localization::String::toUTF8.reference_size");
        p = end + 1;
    }
    if (composed.size() > 1024 * 1024) r1_unsupported("Localization::String::toUTF8.reference_size");
    return composed;
}
const char* Localization::String::toUTF8() { size_t bytes; return toUTF8(bytes); }
const char* Localization::String::toUTF8(size_t& bytes, int form) {
    r1_call("Localization::String::toUTF8");
    const char* text = m_BaseString.GetString(bytes);
    // shortcut: measured form-1 named references only (32 levels/1 MiB); other syntax awaits a core consumer and measurement.
    if (form != 1 || !m_arguments.empty())
        r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
    if (!strchr(text, '{') && !strchr(text, '}')) return text;
    const char* cached = m_ComposedNullTerminated.GetString(bytes);
    if (bytes) return cached;
    std::string composed = composeReferences(text, 0);
    m_ComposedNullTerminated = SharedString(composed.c_str(), composed.size());
    r1_call("Localization::String::toUTF8.composed", ("[" + r1_quote(text) + "," + r1_quote(composed.c_str()) + "]").c_str());
    return m_ComposedNullTerminated.GetString(bytes);
}
Localization::String::~String() { r1_call("Localization::String::~String"); }
Localization::String Localization::String::Empty;

Localization::String Localization::Lookup(const char* key) {
    std::string args = "[" + r1_quote(key) + "]";
    r1_call("Localization::Lookup", args.c_str());
    if (!textDatabase || !key) r1_unsupported("Localization::Lookup.arguments", args.c_str());
    Database::Results row;
    if (!textDatabase->Execute(row, "SELECT Text FROM Language_en_US WHERE Tag = ? COLLATE BINARY") || !row.Bind(1, key))
        r1_unsupported("Localization::Lookup.query", args.c_str());
    if (!row.Step()) {
        if (textDatabase->ErrorCode() != 101) r1_unsupported("Localization::Lookup.step", args.c_str());
        // CvGameCoreUtils.h GetLocalizedText falls back to the input key when text is unavailable.
        r1_call("Localization::Lookup.missing_key_fallback", args.c_str());
        return String(key);
    }
    const char* text = row.GetText(0);
    if (!text) r1_unsupported("Localization::Lookup.null_text", args.c_str());
    r1_call("Localization::Lookup.resolved", ("[" + r1_quote(key) + "," + r1_quote(text) + "]").c_str());
    return String(text);
}
