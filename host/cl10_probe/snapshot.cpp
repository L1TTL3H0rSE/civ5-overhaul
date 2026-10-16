extern "C" __declspec(dllexport) int civ5core_cl10_probe_snapshot(civ5core_handle id,const char* label) {
    coreError.clear();
    try {
        checkLoaded(id,true);
        requireCore(cl10LabEnabled(),"CL10 read lab is disabled");
        requireCore(!core->busy || cl8Suspended(),"CL10 snapshot requires idle or returned pending UI");
        requireCore(!core->engine.response.active && !core->engine.choiceResponseActive,"CL10 snapshot refused inside an answer");
        requireCore(label && cl10LabSnapshot(core->context,label),"CL10 snapshot label exists, is invalid, or snapshot failed");
        return 1;
    } catch(const std::exception& error) { coreError=error.what();return 0; }
}
