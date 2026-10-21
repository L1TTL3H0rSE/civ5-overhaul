#include "common.h"
#include "sv_gate.h"
#include <exception>
#include <float.h>
#include <wincrypt.h>

// LLVM's unwind termination hook is newer than the shared VC9 CRT.
extern "C" __declspec(noreturn) void __std_terminate() {
    std::terminate();
}

namespace c3 {
void require(bool ok, const std::string &message) {
    if (!ok)
        throw std::runtime_error(message);
}
std::wstring wide(const std::string &s) {
    if (s.empty())
        return L"";
    int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s.data(), (int)s.size(), NULL, 0);
    require(n > 0, "invalid UTF-8 path");
    std::wstring v(n, 0);
    MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), &v[0], n);
    return v;
}
std::string utf8(const std::wstring &s) {
    if (s.empty())
        return "";
    int n = WideCharToMultiByte(CP_UTF8, 0, s.data(), (int)s.size(), NULL, 0, NULL, NULL);
    std::string v(n, 0);
    WideCharToMultiByte(CP_UTF8, 0, s.data(), (int)s.size(), &v[0], n, NULL, NULL);
    return v;
}
std::string lower(std::string s) {
    for (size_t i = 0; i < s.size(); ++i)
        if (s[i] >= 'A' && s[i] <= 'Z')
            s[i] += 'a' - 'A';
    return s;
}
std::string basename(const std::string &s) {
    size_t entry = s.find("::");
    std::string path = entry == std::string::npos ? s : s.substr(entry + 2);
    size_t p = path.find_last_of("/\\");
    return lower(p == std::string::npos ? path : path.substr(p + 1));
}
Bytes readFile(const std::string &path) {
    FILE *f = _wfopen(wide(path).c_str(), L"rb");
    require(f != NULL, "cannot read " + path);
    _fseeki64(f, 0, SEEK_END);
    __int64 n = _ftelli64(f);
    _fseeki64(f, 0, SEEK_SET);
    if (n < 0 || n > 1024LL * 1024 * 1024) {
        fclose(f);
        throw std::runtime_error("input size limit " + path);
    }
    Bytes v((size_t)n);
    size_t got = n ? fread(&v[0], 1, (size_t)n, f) : 0;
    fclose(f);
    require(got == (size_t)n, "short read " + path);
    return v;
}
void writeFile(const std::string &path, const Bytes &v) {
    if (v.size()>=1024*1024) svDiskGate(path.c_str());
    FILE *f = _wfopen(wide(path).c_str(), L"wb");
    require(f != NULL, "cannot write " + path);
    size_t got = v.empty() ? 0 : fwrite(&v[0], 1, v.size(), f);
    int end = fclose(f);
    require(got == v.size() && end == 0, "short write " + path);
}
// C5x: the same bytes as writeText(p, v.dump()+"\n"), streamed in ~1 MB pieces: no whole-document string (and no
// second Bytes copy) for the large ledgers/reports written on every step (in-turn and end-of-run peaks, C5w Q4).
static void streamJson(const J &v, std::string &buf, FILE *f) {
    if (v.type == J::Array || v.type == J::Object) {
        buf += v.type == J::Array ? '[' : '{';
        if (v.type == J::Array) for (size_t i = 0; i < v.a.size(); ++i) { if (i) buf += ','; streamJson(v.a[i], buf, f); }
        else for (std::map<std::string, J>::const_iterator i = v.o.begin(); i != v.o.end(); ++i) {
            if (i != v.o.begin()) buf += ','; J(i->first).dumpTo(buf); buf += ':'; streamJson(i->second, buf, f);
        }
        buf += v.type == J::Array ? ']' : '}';
    } else v.dumpTo(buf);
    if (buf.size() >= (1u << 20)) { require(fwrite(buf.data(), 1, buf.size(), f) == buf.size(), "short JSON write"); buf.clear(); }
}
void writeJson(const std::string &path, const J &v) {
    svDiskGate(path.c_str());
    FILE *f = _wfopen(wide(path).c_str(), L"wb"); require(f != NULL, "cannot write " + path);
    std::string buf; buf.reserve(1u << 21);
    try { streamJson(v, buf, f); buf += '\n'; require(fwrite(buf.data(), 1, buf.size(), f) == buf.size(), "short write " + path); }
    catch (...) { fclose(f); throw; }
    require(fclose(f) == 0, "short write " + path);
}
void writeText(const std::string &p, const std::string &v) {
    writeFile(p, Bytes(v.begin(), v.end()));
}
unsigned u32(const Bytes &b, size_t at) {
    require(at <= b.size() && b.size() - at >= 4, "u32 out of bounds");
    return unsigned(b[at]) | unsigned(b[at + 1]) << 8 | unsigned(b[at + 2]) << 16 | unsigned(b[at + 3]) << 24;
}
unsigned u16(const Bytes &b, size_t at) {
    require(at <= b.size() && b.size() - at >= 2, "u16 out of bounds");
    return b[at] | unsigned(b[at + 1]) << 8;
}
std::string hash(const Bytes &b) {
    HCRYPTPROV p = 0;
    HCRYPTHASH h = 0;
    require(CryptAcquireContextW(&p, NULL, NULL, PROV_RSA_AES, CRYPT_VERIFYCONTEXT) != 0, "SHA256 provider");
    if (!CryptCreateHash(p, CALG_SHA_256, 0, 0, &h)) {
        CryptReleaseContext(p, 0);
        throw std::runtime_error("SHA256 create");
    }
    bool ok = b.empty() || CryptHashData(h, &b[0], (DWORD)b.size(), 0);
    Byte result[32];
    DWORD n = 32;
    ok = ok && CryptGetHashParam(h, HP_HASHVAL, result, &n, 0);
    CryptDestroyHash(h);
    CryptReleaseContext(p, 0);
    require(ok && n == 32, "SHA256");
    const char *hex = "0123456789abcdef";
    std::string out;
    for (int i = 0; i < 32; ++i) {
        out += hex[result[i] >> 4];
        out += hex[result[i] & 15];
    }
    return out;
}
std::string encode(unsigned cp) {
    require(cp <= 0x10ffff && !(cp >= 0xd800 && cp <= 0xdfff), "invalid Unicode scalar");
    std::string s;
    if (cp < 128)
        s += char(cp);
    else if (cp < 2048) {
        s += char(192 | (cp >> 6));
        s += char(128 | (cp & 63));
    } else if (cp < 65536) {
        s += char(224 | (cp >> 12));
        s += char(128 | ((cp >> 6) & 63));
        s += char(128 | (cp & 63));
    } else {
        s += char(240 | (cp >> 18));
        s += char(128 | ((cp >> 12) & 63));
        s += char(128 | ((cp >> 6) & 63));
        s += char(128 | (cp & 63));
    }
    return s;
}
std::vector<unsigned> codepoints(const std::string &s) {
    std::vector<unsigned> out;
    for (size_t i = 0; i < s.size();) {
        unsigned c = (Byte)s[i++], n = 0, min = 0;
        if (c >= 0xf0) {
            n = 3;
            min = 65536;
            c &= 7;
        } else if (c >= 0xe0) {
            n = 2;
            min = 2048;
            c &= 15;
        } else if (c >= 0xc0) {
            n = 1;
            min = 128;
            c &= 31;
        } else
            require(c < 128, "invalid UTF8 start");
        require(i + n <= s.size(), "short UTF8");
        while (n--) {
            unsigned b = (Byte)s[i++];
            require((b & 192) == 128, "invalid UTF8 continuation");
            c = (c << 6) | (b & 63);
        }
        require(c >= min && c <= 0x10ffff && !(c >= 0xd800 && c <= 0xdfff), "invalid UTF8 scalar");
        out.push_back(c);
    }
    return out;
}
static std::string quote(const std::string &s) {
    std::string out = "\"";
    for (size_t i = 0; i < s.size(); ++i) {
        unsigned c = (Byte)s[i];
        if (c == '"' || c == '\\') {
            out += '\\';
            out += char(c);
        } else if (c < 32) {
            char b[8];
            sprintf(b, "\\u%04x", c);
            out += b;
        } else
            out += char(c);
    }
    return out + '"';
}
std::string J::dump() const {
    std::string out;
    dumpTo(out);
    return out;
}
void J::dumpTo(std::string &out) const {
    if (type == Null) {
        out += "null";
    } else if (type == Bool) {
        out += n ? "true" : "false";
    } else if (type == Number) {
        require(_finite(n) != 0, "nonfinite JSON");
        char b[64];
        sprintf(b, "%.17g", n);
        out += b;
    } else if (type == String) {
        out += quote(s);
    } else if (type == Array) {
        out += '[';
        for (size_t i = 0; i < a.size(); ++i) {
            if (i)
                out += ',';
            a[i].dumpTo(out);
        }
        out += ']';
    } else {
        out += '{';
        for (std::map<std::string, J>::const_iterator i = o.begin(); i != o.end(); ++i) {
            if (i != o.begin())
                out += ',';
            out += quote(i->first);
            out += ':';
            i->second.dumpTo(out);
        }
        out += '}';
    }
}
struct JsonReader {
    const std::string &s;
    size_t p;
    int depth;
    JsonReader(const std::string &v) : s(v), p(0), depth(0) {}
    void ws() {
        while (p < s.size() && isspace((Byte)s[p]))
            ++p;
    }
    unsigned hex4() {
        require(p + 4 <= s.size(), "short JSON unicode");
        unsigned n = 0;
        for (int i = 0; i < 4; ++i) {
            char c = s[p++];
            unsigned v = c >= '0' && c <= '9'   ? c - '0'
                         : c >= 'a' && c <= 'f' ? c - 'a' + 10
                         : c >= 'A' && c <= 'F' ? c - 'A' + 10
                                                : 99;
            require(v < 16, "JSON hex");
            n = n * 16 + v;
        }
        return n;
    }
    std::string string() {
        require(p < s.size() && s[p++] == '"', "JSON string");
        std::string out;
        while (p < s.size()) {
            char c = s[p++];
            if (c == '"')
                return out;
            require((Byte)c >= 32, "JSON control");
            if (c != '\\') {
                out += c;
                continue;
            }
            require(p < s.size(), "JSON escape");
            c = s[p++];
            if (c == 'u') {
                unsigned cp = hex4();
                if (cp >= 0xd800 && cp <= 0xdbff) {
                    require(s.substr(p, 2) == "\\u", "JSON surrogate");
                    p += 2;
                    unsigned low = hex4();
                    require(low >= 0xdc00 && low <= 0xdfff, "JSON low surrogate");
                    cp = 65536 + ((cp - 0xd800) << 10) + (low - 0xdc00);
                }
                out += encode(cp);
            } else {
                std::string from = "\"\\/bfnrt", to = "\"\\/\b\f\n\r\t";
                size_t at = from.find(c);
                require(at != std::string::npos, "JSON escape kind");
                out += to[at];
            }
        }
        throw std::runtime_error("unterminated JSON string");
    }
    J value() {
        ws();
        require(p < s.size() && ++depth < 256, "JSON depth/end");
        char c = s[p];
        J v;
        if (c == '"')
            v = J(string());
        else if (c == '{' || c == '[') {
            ++p;
            v = c == '{' ? J::object() : J::array();
            ws();
            char close = c == '{' ? '}' : ']';
            if (p < s.size() && s[p] != close) {
                for (;;) {
                    ws();
                    if (c == '{') {
                        std::string k = string();
                        ws();
                        require(p < s.size() && s[p++] == ':', "JSON colon");
                        require(!v.has(k), "duplicate JSON key");
                        v[k] = value();
                    } else
                        v.add(value());
                    ws();
                    require(p < s.size(), "JSON end");
                    if (s[p] != ',')
                        break;
                    ++p;
                }
            }
            require(p < s.size() && s[p++] == close, "JSON close");
        } else if (s.compare(p, 4, "true") == 0) {
            p += 4;
            v = J(true);
        } else if (s.compare(p, 5, "false") == 0) {
            p += 5;
            v = J(false);
        } else if (s.compare(p, 4, "null") == 0)
            p += 4;
        else {
            size_t start = p;
            if (s[p] == '-')
                ++p;
            require(p < s.size() && isdigit((Byte)s[p]), "JSON number");
            if (s[p] == '0')
                ++p;
            else
                while (p < s.size() && isdigit((Byte)s[p]))
                    ++p;
            if (p < s.size() && s[p] == '.') {
                ++p;
                require(p < s.size() && isdigit((Byte)s[p]), "JSON fraction");
                while (p < s.size() && isdigit((Byte)s[p]))
                    ++p;
            }
            if (p < s.size() && (s[p] == 'e' || s[p] == 'E')) {
                ++p;
                if (p < s.size() && (s[p] == '+' || s[p] == '-'))
                    ++p;
                require(p < s.size() && isdigit((Byte)s[p]), "JSON exponent");
                while (p < s.size() && isdigit((Byte)s[p]))
                    ++p;
            }
            double n = strtod(s.substr(start, p - start).c_str(), NULL);
            require(_finite(n) != 0, "nonfinite JSON number");
            v = J(n);
        }
        --depth;
        return v;
    }
};
J parseJson(const std::string &s) {
    JsonReader r(s);
    J v = r.value();
    r.ws();
    require(r.p == s.size(), "JSON trailing data");
    return v;
}
J jsonFile(const std::string &p) {
    Bytes b = readFile(p);
    return parseJson(std::string(b.begin(), b.end()));
}
J numbers(double a, double b) {
    J v = J::array();
    v.add(a);
    v.add(b);
    return v;
}
J numbers(double a, double b, double c) {
    J result = numbers(a, b); result.add(c); return result;
}
J numbers(double a, double b, double c, double d) {
    J v = numbers(a, b);
    v.add(c);
    v.add(d);
    return v;
}

