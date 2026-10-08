// The unresolved variadic error function has a printf contract; capture its arguments as text.
#include <cstdarg>
#include <cstdio>
#include <string>
#include "r1_journal.h"

static std::string quote(const char* text) {
    std::string out = "\"";
    if (text) for (size_t i = 0; text[i] && i < 4095; ++i) {
        unsigned char c = text[i];
        if (c == '"' || c == '\\') { out += '\\'; out += c; }
        else if (c < 32) { char hex[7]; sprintf(hex, "\\u%04x", c); out += hex; }
        else out += c;
    }
    return out + "\"";
}

namespace FLua { namespace Details {
void Error(const char* format, ...) {
    char message[4096] = {};
    va_list args;
    va_start(args, format);
    int length = format ? _vsnprintf(message, sizeof message - 1, format, args) : -1;
    va_end(args);
    std::string captured = "{\"format\":" + quote(format) + ",\"formatted_arguments\":" + quote(message)
        + ",\"truncated\":" + (length < 0 || length >= sizeof message - 1 ? "true" : "false") + "}";
    r1_unsupported("?Error@Details@FLua@@YAXPEBDZZ", captured.c_str());
}
} }
