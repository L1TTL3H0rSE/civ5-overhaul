extern "C" const char* civ5core_mod_registry(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id);
        coreJson = "{\"available\":" + cl3events::boolean(activatedMods.supplied)
            + ",\"source\":\"caller-supplied engine registry; order is JSON input order\","
            "\"ui_registry_available\":false,\"entry_points\":null,\"include_winners\":null,"
            "\"gap\":\"CL6-03\",\"mods\":";
        if (!activatedMods.supplied) coreJson += "null";
        else {
            coreJson += "[";
            for (size_t i = 0; i < activatedMods.ordered.size(); ++i) {
                const ModRegistry::Mod& mod = activatedMods.ordered[i];
                if (i) coreJson += ",";
                coreJson += "{\"id\":" + jstr(mod.id) + ",\"version\":" + num(mod.version) + ",\"name\":" + jstr(mod.name) + "}";
            }
            coreJson += "]";
        }
        coreJson += "}"; return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