static std::string entities(const std::string &s) {
    std::string out;
    for (size_t i = 0; i < s.size(); ++i) {
        if (s[i] != '&') {
            out += s[i];
            continue;
        }
        size_t end = s.find(';', i);
        require(end != std::string::npos, "XML entity");
        std::string e = s.substr(i + 1, end - i - 1);
        if (e == "amp")
            out += '&';
        else if (e == "lt")
            out += '<';
        else if (e == "gt")
            out += '>';
        else if (e == "quot")
            out += '"';
        else if (e == "apos")
            out += '\'';
        else if (e.size() > 1 && e[0] == '#') {
            char *tail;
            unsigned n = strtoul(e.c_str() + (e[1] == 'x' ? 2 : 1), &tail, e[1] == 'x' ? 16 : 10);
            require(*tail == 0, "XML numeric entity");
            out += encode(n);
        } else
            throw std::runtime_error("unsupported XML entity " + e);
        i = end;
    }
    return out;
}
struct XmlReader {
    const std::string &s;
    size_t p;
    int depth;
    XmlReader(const std::string &v) : s(v), p(0), depth(0) {
        if (s.size() >= 3 && (Byte)s[0] == 239 && (Byte)s[1] == 187 && (Byte)s[2] == 191)
            p = 3;
    }
    void ws() {
        while (p < s.size() && isspace((Byte)s[p]))
            ++p;
    }
    bool at(const char *a) { return s.compare(p, strlen(a), a) == 0; }
    void skip() {
        for (;;) {
            ws();
            const char *end = at("<!--") ? "-->" : at("<?") ? "?>" : NULL;
            if (!end)
                return;
            size_t q = s.find(end, p + 2);
            require(q != std::string::npos, "unterminated XML comment");
            p = q + strlen(end);
        }
    }
    std::string name() {
        size_t b = p;
        while (p < s.size() &&
               (isalnum((Byte)s[p]) || s[p] == '_' || s[p] == '-' || s[p] == ':' || s[p] == '.'))
            ++p;
        require(p > b, "XML name");
        return s.substr(b, p - b);
    }
    Xml node() {
        skip();
        require(p < s.size() && s[p++] == '<' && ++depth < 256, "XML node/depth");
        Xml n;
        n.sourceOffset = p - 1;
        n.sourceLine = 1 + (unsigned)std::count(s.begin(), s.begin() + n.sourceOffset, '\n');
        n.tag = name();
        for (;;) {
            ws();
            if (at("/>")) {
                p += 2;
                --depth;
                return n;
            }
            if (at(">")) {
                ++p;
                break;
            }
            std::string key = name();
            ws();
            require(p < s.size() && s[p++] == '=', "XML attribute equals");
            ws();
            require(p < s.size() && (s[p] == '\'' || s[p] == '"'), "XML attribute quote");
            char quote = s[p++];
            size_t end = s.find(quote, p);
            require(end != std::string::npos, "XML attribute end");
            n.attr.insert(std::make_pair(key, entities(s.substr(p, end - p))));
            p = end + 1;
        }
        for (;;) {
            skip();
            require(p < s.size(), "XML missing closing tag " + n.tag);
            if (at("</")) {
                p += 2;
                require(name() == n.tag, "XML tag mismatch " + n.tag);
                ws();
                require(p < s.size() && s[p++] == '>', "XML closing bracket");
                --depth;
                return n;
            }
            if (at("<![CDATA[")) {
                size_t q = s.find("]]>", p + 9);
                require(q != std::string::npos, "XML CDATA");
                p = q + 3;
            } else if (s[p] == '<')
                n.children.push_back(node());
            else {
                size_t q = s.find('<', p);
                require(q != std::string::npos, "XML text end");
                p = q;
            }
        }
    }
};
Xml parseXml(const std::string &s) {
    if (s == "<?xml version=\"1.0\" encoding=\"utf-8\"?>") {
        Xml empty; empty.tag = "Context"; return empty;
    }
    XmlReader r(s);
    Xml n = r.node();
    r.skip();
    require(r.p == s.size(), "XML trailing/rootless data");
    return n;
}
} // namespace c3
