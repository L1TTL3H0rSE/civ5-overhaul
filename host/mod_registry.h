// Explicit loader input; never inferred from gameplay rows or installed filenames.
#include <set>
#include <string>
#include <stdexcept>
#include <fstream>
#include <climits>
#include <vector>

struct ModRegistry {
    bool supplied;
    std::set<std::string> mods, dlc;
    struct Mod { std::string id, name; int version; Mod() : version(0) {} };
    std::vector<Mod> ordered;
    ModRegistry() : supplied(false) {}

    static std::string guid(std::string id) {
        if (id.size() != 36) throw std::runtime_error("mod registry requires hyphenated GUIDs");
        for (size_t i = 0; i < id.size(); ++i) {
            if (i == 8 || i == 13 || i == 18 || i == 23) {
                if (id[i] != '-') throw std::runtime_error("invalid mod GUID");
            } else {
                if (id[i] >= 'A' && id[i] <= 'F') id[i] += 'a' - 'A';
                if (!((id[i] >= '0' && id[i] <= '9') || (id[i] >= 'a' && id[i] <= 'f')))
                    throw std::runtime_error("invalid mod GUID");
            }
        }
        return id;
    }

    struct Json {
        std::string text; size_t at;
        Json(const std::string& input) : text(input), at(0) {}
        void space() { while (at < text.size() && (text[at]==' ' || text[at]=='\r' || text[at]=='\n' || text[at]=='\t')) ++at; }
        bool take(char c) { space(); if (at == text.size() || text[at] != c) return false; ++at; return true; }
        void need(char c) { if (!take(c)) throw std::runtime_error("malformed mod registry JSON"); }
        unsigned hex4() {
            unsigned value=0;
            for (int i=0;i<4;++i) {
                if (at==text.size()) throw std::runtime_error("truncated JSON escape");
                char c=text[at++]; unsigned digit;
                if (c>='0' && c<='9') digit=c-'0'; else if (c>='a' && c<='f') digit=c-'a'+10;
                else if (c>='A' && c<='F') digit=c-'A'+10; else throw std::runtime_error("invalid JSON escape");
                value=value*16+digit;
            }
            return value;
        }
        std::string str() {
            need('"'); std::string out;
            while (at<text.size()) {
                unsigned char c=text[at++];
                if (c=='"') return out;
                if (c<32) throw std::runtime_error("JSON string contains a control byte");
                if (c=='\\') {
                    if (at==text.size()) break;
                    c=text[at++];
                    if (c=='u') {
                        unsigned code=hex4();
                        if (code>=0xd800 && code<=0xdbff) {
                            if (at+2>text.size() || text.substr(at,2)!="\\u") throw std::runtime_error("unpaired JSON surrogate");
                            at+=2; unsigned low=hex4();
                            if (low<0xdc00 || low>0xdfff) throw std::runtime_error("unpaired JSON surrogate");
                            code=0x10000+((code-0xd800)<<10)+(low-0xdc00);
                        } else if (code>=0xdc00 && code<=0xdfff) throw std::runtime_error("unpaired JSON surrogate");
                        if (code<0x80) out+=char(code);
                        else if (code<0x800) { out+=char(0xc0|(code>>6)); out+=char(0x80|(code&63)); }
                        else if (code<0x10000) { out+=char(0xe0|(code>>12)); out+=char(0x80|((code>>6)&63)); out+=char(0x80|(code&63)); }
                        else { out+=char(0xf0|(code>>18)); out+=char(0x80|((code>>12)&63)); out+=char(0x80|((code>>6)&63)); out+=char(0x80|(code&63)); }
                        continue;
                    }
                    if (c=='b') c='\b'; else if (c=='f') c='\f'; else if (c=='n') c='\n'; else if (c=='r') c='\r'; else if (c=='t') c='\t';
                    else if (c!='"' && c!='\\' && c!='/') throw std::runtime_error("invalid JSON escape");
                }
                out+=char(c);
            }
            throw std::runtime_error("unterminated JSON string");
        }
        int integer() {
            space(); size_t start=at; int n=0;
            while (at<text.size() && text[at]>='0' && text[at]<='9') {
                int digit=text[at++]-'0';
                if (n>(INT_MAX-digit)/10) throw std::runtime_error("mod version overflow");
                n=n*10+digit;
            }
            if (at==start || (at>start+1 && text[start]=='0')) throw std::runtime_error("invalid mod version");
            return n;
        }
    };

    void parse(const std::string& text) {
        if (text.size()>1024*1024) throw std::runtime_error("mod registry exceeds 1 MiB");
        ModRegistry parsed; Json j(text); std::set<std::string> keys; j.need('{');
        do {
            std::string key=j.str(); if (!keys.insert(key).second) throw std::runtime_error("duplicate registry key"); j.need(':');
            if (key=="version") { if (j.integer()!=1) throw std::runtime_error("unsupported registry version"); }
            else if (key=="mods" || key=="dlc") {
                j.need('[');
                if (!j.take(']')) {
                    do {
                        std::string id; Mod mod;
                        if (key=="dlc") id=guid(j.str());
                        else {
                            j.need('{'); std::set<std::string> fields;
                            do {
                                std::string field=j.str(); if (!fields.insert(field).second) throw std::runtime_error("duplicate mod field"); j.need(':');
                                if (field=="id") id=guid(j.str());
                                else if (field=="version") { mod.version=j.integer(); if (mod.version<1) throw std::runtime_error("mod version must be positive"); }
                                else if (field=="name") { mod.name=j.str(); if (mod.name.empty() || mod.name.size()>4096 || mod.name.find('\0')!=std::string::npos) throw std::runtime_error("invalid mod name"); }
                                else throw std::runtime_error("unknown mod field");
                            } while (j.take(','));
                            j.need('}'); if (fields.size()!=3) throw std::runtime_error("mod requires id, version and name");
                        }
                        std::set<std::string>& ids=key=="mods" ? parsed.mods : parsed.dlc;
                        if (!ids.insert(id).second) throw std::runtime_error("duplicate registry GUID");
                        if (ids.size()>256) throw std::runtime_error("registry exceeds 256 entries");
                        if (key=="mods") { mod.id=id; parsed.ordered.push_back(mod); }
                    } while (j.take(','));
                    j.need(']');
                }
            } else throw std::runtime_error("unknown registry key");
        } while (j.take(','));
        j.need('}'); j.space();
        if (j.at!=text.size() || keys.size()!=3) throw std::runtime_error("registry requires version, mods and dlc only");
        parsed.supplied=true; *this=parsed;
    }

    void load(const char* path) {
        std::ifstream file(path,std::ios::binary);
        if (!file) throw std::runtime_error("cannot open mod registry");
        std::string text; char bytes[4096];
        while (file.read(bytes,sizeof bytes) || file.gcount()) {
            text.append(bytes,size_t(file.gcount()));
            if (text.size()>1024*1024) throw std::runtime_error("mod registry exceeds 1 MiB");
        }
        if (!file.eof()) throw std::runtime_error("cannot read mod registry");
        parse(text);
    }
    bool activated(const char* id) const {
        if (!supplied || !id) throw std::runtime_error("missing mod registry or query GUID");
        return mods.count(guid(id))!=0;
    }
};
