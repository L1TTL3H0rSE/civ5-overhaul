// Preserve actual lookup inputs without changing the public Localization::String layout.
#include <deque>
#include <map>
#include <iomanip>
#include <locale>
#include <sstream>
struct Cl5Lookup { std::string key; bool resolved; Cl5Lookup(const char* k="",bool r=false):key(k),resolved(r) {} };
static std::map<const Localization::String*,Cl5Lookup> cl5Lookups;
static std::deque<std::pair<std::string,std::string> > cl5RenderedText;
static size_t cl5RenderedBytes=0;
static void cl5CopyLookup(const Localization::String* to,const Localization::String* from) {
    if(to==from) return;
    cl5Lookups.erase(to);
    std::map<const Localization::String*,Cl5Lookup>::const_iterator it=cl5Lookups.find(from);
    if(it!=cl5Lookups.end()) cl5Lookups[to]=it->second;
}
static void cl5RememberText(const Localization::String* value,const char* text,const std::vector<Localization::ParameterArgument>& arguments) {
    std::map<const Localization::String*,Cl5Lookup>::const_iterator origin=cl5Lookups.find(value);
    if(origin==cl5Lookups.end() || origin->second.key.compare(0,8,"TXT_KEY_") || strlen(text)>16384) return;
    std::string json="{\"source\":\"native_localization_lookup\",\"text_key\":"+r1_quote(origin->second.key.c_str())
        +",\"resolved\":"+(origin->second.resolved?"true":"false")+",\"arguments\":[";
    for(size_t i=0;i<arguments.size();++i) {
        if(i) json+=",";
        const Localization::ParameterArgument& arg=arguments[i];
        if(arg.m_type==Localization::ParameterArgument::ARGTYPE_INT) {
            char number[48]; sprintf(number,"%d",arg.m_value.i); json+="{\"type\":\"int\",\"value\":"+std::string(number)+"}";
        } else if(arg.m_type==Localization::ParameterArgument::ARGTYPE_INT64) {
            char number[48]; sprintf(number,"%I64d",arg.m_value.i64);
            json+="{\"type\":\"int64\",\"encoding\":\"decimal\",\"value\":"+r1_quote(number)+"}";
        } else if(arg.m_type==Localization::ParameterArgument::ARGTYPE_FLOAT || arg.m_type==Localization::ParameterArgument::ARGTYPE_DOUBLE) {
            bool single=arg.m_type==Localization::ParameterArgument::ARGTYPE_FLOAT;
            std::ostringstream number; number.imbue(std::locale::classic()); number << std::setprecision(single?9:17) << (single?arg.m_value.f:arg.m_value.d);
            json+="{\"type\":"+r1_quote(single?"float":"double")+",\"value\":"+number.str()+"}";
        } else if(arg.m_type==Localization::ParameterArgument::ARGTYPE_STRING && arg.m_str) {
            size_t bytes=0; const char* base=arg.m_str->GetBaseString(bytes);
            std::map<const Localization::String*,Cl5Lookup>::const_iterator key=cl5Lookups.find(arg.m_str.get());
            json+="{\"type\":\"string\",\"base_text\":"+r1_quote(base)+",\"lookup_input\":"
                +(key==cl5Lookups.end()?"null":r1_quote(key->second.key.c_str()))+"}";
        } else json+="{\"type\":\"unavailable\"}";
    }
    json+="]}";
    if(json.size()>32768) return;
    size_t bytes=strlen(text)+json.size();
    while(!cl5RenderedText.empty() && (cl5RenderedText.size()>=256 || cl5RenderedBytes+bytes>524288)) {
        cl5RenderedBytes-=cl5RenderedText.front().first.size()+cl5RenderedText.front().second.size(); cl5RenderedText.pop_front();
    }
    cl5RenderedText.push_back(std::make_pair(std::string(text),json)); cl5RenderedBytes+=bytes;
}
extern "C" __declspec(dllexport) const char* Civ5CL5TextProvenance(const char* text) {
    static std::string result; result.clear();
    for(size_t i=cl5RenderedText.size();i>0;--i) if(cl5RenderedText[i-1].first==text) {
        if(result.empty()) result=cl5RenderedText[i-1].second;
        else if(result!=cl5RenderedText[i-1].second) return "{\"source\":\"ambiguous_native_text\",\"text_key\":null,\"arguments\":null}";
    }
    return result.empty()?"{\"source\":\"native_text_without_lookup_provenance\",\"text_key\":null,\"arguments\":null}":result.c_str();
}
