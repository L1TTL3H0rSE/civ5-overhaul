#ifndef CL11_CASE_H
#define CL11_CASE_H
#include <string>
#include <vector>
#include <stdexcept>

namespace cl11case {
#include "cl11_case_data.h"
struct InvalidText : std::runtime_error {
    InvalidText() : std::runtime_error("case conversion requires valid UTF-8 without NUL (maximum 1 MiB)") {}
};
static void append16(std::wstring& text,unsigned cp) {
    if(cp<=0xffff) text+=(wchar_t)cp;
    else { cp-=0x10000; text+=(wchar_t)(0xd800+(cp>>10)); text+=(wchar_t)(0xdc00+(cp&1023)); }
}
static std::wstring decode(const std::string& text) {
    if(text.size()>1048576) throw InvalidText();
    std::wstring result;
    for(size_t i=0;i<text.size();) {
        unsigned cp=(unsigned char)text[i++], count=0, minimum=0;
        if(cp==0) throw InvalidText();
        if(cp<0x80) {}
        else if(cp>=0xc2 && cp<=0xdf) { cp&=31;count=1;minimum=0x80; }
        else if(cp>=0xe0 && cp<=0xef) { cp&=15;count=2;minimum=0x800; }
        else if(cp>=0xf0 && cp<=0xf4) { cp&=7;count=3;minimum=0x10000; }
        else throw InvalidText();
        if(i+count>text.size()) throw InvalidText();
        for(unsigned j=0;j<count;++j) {
            unsigned next=(unsigned char)text[i++];
            if((next&0xc0)!=0x80) throw InvalidText();
            cp=(cp<<6)|(next&63);
        }
        if(cp<minimum || cp>0x10ffff || (cp>=0xd800 && cp<=0xdfff)) throw InvalidText();
        append16(result,cp);
    }
    return result;
}
static std::vector<unsigned> points(const std::wstring& text) {
    std::vector<unsigned> result;
    for(size_t i=0;i<text.size();++i) {
        unsigned cp=(unsigned)text[i];
        if(cp>=0xd800 && cp<=0xdbff) {
            if(i+1==text.size() || text[i+1]<0xdc00 || text[i+1]>0xdfff) throw InvalidText();
            cp=0x10000+((cp-0xd800)<<10)+(text[++i]-0xdc00);
        } else if(cp>=0xdc00 && cp<=0xdfff) throw InvalidText();
        result.push_back(cp);
    }
    return result;
}
static std::string encode(const std::wstring& text) {
    std::string result;
    const std::vector<unsigned> chars=points(text);
    for(size_t i=0;i<chars.size();++i) {
        unsigned cp=chars[i];
        if(cp<0x80) result+=(char)cp;
        else if(cp<0x800) { result+=(char)(0xc0|(cp>>6));result+=(char)(0x80|(cp&63)); }
        else if(cp<0x10000) { result+=(char)(0xe0|(cp>>12));result+=(char)(0x80|((cp>>6)&63));result+=(char)(0x80|(cp&63)); }
        else { result+=(char)(0xf0|(cp>>18));result+=(char)(0x80|((cp>>12)&63));result+=(char)(0x80|((cp>>6)&63));result+=(char)(0x80|(cp&63)); }
        if(result.size()>1048576) throw InvalidText();
    }
    return result;
}
static const Property* property(unsigned cp) {
    size_t low=0,high=sizeof(properties)/sizeof(properties[0]);
    while(low<high) {
        size_t mid=low+(high-low)/2;
        if(properties[mid].last<cp) low=mid+1; else high=mid;
    }
    return low<sizeof(properties)/sizeof(properties[0]) && properties[low].first<=cp ? &properties[low] : NULL;
}
static unsigned localeClass(const char* locale) {
    std::string language;
    for(const char* p=locale; *p && *p!='_' && *p!='-' && *p!='@' && *p!='.'; ++p) {
        char c=*p;language+=c>='A' && c<='Z' ? c-'A'+'a' : c;
    }
    if(language=="tr" || language=="tur" || language=="az" || language=="aze") return 1;
    if(language=="lt" || language=="lit") return 2;
    return 0;
}
static std::string map(const std::string& text,bool upper,const char* locale) {
    // Contexts refer to the original UTF-16 string, never the mapped output.
    const std::vector<unsigned> chars=points(decode(text));
    std::vector<unsigned char> context(chars.size(),0);
    bool cased=false,soft=false,capitalI=false;
    for(size_t i=0;i<chars.size();++i) {
        context[i]=(cased?1:0)|(soft?2:0)|(capitalI?16:0);
        const Property* p=property(chars[i]);unsigned ccc=p?p->ccc:0,flags=p?p->flags:0;
        if(!(flags&2)) cased=(flags&1)!=0;
        if((flags&4) || ccc==0 || ccc==230) soft=(flags&4)!=0;
        if(chars[i]==0x49 || ccc==0 || ccc==230) capitalI=chars[i]==0x49;
    }
    bool nextCased=false,above=false,dot=false;
    for(size_t i=chars.size();i>0;) {
        --i;
        if(nextCased) context[i]&=~1;
        context[i]|=(above?4:0)|(dot?8:0);
        const Property* p=property(chars[i]);unsigned ccc=p?p->ccc:0,flags=p?p->flags:0;
        if(!(flags&2)) nextCased=(flags&1)!=0;
        if(ccc==0 || ccc==230) above=ccc==230;
        if(chars[i]==0x307 || ccc==0 || ccc==230) dot=chars[i]==0x307;
    }
    std::wstring result;unsigned language=localeClass(locale);
    for(size_t i=0;i<chars.size();++i) {
        unsigned cp=chars[i],count=1;const unsigned* mapped=&cp;
        size_t low=0,high=sizeof(mappings)/sizeof(mappings[0]);
        while(low<high) { size_t mid=low+(high-low)/2;if(mappings[mid].cp<cp) low=mid+1;else high=mid; }
        if(low<sizeof(mappings)/sizeof(mappings[0]) && mappings[low].cp==cp) {
            const Mapping& m=mappings[low];mapped=upper?m.upper:m.lower;count=upper?m.upperSize:m.lowerSize;
        }
        for(size_t s=0;s<sizeof(specials)/sizeof(specials[0]);++s) {
            const Special& rule=specials[s];
            if(rule.cp!=cp || (rule.locale && rule.locale!=language)) continue;
            unsigned c=rule.condition;
            bool match=!c || (c==6 ? !(context[i]&8) : (context[i]&(1<<(c-1)))!=0);
            if(match) { mapped=upper?rule.upper:rule.lower;count=upper?rule.upperSize:rule.lowerSize;break; }
        }
        for(unsigned n=0;n<count;++n) append16(result,mapped[n]);
        if(result.size()>1048576) throw InvalidText();
    }
    return encode(result);
}
}
#endif
