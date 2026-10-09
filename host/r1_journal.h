#pragma once
#include <string>
std::string r1_quote(const char* text);
void r1_call(const char* symbol, const char* args = "[]");
__declspec(noreturn) void r1_unsupported(const char* symbol, const char* args = "[]");
void r1_perf_reset();
std::string r1_perf_json();
