// R1 en_US adapter over the public String layout and the private localization database.
#include "CvGameCoreDLLPCH.h"
#include "r1_journal.h"
#include "r1_localization_trace.h"
#include "cl5_text_provenance.h"

static const char* lookupOrigin = "DLL caller buffer (borrowed)";
struct LookupOrigin {
    const char* previous;
    LookupOrigin(const char* origin) : previous(lookupOrigin) { lookupOrigin = origin; }
    ~LookupOrigin() { lookupOrigin = previous; }
};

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
    cl5CopyLookup(this,&other);
}
Localization::String& Localization::String::operator=(const String& other) {
    r1_call("Localization::String::operator=.copy");
    m_BaseString = other.m_BaseString; m_ComposedNullTerminated = other.m_ComposedNullTerminated;
    m_arguments = other.m_arguments; m_Forms = other.m_Forms; m_pkLanguage = other.m_pkLanguage;
    cl5CopyLookup(this,&other);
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
Localization::SingleFormString::SingleFormString(const SharedString& text, size_t plurality, Gender gender)
    : m_BaseString(text), m_Plurality(plurality), m_Gender(gender), m_Composed(false), m_Parsed(false) {}
Localization::SingleFormString::~SingleFormString() {}
size_t Localization::SingleFormString::GetPlurality() const { return m_Plurality; }
bool Localization::String::SetPlurality(size_t plurality) {
    m_Forms.clear(); m_Forms.push_back(SingleFormString(m_BaseString, plurality));
    m_ComposedNullTerminated = SharedString();
    return true;
}

__declspec(dllexport) bool Localization::Shutdown() {
    r1_call("Localization::Shutdown");
    bool initialized = textDatabase != NULL;
    textDatabase = NULL; // The host owns the connection and closes it after dictionary shutdown.
    cl5Lookups.clear(); cl5RenderedText.clear(); cl5RenderedBytes=0;
    return initialized;
}
bool Localization::String::SetGender(const char* text, size_t length) {
    std::string value(text, length);
    size_t colon = value.find(':');
    std::string gender = value.substr(0, colon);
    if (gender != "neuter" && gender != "masculine" && gender != "feminine")
        r1_unsupported("Localization::String::SetGender.gender", r1_quote(value.c_str()).c_str());
    if (m_Forms.empty()) m_Forms.push_back(SingleFormString(m_BaseString, GetPlurality()));
    m_Forms[0].m_Gender = gender == "masculine" ? GENDER_MASCULINE : gender == "feminine" ? GENDER_FEMININE : GENDER_NEUTER;
    m_Forms[0].m_Traits.clear();
    if (colon != std::string::npos) {
        std::string trait = value.substr(colon + 1);
        if (trait != "an" && trait != "the" && trait != "no_article")
            r1_unsupported("Localization::String::SetGender.trait", r1_quote(value.c_str()).c_str());
        m_Forms[0].m_Traits.push_back(trait);
    }
    m_ComposedNullTerminated = SharedString();
    return true;
}
bool Localization::String::HasFormByGender(const char* text, size_t length, int offset) const {
    std::string value(text, length);
    if (offset || (value != "*:an" && value != "*:the" && value != "*:no_article"))
        r1_unsupported("Localization::String::HasFormByGender.profile", r1_quote(value.c_str()).c_str());
    return !m_Forms.empty() && !m_Forms[0].m_Traits.empty() && m_Forms[0].m_Traits[0] == value.substr(2);
}
size_t Localization::String::GetPlurality(size_t form) const {
    if (form != 1) r1_unsupported("Localization::String::GetPlurality.form");
    return m_Forms.empty() ? (IsEmpty() ? size_t(-1) : 1) : m_Forms[0].GetPlurality();
}
Localization::ParameterArgument::ParameterArgument(const ParameterArgument& other)
    : m_str(other.m_str), m_type(other.m_type) { m_value = other.m_value; }
Localization::ParameterArgument::ParameterArgument(const String& value)
    : m_str(new String(value)), m_type(ARGTYPE_STRING) { m_value.i64 = 0; }
Localization::ParameterArgument::ParameterArgument(const int value) : m_type(ARGTYPE_INT) { m_value.i64 = value; }
bool Localization::String::PushArgument(const char* text) {
    if (!text) r1_unsupported("Localization::String::PushArgument.null");
    return PushArgument(text, strlen(text));
}
bool Localization::String::PushArgument(const char* text, size_t length) {
    if (!text || memchr(text, 0, length)) r1_unsupported("Localization::String::PushArgument.text");
    std::string value(text, length);
    r1_call("Localization::String::PushArgument.text", ("[" + r1_quote(value.c_str()) + "]").c_str());
    LookupOrigin origin("adapter PushArgument local std::string");
    return PushArgument(Lookup(value.c_str()));
}
bool Localization::String::PushArgument(const String& value) { return PushArgument(ParameterArgument(value)); }
bool Localization::String::PushArgument(int value) {
    char args[48]; sprintf(args, "[%d]", value); r1_call("Localization::String::PushArgument.int", args);
    return PushArgument(ParameterArgument(value));
}
bool Localization::String::PushArgument(const ParameterArgument& value) {
    m_arguments.push_back(value); m_ComposedNullTerminated = SharedString(); return true;
}
static std::string trimText(const std::string& text) {
    size_t begin = text.find_first_not_of(" \t\r\n"), end = text.find_last_not_of(" \t\r\n");
    return begin == std::string::npos ? "" : text.substr(begin, end - begin + 1);
}
static std::string argumentText(const Localization::ParameterArgument& arg, const std::string& transform) {
    bool upperArticle = transform == "gender *:an?An {1}; *:the?The {1}; *:no_article?{1}; other?A {1};";
    if ((upperArticle || transform == "gender *:an?an {1}; *:the?the {1}; *:no_article?{1}; other?a {1};") &&
        arg.m_type == Localization::ParameterArgument::ARGTYPE_STRING) {
        const char* article = arg.m_str->HasFormByGender("*:an", 4, 0) ? (upperArticle ? "An " : "an ") :
            arg.m_str->HasFormByGender("*:the", 5, 0) ? (upperArticle ? "The " : "the ") :
            arg.m_str->HasFormByGender("*:no_article", 12, 0) ? "" : (upperArticle ? "A " : "a ");
        return std::string(article) + arg.m_str->toUTF8();
    }
    if (transform.compare(0, 7, "plural ") == 0) {
        size_t plurality = arg.m_type == Localization::ParameterArgument::ARGTYPE_STRING ? arg.m_str->GetPlurality() :
            arg.m_type == Localization::ParameterArgument::ARGTYPE_INT ? (arg.m_value.i == 1 ? 1 : 2) : 0;
        if (transform == "plural 1?has; 2?have;") return plurality == 1 ? "has" : plurality == 2 ? "have" : "";
        if (transform == "plural 1?is; 2?are;") return plurality == 1 ? "is" : plurality == 2 ? "are" : "";
        size_t split = transform.find("; other?"), last = transform.rfind(';');
        if (transform.compare(0, 9, "plural 1?") || split == std::string::npos || last != transform.size() - 1)
            r1_unsupported("Localization::String::toUTF8.plural", r1_quote(transform.c_str()).c_str());
        return plurality == 1 ? transform.substr(9, split - 9) : transform.substr(split + 8, last - split - 8);
    }
    if (arg.m_type == Localization::ParameterArgument::ARGTYPE_STRING && (transform.empty() || transform == "textkey")) return arg.m_str->toUTF8();
    if (arg.m_type == Localization::ParameterArgument::ARGTYPE_INT && (transform.empty() || transform == "number" || transform == "number #")) {
        char number[48]; sprintf(number, "%d", arg.m_value.i);
        std::string value(number);
        if (transform == "number") for (int i = (int)value.size() - 3; i > (value[0] == '-' ? 1 : 0); i -= 3) value.insert(i, ",");
        return value;
    }
    r1_unsupported("Localization::String::toUTF8.transform", r1_quote(transform.c_str()).c_str());
}
static std::string composeReferences(const char* text, unsigned depth, const std::vector<Localization::ParameterArgument>& arguments) {
    if (depth == 32) r1_unsupported("Localization::String::toUTF8.reference_depth");
    const char* separator = strchr(text, '|');
    std::string firstForm = separator ? std::string(text, separator) : text;
    text = firstForm.c_str();
    std::string composed;
    for (const char* p = text; *p;) {
        if (*p == '}') r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
        if (*p != '{') { composed += *p++; continue; }
        const char* end = p + 1;
        unsigned nesting = 1;
        for (; *end; ++end) {
            if (*end == '{') ++nesting;
            if (*end == '}' && !--nesting) break;
        }
        if (!*end) end = NULL;
        if (!end || end == p + 1)
            r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
        std::string key(p + 1, end);
        if (key.size() > 1 && key[0] == '@' && key[1] >= '0' && key[1] <= '9') key.erase(0, 1);
        if (key[0] >= '0' && key[0] <= '9') {
            char* suffix; unsigned long index = strtoul(key.c_str(), &suffix, 10);
            size_t colon = key.find(':');
            std::string label = key.substr(0, colon);
            if (!index || index > arguments.size() || (*suffix && *suffix != '_' && *suffix != ':') ||
                label.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_") != std::string::npos)
                r1_unsupported("Localization::String::toUTF8.argument", r1_quote(key.c_str()).c_str());
            composed += argumentText(arguments[index - 1], colon == std::string::npos ? "" : trimText(key.substr(colon + 1)));
            if (composed.size() > 1024 * 1024) r1_unsupported("Localization::String::toUTF8.reference_size");
            p = end + 1; continue;
        }
        size_t invoke = key.find(" << {");
        if (invoke != std::string::npos) {
            std::string name = key.substr(0, invoke), parameter = key.substr(invoke + 5);
            if (name.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_") != std::string::npos ||
                parameter.empty() || parameter[parameter.size() - 1] != '}')
                r1_unsupported("Localization::String::toUTF8.invocation", r1_quote(key.c_str()).c_str());
            parameter.erase(parameter.size() - 1);
            if (!parameter.empty() && parameter[0] == '@') parameter.erase(0, 1);
            char* suffix; unsigned long index = strtoul(parameter.c_str(), &suffix, 10);
            if (!index || index > arguments.size() || (*suffix && *suffix != '_') ||
                parameter.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_") != std::string::npos)
                r1_unsupported("Localization::String::toUTF8.invocation_argument", r1_quote(key.c_str()).c_str());
            LookupOrigin origin("adapter composeReferences local name");
            Localization::String nested = Localization::Lookup(name.c_str());
            std::vector<Localization::ParameterArgument> forwarded(1, arguments[index - 1]);
            size_t bytes;
            composed += composeReferences(nested.GetBaseString(bytes), depth + 1, forwarded);
            if (composed.size() > 1024 * 1024) r1_unsupported("Localization::String::toUTF8.reference_size");
            p = end + 1; continue;
        }
        if (key.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_") != std::string::npos)
            r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
        LookupOrigin origin("adapter composeReferences local key");
        Localization::String nested = Localization::Lookup(key.c_str());
        size_t bytes;
        composed += composeReferences(nested.GetBaseString(bytes), depth + 1, arguments);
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
    // shortcut: measured form-1 references, textkey, text/int arguments, plural 1/other and measured article grammar only; extend on a measured core refusal.
    if (form != 1)
        r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
    const char* separator = strchr(text, '|');
    if (!separator && !strchr(text, '{') && !strchr(text, '}')) { cl5RememberText(this,text,m_arguments); return text; }
    const char* cached = m_ComposedNullTerminated.GetString(bytes);
    if (bytes) { cl5RememberText(this,cached,m_arguments); return cached; }
    std::string composed = composeReferences(text, 0, m_arguments);
    m_ComposedNullTerminated = SharedString(composed.c_str(), composed.size());
    r1_call("Localization::String::toUTF8.composed", ("[" + r1_quote(text) + "," + r1_quote(composed.c_str()) + "]").c_str());
    const char* result=m_ComposedNullTerminated.GetString(bytes); cl5RememberText(this,result,m_arguments); return result;
}
Localization::String::~String() { cl5Lookups.erase(this); r1_call("Localization::String::~String"); }
Localization::String Localization::String::Empty;

Localization::String Localization::Lookup(const char* key) {
    r9_name_trace("Lookup.entry", lookupOrigin, NULL, key);
    std::string args = "[" + r1_quote(key) + "]";
    r1_call("Localization::Lookup", args.c_str());
    r9_name_trace("Lookup.after_journal", lookupOrigin, NULL, key);
    if (!textDatabase || !key) r1_unsupported("Localization::Lookup.arguments", args.c_str());
    Database::Results row;
    if (!textDatabase->Execute(row, "SELECT Text, Plurality, Gender FROM Language_en_US WHERE Tag = ? COLLATE BINARY") || !row.Bind(1, key))
        r1_unsupported("Localization::Lookup.query", args.c_str());
    if (!row.Step()) {
        if (textDatabase->ErrorCode() != 101) r1_unsupported("Localization::Lookup.step", args.c_str());
        // CvGameCoreUtils.h GetLocalizedText falls back to the input key when text is unavailable.
        r1_call("Localization::Lookup.missing_key_fallback", args.c_str());
        String fallback(key); cl5Lookups[&fallback]=Cl5Lookup(key,false); return fallback;
    }
    const char* text = row.GetText(0);
    if (!text) {
        // Original x86 Lookup returns an empty String for a SQL NULL Text (R4 native probe).
        r1_call("Localization::Lookup.null_text_empty", args.c_str());
        text = "";
    }
    r1_call("Localization::Lookup.resolved", ("[" + r1_quote(key) + "," + r1_quote(text) + "]").c_str());
    String result(text);
    cl5Lookups[&result]=Cl5Lookup(key,true);
    const char* plurality = row.GetText(1);
    if (plurality && *plurality) {
        if (strcmp(plurality, "1|2") && strspn(plurality, "0123456789") != strlen(plurality)) r1_unsupported("Localization::Lookup.plurality", args.c_str());
        result.SetPlurality((size_t)strtoul(plurality, NULL, 10));
    }
    const char* gender = row.GetText(2);
    if (gender && *gender) result.SetGender(gender, strlen(gender));
    return result;
}
