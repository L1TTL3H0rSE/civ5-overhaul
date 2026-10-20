# LA1 — original EXE UI enum tables

Provenance: **BINARY**, static registration. The inspected original and prepared EXE registration/context-copy bytes match. This complements C2's Lua environment work and C7c's popup data; it does not establish runtime UI acceptance.

| Table | Key | Integer |
| --- | --- | ---: |
| GameViewTypes | GAMEVIEW_NONE | 0 |
| GameViewTypes | GAMEVIEW_STANDARD | 1 |
| GameViewTypes | GAMEVIEW_STRATEGIC | 2 |
| EndGameTypes | Technology | 0 |
| EndGameTypes | Culture | 1 |
| EndGameTypes | Domination | 2 |
| EndGameTypes | Diplomatic | 3 |
| EndGameTypes | Time | 4 |
| EndGameTypes | Tutorial1 | 5 |
| EndGameTypes | Tutorial2 | 6 |
| EndGameTypes | Tutorial3 | 7 |
| EndGameTypes | Tutorial4 | 8 |
| EndGameTypes | Tutorial5 | 9 |
| EndGameTypes | Loss | 10 |
| NetKicked | NONE | 0 |
| NetKicked | NO_HOST | 1 |
| NetKicked | BY_HOST | 2 |
| NetKicked | TIMEOUT | 3 |
| NetKicked | UNRECOGNIZED | 4 |
| NetKicked | UNAUTHORIZED | 5 |
| NetKicked | NO_ROOM | 6 |

The context bootstrap creates `UIEnumsLibrary` and registers constants only when that library is nil. It then assigns the library's fields to the context environment. For an ordinary plain destination table this shares the child table references. The assignment does not bypass a destination `__newindex` metamethod; that case is outside this result. The complete registrar creates a missing child table and writes the literal integers above.

**Fresh-table boundary:** immediately after successful normal registration into fresh plain tables, these are all keys of the three tables. Other keys yield ordinary nil; names are case-sensitive and no aliases are inferred. An existing library bypasses registration. A directly reused child table retains extra keys. Later gamecore/mod/Lua writes and hostile metatables are outside this source result.

The implementation can supply these values through the existing Lua constant installation path. InGame reads `GetGameViewRenderType()` when handling a view change; the event argument is not its comparison value. EndGameMenu's eleven branches and NetworkKickedPopup's two named reasons/generic branch still need their actual events and UI flows. StagingRoom's observer cycle and DiploCorner's debug route do not establish observer support or normal endgame delivery. Keep C5x/runtime and visual acceptance open.

The machine-readable expected values are in [la1-exe-enums.json](la1-exe-enums.json).
This answers the three-table request in [LA1 §3](../../host/lua_audit/la1-handoff.md).
For the implementation owner, acceptance should exercise the existing context
constant installer and these real consumers. Compare all 21 integers and exact
spellings immediately after successful registration into fresh plain enum tables.
A fresh context alone is insufficient when `UIEnumsLibrary` already exists.
Keep ordinary nil within that fresh-table boundary for absent examples such as
`GameViewTypes.NONE`, `EndGameTypes.technology`, and `NetKicked.UNKNOWN`.
Check the InGame render-type read and visibility update separately from event
delivery. Constants do not prove an endgame window or multiplayer flow.

Provenance is static BINARY, independently checked against the original source
and the real Lua consumers. The existing client values are not the oracle.
Only behavior and identities cross the analyst/implementer boundary; private
binary material is not an implementation input.

| Source or retained evidence | SHA-256 |
| --- | --- |
| Original CivilizationV_DX11.exe | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| Prepared research CivilizationV_DX11_noceg.exe | `a4d263e29809c1ec3d59ab2dab842d6a011e63b3c6886f0d8aea5571899c44d3` |
| Source proof | `86722baba4cb8376821a8338bc80ee53124fc691d4e5a9ea634d96b37373cb84` |
| Source packet manifest | `1cb9313fe06def7b153f2eb577b985a1490ba3f732e15665ca6e377d14d919cd` |
| Separate consumer readback | `fbdb60f0fbbd4dc0c7ef58626d5cf8ee601d75d8f652e45ebc04e59a41544f37` |

The complete registrar, bootstrap/context copy, referenced strings and Lua import
identities were checked for the bounded source claim. All eight fresh/reused
combinations of the three child tables preserve the stated extra-key boundary.
The five installed Lua source hashes match LA1; they consume 16 distinct keys.
Agreement of the inspected original/prepared regions does not assert whole-EXE
equivalence, runtime execution or freedom from later writes.
