// Test host only: observe the real x86 localization import and forward unchanged.
static FILE* v3Lookups = NULL;

static Localization::String v3Lookup(const char* key) {
    Localization::String result = Localization::Lookup(key);
    const std::string row = jstr(key ? key : "");
    if (fprintf(v3Lookups, "%s\n", row.c_str()) < 0 || fflush(v3Lookups)) abort();
    return result;
}

static bool v3TraceNames(HMODULE dll) {
    v3Lookups = fopen((std::string(g.arg("out")) + "\\v3-lookups.jsonl").c_str(), "w");
    return v3Lookups && redirectImport(dll, "CvLocalizationWin32Final Release.dll",
        "?Lookup@Localization@@YA?AVString@1@PBD@Z", (void*)v3Lookup) == 1;
}
