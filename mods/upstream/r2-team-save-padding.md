# Proposed upstream fix: stop serializing uninitialized team flag padding

CvTeam owns 80-entry Firaxis::Array<bool> values but reset initializes only MAX_TEAMS/MAX_PLAYERS (64) entries. The legacy save visitor writes all 80 raw bool bytes. Our Austria fixture contains byte 55 at decompressed offset 1605208: m_abHasMet[64]. Game and map block boundaries match the preserved x86 run; this is unused padding, not an active diplomatic state difference.

`host/vp_team_flags.patch` preserves the 80-byte wire width at all 13 serialization sites for the 11 team/player flag arrays. Entries 0..63 retain ordinary strict boolean serialization. On load, the unused tail is consumed as bytes and initialized to false; on save, it is emitted as zero bytes without reading uninitialized bool objects. No balance, AI or active diplomacy rule changes.

Regression: `host/check_r2_import.py` tests live flags at indices 0 and 63, all 16 noncanonical inactive bytes, exact input consumption, canonical output padding and refusal of a noncanonical active flag. Native AMD64 checks pass. Fixture integration and unchanged semantic pins are recorded in `stand/evidence/r2-x64-play.json`. The original client and x86 engine were not launched for this iteration; this is a local proposal, not a submitted upstream PR.
