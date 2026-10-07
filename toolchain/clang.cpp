// What VP's clang.cpp provides, plus what LLVM 23 expects from a runtime newer than Visual C++ 2008:
// the terminate handler it calls from noexcept code. Sized deallocation and thread-safe statics are turned
// off with flags instead (setup.py).
#include "../vp-src/clang.cpp"
#include <cstdlib>

extern "C" __declspec(noreturn) void __cdecl __std_terminate(void) { abort(); }
