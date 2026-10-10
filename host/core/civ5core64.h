#ifndef CIV5CORE64_H
#define CIV5CORE64_H
#include <stdint.h>
#ifdef CIV5_CORE_EXPORTS
#define CIV5CORE_API __declspec(dllexport)
#else
#define CIV5CORE_API __declspec(dllimport)
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef struct lua_State lua_State;
typedef uint64_t civ5core_handle;
typedef struct civ5core_options {
    uint32_t size;
    const char* output_directory;
    const char* mods_registry;
} civ5core_options;
/* One live core, owner thread only. Paths use the host's Windows ANSI encoding.
 * game_directory contains the private x64 DLL bundle; databases must be copies.
 * Caller creates Lua with shared r1_lua.dll and must lua_close it BEFORE close.
 * close refuses while its attached state is alive; closed handles never rebind.
 * Zero is failure. last_error remains valid until the next ABI call.
 */
CIV5CORE_API civ5core_handle civ5core_open(const char* game_directory,
    const char* gameplay_db_copy, const char* text_db_copy, const civ5core_options* options);
CIV5CORE_API int civ5core_load_save(civ5core_handle handle, const char* save_copy);
CIV5CORE_API int civ5core_lua_attach(civ5core_handle handle, lua_State* caller_state);
CIV5CORE_API const char* civ5core_last_error(void);
CIV5CORE_API int civ5core_close(civ5core_handle handle);
/* CL3 additive API. JSON pointers are borrowed until the next JSON-returning call.
 * NULL means an ABI failure (last_error); a command refusal is status:"rejected".
 * Requests use the existing host wire: 1 ID TURN human_active PLAYER UNIT TYPE X Y SYMBOL.
 * IDs start at 1 and advance after each accepted envelope, including a refusal.
 * Snapshot/audit files remain private diagnostics, never player-visible input.
 */
CIV5CORE_API const char* civ5core_observe(civ5core_handle handle);
CIV5CORE_API const char* civ5core_legal_commands(civ5core_handle handle);
CIV5CORE_API const char* civ5core_submit(civ5core_handle handle, const char* request);
#ifdef __cplusplus
}
#endif
#endif
