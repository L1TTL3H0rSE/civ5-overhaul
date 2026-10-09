// The unresolved variadic error function has a printf contract; capture its arguments as text.
#include <cstdarg>
#include <cstdio>
#include <string>
#include <lua.hpp>
#include "r1_journal.h"

namespace FLua { namespace Details {
bool CCallWithErrorHandling(lua_State* state, lua_CFunction function, void* data) {
    r1_call("FLua::Details::CCallWithErrorHandling");
    if (!state || !function) r1_unsupported("FLua::Details::CCallWithErrorHandling.arguments");
    // shortcut: the header-defined successful protected call; an unmeasured error handler still refuses visibly.
    if (lua_cpcall(state, function, data))
        r1_unsupported("FLua::Details::CCallWithErrorHandling.error", ("[" + r1_quote(lua_tostring(state, -1)) + "]").c_str());
    return true;
}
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
