// CL21 item 1 (read lab, CIV5_CL10_READ_LAB): the load path's map step (civ5core_load_save: RecalculateLandmasses after
// DoGameStarted) run once in a continuing game, so the probe can compare its state dump with a fresh-process reload.
// Diagnostic only: it changes the continuing game's state (it is called after the private save, never before one).
extern "C" __declspec(dllexport) int civ5core_cl21_probe_recalculate_landmasses(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id,true);
        requireCore(cl10LabEnabled(),"CL10 read lab is disabled");
        requireCore(!core->busy && !core->engine.response.active && !core->engine.choiceResponseActive,"CL21 post-load step requires idle");
        CvInterfacePtr<ICvMap1> map(core->context->GetMap()); map->RecalculateLandmasses();
        return 1;
    } catch(const std::exception& error) { coreError=error.what();return 0; }
}
