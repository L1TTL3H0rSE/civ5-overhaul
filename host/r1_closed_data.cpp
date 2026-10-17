// R1 en_US adapter over the public String layout and the private localization database.
#include "CvGameCoreDLLPCH.h"
#include "r1_journal.h"
#include "r1_localization_trace.h"
#include "cl5_text_provenance.h"
#include "core/civ5core64.h"
#include <iomanip>
#include <locale>
#include <float.h>
#include "cl11_case.h"

static std::vector<Localization::SingleFormString> localizationForms(const Localization::SharedString& base) {
    size_t bytes; const char* text=base.GetString(bytes); std::vector<Localization::SingleFormString> forms;
    const char* start=text; int braces=0;
    for(const char* p=text;;++p) {
        if(*p=='{') ++braces; else if(*p=='}') --braces;
        if(!*p || (*p=='|' && !braces)) {
            forms.push_back(Localization::SingleFormString(Localization::SharedString(start,p-start),bytes?1:size_t(-1)));
            if(!*p) break;
            start=p+1;
        }
    }
    return forms;
}

static const char* lookupOrigin = "DLL caller buffer (borrowed)";
struct LookupOrigin {
    const char* previous;
    LookupOrigin(const char* origin) : previous(lookupOrigin) { lookupOrigin = origin; }
    ~LookupOrigin() { lookupOrigin = previous; }
};

static Database::Connection* textDatabase = NULL;
static std::string formatterLocale="en_US";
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
    formatterLocale=language;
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
const Localization::SharedString& Localization::SingleFormString::GetBaseString() const { return m_BaseString; }
size_t Localization::SingleFormString::GetPlurality() const { return m_Plurality; }
bool Localization::String::SetPlurality(size_t plurality) {
    if(m_Forms.empty()) m_Forms=localizationForms(m_BaseString);
    for(size_t i=0;i<m_Forms.size();++i) m_Forms[i].m_Plurality=plurality;
    m_ComposedNullTerminated = SharedString();
    return true;
}
bool Localization::String::SetPlurality(const char* text,size_t length) {
    if(!text || !length) return false;
    if(m_Forms.empty()) m_Forms=localizationForms(m_BaseString);
    std::string value(text,length); std::vector<size_t> values; size_t start=0;
    for(;;) {
        size_t end=value.find('|',start); std::string part=value.substr(start,end==std::string::npos?end:end-start);
        if(part.empty() || part.find_first_not_of("0123456789")!=std::string::npos) return false;
        values.push_back((size_t)strtoul(part.c_str(),NULL,10));
        if(end==std::string::npos) break;
        start=end+1;
    }
    if(values.size()!=1 && values.size()!=m_Forms.size()) return false;
    for(size_t i=0;i<m_Forms.size();++i) m_Forms[i].m_Plurality=values[values.size()==1?0:i];
    m_ComposedNullTerminated=SharedString(); return true;
}
size_t Localization::String::GetNumForms() const { return m_Forms.empty()?localizationForms(m_BaseString).size():m_Forms.size(); }
bool Localization::String::HasForm(int form) const { return form>0 && (size_t)form<=GetNumForms(); }
size_t Localization::String::GetFormByPlurality(int plurality,int offset) const {
    if(offset<0) return 0;
    for(size_t i=1;i<=GetNumForms();++i) if(GetPlurality(i)==(size_t)plurality && offset--==0) return i;
    return 0;
}
bool Localization::String::HasFormByPlurality(int plurality,int offset) const { return GetFormByPlurality(plurality,offset)!=0; }

