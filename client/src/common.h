#pragma once
#include <algorithm>
#include <cmath>
#include <limits>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <windows.h>

namespace c3 {
typedef unsigned char Byte;
typedef std::vector<Byte> Bytes;
void require(bool ok, const std::string &message);
std::wstring wide(const std::string &text);
std::string utf8(const std::wstring &text);
std::string lower(std::string text);
std::string basename(const std::string &path);
Bytes readFile(const std::string &path);
void writeFile(const std::string &path, const Bytes &data);
void writeText(const std::string &path, const std::string &data);
void memoryGate(const char *command);
std::string hash(const Bytes &data);
unsigned u32(const Bytes &b, size_t at);
unsigned u16(const Bytes &b, size_t at);
std::vector<unsigned> codepoints(const std::string &text);
std::string encode(unsigned cp);

struct J {
    enum Type { Null, Bool, Number, String, Array, Object } type;
    double n;
    std::string s;
    std::vector<J> a;
    std::map<std::string, J> o;
    J() : type(Null), n(0) {}
    J(bool v) : type(Bool), n(v) {}
    J(double v) : type(Number), n(v) {}
    J(int v) : type(Number), n(v) {}
    J(unsigned v) : type(Number), n(v) {}
    J(const char *v) : type(String), n(0), s(v) {}
    J(const std::string &v) : type(String), n(0), s(v) {}
    static J array() {
        J v;
        v.type = Array;
        return v;
    }
    static J object() {
        J v;
        v.type = Object;
        return v;
    }
    bool has(const std::string &key) const { return o.count(key) != 0; }
    J &operator[](const std::string &key) {
        if (type == Null)
            type = Object;
        require(type == Object, "not JSON object");
        return o[key];
    }
    const J &operator[](const std::string &key) const {
        static J nil;
        std::map<std::string, J>::const_iterator i = o.find(key);
        return i == o.end() ? nil : i->second;
    }
    J &operator[](size_t i) {
        require(i < a.size(), "JSON index");
        return a[i];
    }
    const J &operator[](size_t i) const {
        require(i < a.size(), "JSON index");
        return a[i];
    }
    void add(const J &v) {
        require(type == Array, "not JSON array");
        a.push_back(v);
    }
    double num(double fallback = 0) const { return type == Number || type == Bool ? n : fallback; }
    bool boolean(bool fallback = false) const { return type == Bool ? n != 0 : fallback; }
    std::string str(const std::string &fallback = "") const { return type == String ? s : fallback; }
    std::string dump() const;
    void dumpTo(std::string &out) const; // C5w: appends; one output buffer instead of a string per nested value
};
J parseJson(const std::string &text);
J jsonFile(const std::string &path);
void writeJson(const std::string &path, const J &value); // C5x: streamed, bytes = dump()+"\n"
J numbers(double a, double b);
J numbers(double a, double b, double c);
J numbers(double a, double b, double c, double d);

struct Xml {
    size_t sourceOffset;
    unsigned sourceLine;
    Xml() : sourceOffset(0), sourceLine(0) {}
    std::string tag;
    std::map<std::string, std::string> attr;
    std::vector<Xml> children;
    std::string get(const std::string &key, const std::string &fallback = "") const {
        std::map<std::string, std::string>::const_iterator i = attr.find(key);
        return i == attr.end() ? fallback : i->second;
    }
    bool has(const std::string &key) const { return attr.count(key) != 0; }
    const Xml *child(const std::string &name) const {
        for (size_t i = 0; i < children.size(); ++i)
            if (children[i].tag == name)
                return &children[i];
        return NULL;
    }
};
Xml parseXml(const std::string &text);
struct Vec {
    double x, y;
    Vec(double X = 0, double Y = 0) : x(X), y(Y) {}
    J json() const { return numbers(x, y); }
};
struct Rect {
    double x, y, w, h;
    Rect(double X = 0, double Y = 0, double W = 0, double H = 0) : x(X), y(Y), w(W), h(H) {}
    J json() const { return numbers(x, y, w, h); }
};
struct Color {
    double r, g, b, a;
    Color(double R = 1, double G = 1, double B = 1, double A = 1) : r(R), g(G), b(B), a(A) {}
    J json() const { return numbers(r, g, b, a); }
};
} // namespace c3
