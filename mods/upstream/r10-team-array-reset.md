# Initialize the complete serialized team arrays

`CvTeam::reset` initialized only `MAX_TEAMS` (64) entries of arrays declared with `REALLY_MAX_TEAMS` (80). `CvTeam::Serialize` writes all 80 entries. The x64 writer tracer identifies the B4 team-3 residue in `m_aiIgnoreWarningCount`, whose last 16 integers retained allocator contents. Extend both initialization loops to the declared capacity; all arrays in those loops have that capacity. Gameplay iteration bounds and the save writer stay unchanged.

Patch: `host/vp_team_counter_init.patch`. In two baseline fresh processes, controlled pre-reset fills 0x11111111 and 0x22222222 survive in exactly 64 team bytes at initial-stream offsets 283650..283713. In two patched processes those bytes are zero and the entire teams block [220646,1535078) is identical. Each process also executes the B4 recipe and a separate fresh frozen load. Initial game bytes outside the teams block still differ; they were not normalized or used as a full-stream pass.

Independent regeneration of S1, S6 and M2, with the ordinary host and uninstrumented patched DLL, is recorded separately in `stand/evidence/r10-engine.json`. Its complete save/observation/render/metadata equality is the gate for removing only the R-B4-04 expected-failure marker. The writer trace and poison instrumentation remain research-only.