__declspec(dllexport) bool Localization::Shutdown() {
    r1_call("Localization::Shutdown");
    bool initialized = textDatabase != NULL;
    textDatabase = NULL; // The host owns the connection and closes it after dictionary shutdown.
    cl5Lookups.clear(); cl5RenderedText.clear(); cl5RenderedBytes=0;
    return initialized;
}
bool Localization::String::SetGender(const char* text, size_t length) {
    if(!text) return false;
    if(m_Forms.empty()) m_Forms=localizationForms(m_BaseString);
    std::string value(text,length); size_t start=0,form=1;
    if(value.find('|')==std::string::npos) {
        for(size_t i=1;i<=m_Forms.size();++i) if(!SetGender(i,text,length)) return false;
        return true;
    }
    for(;;) {
        size_t end=value.find('|',start); std::string part=value.substr(start,end==std::string::npos?end:end-start);
        if(!SetGender(form++,part.c_str(),part.size())) return false;
        if(end==std::string::npos) break;
        start=end+1;
    }
    return form==m_Forms.size()+1;
}
bool Localization::String::SetGender(size_t form,const char* text,size_t length) {
    if(m_Forms.empty()) m_Forms=localizationForms(m_BaseString);
    if(!text || !form || form>m_Forms.size()) return false;
    std::string value(text, length);
    size_t colon = value.find(':');
    std::string gender = value.substr(0, colon);
    if (gender != "neuter" && gender != "masculine" && gender != "feminine")
        r1_unsupported("Localization::String::SetGender.gender", r1_quote(value.c_str()).c_str());
    m_Forms[form-1].m_Gender = gender == "masculine" ? GENDER_MASCULINE : gender == "feminine" ? GENDER_FEMININE : GENDER_NEUTER;
    m_Forms[form-1].m_Traits.clear();
    if (colon != std::string::npos) {
        std::string trait = value.substr(colon + 1);
        if (trait != "an" && trait != "the" && trait != "no_article")
            r1_unsupported("Localization::String::SetGender.trait", r1_quote(value.c_str()).c_str());
        m_Forms[form-1].m_Traits.push_back(trait);
    }
    m_ComposedNullTerminated = SharedString();
    return true;
}
bool Localization::String::HasFormByGender(const char* text, size_t length, int offset) const {
    return GetFormByGender(text,length,offset)!=0;
}
Localization::Gender Localization::String::GetGender(size_t form) const {
    if(!form || form>GetNumForms()) r1_unsupported("Localization::String::GetGender.form");
    return m_Forms.empty()?GENDER_NEUTER:(Gender)m_Forms[form-1].m_Gender;
}
size_t Localization::String::GetFormByGender(const char* text,size_t length,int offset) const {
    if(!text || offset<0) return 0;
    std::string value(text, length);
    size_t colon=value.find(':'); std::string gender=value.substr(0,colon);
    if(gender!="*" && gender!="neuter" && gender!="masculine" && gender!="feminine")
        r1_unsupported("Localization::String::HasFormByGender.profile", r1_quote(value.c_str()).c_str());
    for(size_t i=1;i<=GetNumForms();++i) {
        Gender actual=GetGender(i);
        bool match=gender=="*" || actual==(gender=="masculine"?GENDER_MASCULINE:gender=="feminine"?GENDER_FEMININE:GENDER_NEUTER);
        if(colon!=std::string::npos) match=match && !m_Forms.empty() && std::find(m_Forms[i-1].m_Traits.begin(),m_Forms[i-1].m_Traits.end(),value.substr(colon+1))!=m_Forms[i-1].m_Traits.end();
        if(match && offset--==0) return i;
    }
    return 0;
}
size_t Localization::String::GetPlurality(size_t form) const {
    if(!form || form>GetNumForms()) r1_unsupported("Localization::String::GetPlurality.form");
    return m_Forms.empty() ? (IsEmpty() ? size_t(-1) : 1) : m_Forms[form-1].GetPlurality();
}
Localization::ParameterArgument::ParameterArgument(const ParameterArgument& other)
    : m_str(other.m_str), m_type(other.m_type) { m_value = other.m_value; }
Localization::ParameterArgument::ParameterArgument(const String& value)
    : m_str(new String(value)), m_type(ARGTYPE_STRING) { m_value.i64 = 0; }
