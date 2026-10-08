// The unresolved variadic error function has a printf contract; capture its arguments as text.
#include <cstdarg>
#include <cstdio>
#include <string>
#include "r1_journal.h"

namespace FLua { namespace Details {
void Error(const char* format, ...) {
    char message[4096] = {};
    va_list args;
    va_start(args, format);
    int length = format ? _vsnprintf(message, sizeof message - 1, format, args) : -1;
    va_end(args);
    std::string captured = "{\"format\":" + r1_quote(format) + ",\"formatted_arguments\":" + r1_quote(message)
        + ",\"truncated\":" + (length < 0 || length >= sizeof message - 1 ? "true" : "false") + "}";
    r1_unsupported("?Error@Details@FLua@@YAXPEBDZZ", captured.c_str());
}
} }
