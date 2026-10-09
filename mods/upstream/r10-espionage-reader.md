# Replace, rather than append, CvEspionageAI state when loading

The reader appends seven saved vectors to vectors populated by initialization. A 43-major game consequently loads each vector with 86 entries in every one of the 64 player objects. Clear those seven vectors before the existing reader loops. The serialized format and the writer are unchanged.

Patch: `host/vp_espionage_reader.patch`, extracted from the R8 native candidate without its save-format experiments. Apply after the V3 patches. R10's two fresh x64 B4 loads report 64 players and seven vectors of exactly 43 entries each; retained R8 evidence records the 43-to-86 failure. The two loads are followed by the normal observation audit and engine teardown.

The requested Austria x86 control is NOT RUN while `stand.pipeline.engines_running()` reports CivilizationV_DX11.exe. This is not an x86 qualification claim. Detailed commands, process IDs and hashes are in `stand/evidence/r10-engine.json` and `host/work/r10`.