Localization::ParameterArgument::ParameterArgument(const int value) : m_type(ARGTYPE_INT) { m_value.i64 = value; }
Localization::ParameterArgument::ParameterArgument(const __int64 value) : m_type(ARGTYPE_INT64) { m_value.i64=value; }
Localization::ParameterArgument::ParameterArgument(const float value) : m_type(ARGTYPE_FLOAT) { m_value.f=value; }
Localization::ParameterArgument::ParameterArgument(const double value) : m_type(ARGTYPE_DOUBLE) { m_value.d=value; }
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
bool Localization::String::PushArgument(const String& value) {
    size_t bytes; const char* base=value.GetBaseString(bytes);
    // Diplomacy implicitly constructs String(key), bypassing the char* overload's lookup.
    // Keep composed strings and explicit grammatical forms intact.
    if(value.m_arguments.empty() && value.m_Forms.empty() && bytes>=8 && !strncmp(base,"TXT_KEY_",8)
        && strspn(base,"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_")==bytes) {
        LookupOrigin origin("adapter String argument text key");
        return PushArgument(ParameterArgument(Lookup(base)));
    }
    return PushArgument(ParameterArgument(value));
}
bool Localization::String::PushArgument(int value) {
    char args[48]; sprintf(args, "[%d]", value); r1_call("Localization::String::PushArgument.int", args);
    return PushArgument(ParameterArgument(value));
}
bool Localization::String::PushArgument(__int64 value) { return PushArgument(ParameterArgument(value)); }
bool Localization::String::PushArgument(float value) { return PushArgument(ParameterArgument(value)); }
bool Localization::String::PushArgument(double value) { return PushArgument(ParameterArgument(value)); }
bool Localization::String::PushArgument(const ParameterArgument& value) {
    m_arguments.push_back(value); m_ComposedNullTerminated = SharedString(); return true;
}
static std::string trimText(const std::string& text) {
    size_t begin = text.find_first_not_of(" \t\r\n"), end = text.find_last_not_of(" \t\r\n");
    return begin == std::string::npos ? "" : text.substr(begin, end - begin + 1);
}
#include "cl7_localization.h"
static bool cl10MissingArgumentEmpty=false;
static std::string argumentText(const Localization::ParameterArgument& arg, const std::string& transform) {
    if(arg.m_type==Localization::ParameterArgument::ARGTYPE_STRING
        && (transform=="upper" || transform=="lower")) {
        size_t bytes;const char* base=arg.m_str->GetBaseString(bytes);
        cl11case::decode(std::string(base,bytes));
        const char* text=arg.m_str->toUTF8(bytes);
        return cl11case::map(std::string(text,bytes),transform=="upper",formatterLocale.c_str());
    }
    if(transform.compare(0,7,"plural ")==0 || transform.compare(0,7,"gender ")==0) return cl7Choice(arg,transform);
    if (arg.m_type == Localization::ParameterArgument::ARGTYPE_STRING && (transform.empty() || transform == "textkey")) return arg.m_str->toUTF8();
    if(arg.m_type!=Localization::ParameterArgument::ARGTYPE_STRING && (transform.empty() || transform=="number" || transform.compare(0,7,"number ")==0))
        return cl7Number(arg,transform.size()>6?trimText(transform.substr(7)):"",transform.empty());
    r1_unsupported("Localization::String::toUTF8.transform", r1_quote(transform.c_str()).c_str());
}
struct Cl10MissingArgument {};
static void checkTextArgument(unsigned long index,size_t count,const std::string& key,const char* operation) {
    if(index<=count) return;
    if(!cl10MissingArgumentEmpty) r1_unsupported(operation,r1_quote(key.c_str()).c_str());
    r1_call("CL10.Locale.MissingArgument",r1_quote(key.c_str()).c_str());
    throw Cl10MissingArgument();
}
static std::string composeReferences(const char* text, unsigned depth, const std::vector<Localization::ParameterArgument>& arguments) {
    if (depth == 32) r1_unsupported("Localization::String::toUTF8.reference_depth");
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
            if (!index || (*suffix && *suffix != '_' && *suffix != ':') ||
                label.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_") != std::string::npos)
                r1_unsupported("Localization::String::toUTF8.argument", r1_quote(key.c_str()).c_str());
            checkTextArgument(index,arguments.size(),key,"Localization::String::toUTF8.argument");
            std::string transform=colon==std::string::npos?"":trimText(key.substr(colon+1));
            std::string value=argumentText(arguments[index-1],transform);
            composed += transform.compare(0,7,"plural ")==0 || transform.compare(0,7,"gender ")==0 ? composeReferences(value.c_str(),depth+1,arguments):value;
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
            if (!index || (*suffix && *suffix != '_') ||
                parameter.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_") != std::string::npos)
                r1_unsupported("Localization::String::toUTF8.invocation_argument", r1_quote(key.c_str()).c_str());
            checkTextArgument(index,arguments.size(),key,"Localization::String::toUTF8.invocation_argument");
            LookupOrigin origin("adapter composeReferences local name");
            Localization::String nested = Localization::Lookup(name.c_str());
            std::vector<Localization::ParameterArgument> forwarded(1, arguments[index - 1]);
            size_t bytes; const char* base=nested.GetBaseString(bytes);
            std::vector<Localization::SingleFormString> forms=localizationForms(Localization::SharedString(base,bytes));
            composed += composeReferences(forms[0].GetBaseString().GetString(bytes), depth + 1, forwarded);
            if (composed.size() > 1024 * 1024) r1_unsupported("Localization::String::toUTF8.reference_size");
            p = end + 1; continue;
        }
        if (key.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_") != std::string::npos)
            r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
        LookupOrigin origin("adapter composeReferences local key");
        Localization::String nested = Localization::Lookup(key.c_str());
        size_t bytes; const char* base=nested.GetBaseString(bytes); std::vector<Localization::SingleFormString> forms=localizationForms(Localization::SharedString(base,bytes));
        composed += composeReferences(forms[0].GetBaseString().GetString(bytes), depth + 1, arguments);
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
    if (!HasForm(form))
        r1_unsupported("Localization::String::toUTF8.composition", ("[" + r1_quote(text) + "]").c_str());
    if(m_Forms.empty()) m_Forms=localizationForms(m_BaseString);
    text=m_Forms[form-1].m_BaseString.GetString(bytes);
    const char* separator = strchr(text, '|');
    if (!separator && !strchr(text, '{') && !strchr(text, '}')) { cl5RememberText(this,text,m_arguments); return text; }
    const char* cached = m_ComposedNullTerminated.GetString(bytes);
    if (form==1 && bytes) { cl5RememberText(this,cached,m_arguments); return cached; }
    std::string composed = composeReferences(text, 0, m_arguments);
    SharedString& storage=form==1?m_ComposedNullTerminated:m_Forms[form-1].m_ComposedString;
    storage = SharedString(composed.c_str(), composed.size());
    r1_call("Localization::String::toUTF8.composed", ("[" + r1_quote(text) + "," + r1_quote(composed.c_str()) + "]").c_str());
    const char* result=storage.GetString(bytes); cl5RememberText(this,result,m_arguments); return result;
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
        if(!result.SetPlurality(plurality,strlen(plurality))) r1_unsupported("Localization::Lookup.plurality",args.c_str());
    }
    const char* gender = row.GetText(2);
    if (gender && *gender) result.SetGender(gender, strlen(gender));
    return result;
}

static const char* localizeText(const char* key,const civ5core_text_argument* args,uint32_t count,int form) {
    static std::string result;
    if(!key || count>32 || (count && !args) || form<1) return NULL;
    Localization::String text=Localization::Lookup(key);
    if(!text.HasForm(form)) return NULL;
    for(uint32_t i=0;i<count;++i) {
        const civ5core_text_argument& arg=args[i];
        if(arg.type==0) { if(arg.integer<INT_MIN || arg.integer>INT_MAX) return NULL; text.PushArgument((int)arg.integer); }
        else if(arg.type==1) text.PushArgument((__int64)arg.integer);
        else if(arg.type==2 || arg.type==3) {
            if(!_finite(arg.decimal) || (arg.type==2 && !_finite((float)arg.decimal))) return NULL;
            if(arg.type==2) text.PushArgument((float)arg.decimal); else text.PushArgument(arg.decimal);
        } else if(arg.type==4) { if(!arg.text) return NULL; text.PushArgument(arg.text); }
        else return NULL;
    }
    size_t bytes; const char* value=text.toUTF8(bytes,form); result.assign(value,bytes); return result.c_str();
}
extern "C" __declspec(dllexport) const char* Civ5CL7Localize(const char* key,const civ5core_text_argument* args,uint32_t count,int form) {
    try { return localizeText(key,args,count,form); }
    catch(const cl11case::InvalidText&) { r1_call("CL11.Locale.InvalidUTF8Case");return NULL; }
}
extern "C" __declspec(dllexport) const char* Civ5CL10Localize(const char* key,const civ5core_text_argument* args,uint32_t count,int form) {
    struct Scope {
        bool previous;
        Scope():previous(cl10MissingArgumentEmpty) { cl10MissingArgumentEmpty=true; }
        ~Scope() { cl10MissingArgumentEmpty=previous; }
    } scope;
    try { return localizeText(key,args,count,form); }
    catch(const Cl10MissingArgument&) { return ""; }
    catch(const cl11case::InvalidText&) { r1_call("CL11.Locale.InvalidUTF8Case");return NULL; }
}
// Test-only scoped formatter locale. Does not switch the loaded en_US dictionary.
extern "C" __declspec(dllexport) const char* Civ5CL11CaseProbe(const char* key,const civ5core_text_argument* args,uint32_t count,int form,const char* locale) {
    char lab[8]={0};
    if(GetEnvironmentVariableA("CIV5_CL11_CASE_LAB",lab,sizeof lab)!=1 || lab[0]!='1' || !locale || strlen(locale)>64) return NULL;
    struct Scope {
        std::string previous;
        Scope(const char* locale):previous(formatterLocale) { formatterLocale=locale; }
        ~Scope() { formatterLocale=previous; }
    } scope(locale);
    return Civ5CL10Localize(key,args,count,form);
}

// Exercise the native diplomacy String overload, independently of the C ABI char* path.
extern "C" __declspec(dllexport) const char* Civ5CL12StringProbe(const char* key,const char* argument) {
    char lab[8]={0};
    if(GetEnvironmentVariableA("CIV5_CL12_READ_LAB",lab,sizeof lab)!=1 || lab[0]!='1' || !key || !argument) return NULL;
    static std::string result;
    Localization::String text=Localization::Lookup(key);
    text.PushArgument(Localization::String(argument));
    result=text.toUTF8(); return result.c_str();
}
