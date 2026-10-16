// Faults on the supplied private ModProperties connection, never the game DB.
#include "sqlite3.h"
extern "C" __declspec(dllexport) int civ5core_cl11_probe_mod_sql_fault(civ5core_handle id,int fault) {
    coreError.clear();
    try {
        checkLoaded(id);
        const char* lab=getenv("CIV5_CL11_MODS_LAB");
        requireCore(lab && !strcmp(lab,"1"),"CL11 ModProperties lab is disabled");
        requireCore(core->modPropertiesReady && fault>=0 && fault<=2,"CL11 ModProperties fault requires an installed provider and mode 0..2");
        sqlite3* db=core->modProperties.GetSQLite3();
        sqlite3_limit(db,SQLITE_LIMIT_SQL_LENGTH,fault==1?32:1000000000);
        sqlite3_limit(db,SQLITE_LIMIT_LENGTH,fault==2?128:1000000000);
        return 1;
    } catch(const std::exception& error) { coreError=error.what();return 0; }
}
