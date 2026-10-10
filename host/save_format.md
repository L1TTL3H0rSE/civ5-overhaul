# Runtime save family (AMD64): layouts v1 and v2

## R10 supported layout v2

`--save-out <new-file>` writes layout 2 by default; `--save-version 1` explicitly
selects the legacy layout. Loading either supported layout retains its version
for subsequent saves. Version 2 is the R10 deterministic
checkpoint profile. Exact host/DLL/library identities still bind both layouts;
this is not a cross-build migration. `runtime_version` remains the family identity
`civ5-x64-save-v1`; the envelope's integer version selects the wire layout.
The v2 export is resolved on the module actually loaded through `--dll`; a
renamed copy with identical bytes does not require a special DLL basename.

Layout 2 has exactly 15 header fields: the v1 fields below, with
`diagnostic_history=host-events-v2` and `native_state=vp-r10-v2`. Its host history
adds signed int32 selected-player and selected-unit values after the two event
lists and before their byte-length footer. Both are -1 for no selection, otherwise
player is 0..63 and unit is nonnegative. History framing is 16 bytes plus event
strings/lengths (the unchanged 16 MiB event bound). Unknown combinations, a v1
payload relabelled version 2, malformed selection, and research history markers
are refused before any engine read.

Only the v2 native read/write scope enables `Civ5RuntimeSaveMode`. The tracked
`vp_runtime_save_v2.patch` serializes the following actual VP state using field
serialization, never raw object memory:

| Owner | Preserved state and reason |
|---|---|
| CvDangerPlots | Full danger cache, dirty flag and build turn; a rebuild at load changes decisions |
| CvGameTrade | `m_aiLongestPotentialTradeRoute` |
| CvWonderProductionAI | Latest flavor values; host history also restores UI selection |
| CvPlayerCulture | Boredom cache value and cache turn |
| CvCity, CvCityCitizens, CvCityStrategyAI | Great-work yield cache, worked-plot order, strategy yield modifiers and most abundant/deficient yield |
| CvEconomicAI | Exploration cache, bucket count and iteration order |
| CvHomelandAI | Needs-update flag |
| CvPlayer | Plot-found values and update turn; checkpoint loading preserves the serialized military statistics |
| CvBuilderTaskingAI | `m_assignedDirectives`: unit ID, directive/build/resource, two booleans, plot coordinates and four score components |
| CvGame checkpoint lifecycle | Preserve session/replay state and unit-cycler order; clear the checkpoint-load flag after normal initialization |

R10 measured the builder dependency with native source traces and a loss control:
at turn 100 player 22's unit 5234 has assignment `(27,70,build=0)` in a three-entry
map, and player 38's unit 3221 has `(39,10,build=0)` in a four-entry map. These
assignments make `DoFinishBuildIfSafe` finish plots 8987 and 1319 before route
planning. Clearing only this saved map restores the turn-101 discrepancy: 16 bytes,
first offset 24479951, including route scores 2171/2161 and 1535/1525. Preserving
it passes all nine PATHS and complete DLL bytes at all 12 checkpoints in two fresh
research reload processes. The separate supported-layout test also passes all 12
complete-byte and nine-PATH comparisons. Its turn 100..105 streams contain
40,464,019 / 40,667,037 / 40,848,693 / 41,029,306 / 41,118,542 / 41,334,178 bytes.
Three additional ordinary-host save/load/control triplets pass the unchanged tiny
map pins and resave ancestry. These measurements, the exact profiles and the
separate official x86 control are in `stand/evidence/r10-engine.json`.

The expanded v2 stream also includes the caches omitted by the ordinary DLL
writer. Its first direct comparison found 190 changed bytes immediately after
load at turn 100 (59,112,267 bytes, first difference 14,739,924). Writer/PDB
tracing identified `CvCityStrategyAI::m_aiYieldModifier`,
`m_eMostAbundantYield` and `m_eMostDeficientYield`: `CvCity::read` called
`PrecalcYieldStats` after restoring them. The supported v2 reader skips that
recalculation; original imports and layout 1 retain it, and normal production
decisions still recompute the cache. This is a category-2 checkpoint lifecycle
fix. Both ordinary and expanded streams are compared independently; the initial
expanded-stream failure remains in the evidence.

After that fix, two fresh save100→load105 processes pass all 12 comparisons
of both complete writers and all 108 PATH fragments. Expanded v2 sizes at
100..105 are 59,112,267 / 59,341,181 / 59,504,457 / 59,708,092 / 59,805,136 /
60,022,712 bytes. The measurement host leaves all 106 source-turn PATH sets and
the six ordinary checkpoint streams equal to the prior straight-run control.
`r10_big_43_save_v2.profile.json` records the final DLL and measurement host;
`r10_engine_final.profile.json` records the ordinary host using that same DLL.

The official VP 5.4.6 x86 DLL (SHA256
`65b26615d1138ce49d2e1deb79cdceffe67a37e0c70af8f22a3073b137f2570b`)
shows these same two score changes in both fresh save100→load105 processes.
At turn 101, the straight stream has `(8344,0,2171)` at byte 24479836 and
`(1189,0,1535)` at 32241783; both reloads instead have `(8344,0,2161)` at
24501910 and `(1189,0,1525)` at 32282789. Each 12-byte tuple occurs once;
the opposite score is absent. This establishes category-4 behaviour of that
official DLL in the x86 host, not original-game-client causality. Its straight
run reached turn 105 then hit the existing R4-07 teardown heap failure
`0xc0000374`; both reloads exited 0. Raw and nine-PATH straight/reload comparisons
remain FAIL for that control. The supported x64 v2 gate has no accepted residue:
it restores the causal category-2 checkpoint state and passes exact equality.

Publication now decodes and validates the constructed envelope before creating its
temporary file. The new-file, flush/close and no-replacement rules remain intact.
`check_r2_save.py` covers both versions, v2 selection/native-state refusals and
checks that invalid artifacts publish neither destination nor temporary file.
The diagnostic, builder loss-control and writer-probe patches remain research-only;
none is in the supported patch order.

Apply order: the existing V3 nine x64 patches, then espionage reader, trait combat
improvement initialization, team counters, city unhappiness getters, 32-bit game
name hashes, and runtime-save v2. `check_v3_patches.py` checks each step on new private
copies. The four common R10 patches also apply after the five x86 V3 patches;
runtime-save v2 is currently supported only by the x64 host.

## Original imports and layout v1

R10 original-import correction: the three CvGame name-hash containers use the
original 32-bit hash arithmetic and element width on AMD64 as well. The owner's
turn-47 copy (`cec9196a706c45a37e419ab25ee714bdf4eb99a0a4672ee2b96777eb23a9ec59`)
now loads all 39,866,910 bytes. Its single great-person hash at raw offset 5473
occupied four bytes; the old port read eight and displaced every later record.
This is a category-2 original-format dependency, fixed by
`vp_x64_game_name_hashes.patch`. Existing runtime saves remain bound to their
recorded host/DLL hashes; no cross-DLL reinterpretation or normalization is added.

R6 original-import limit: the copied Casimir turn-371 save (SHA256
`9abfbce93d43e607f12712a89579a06853ad370de3ed6b31dcfc381f82b996c4`)
declares Community Patch 112 / VP 16; the accepted B1 input declares CP 151 / VP 17.
Its pregame archive version is 6, but its layout differs before `s_artStyles` by four
bytes. The current reader consumes a zero vector count at 3645, then reads the actual
64-element vector count as `s_autorun`, producing `Read.invalid_bool [3649,64]`.
An isolated diagnostic reader consuming the extra word completes the entire pregame;
the game block then refuses at `[188,255]`. The x86 control throws `0xe06d7363` during
load. This is mandate category 2, an older serialized-layout dependency, not evidence
that noncanonical booleans should be accepted. The old word's semantic identity and
the remaining game-block layout are unverified. No diagnostic adapter is shipped.

`civ5host64 --save-out <new-file>` writes the final snapshot checkpoint, after the requested
commands/turns or a clean session close and before teardown. Ordinary checkpoints require the
active perspective player's turn to be active. R4's all-AI batch instead certifies a completed round
from real `TURN_END` callbacks and requires exactly one living AI turn-active for the next round,
with no living humans. Native serialization retains that player's actual state.
`--mode load --save <file>` recognizes `C5RTSAVE`; original `CIV5` imports still use the
legacy reader below. The host uses the same post-load lifecycle, including `DoGameStarted`,
`RecalculateLandmasses` by default, and the readiness refresh.

All integers are unsigned little-endian 32-bit. `str` is a length followed by bytes, without a
terminator; lengths are 1..4096. Keys and identities are ASCII; the journal path uses the host's
Windows ANSI filename encoding. The v1 envelope is:

1. Eight bytes `C5RTSAVE`, format version `1`, field count `14` (`13` declares absent host history).
2. `(str key, str value)` pairs, written in lexical key order. Keys must be unique and
   exactly those below; future/unknown versions and fields refuse.
3. Turn, active player, pregame byte length, total inflated byte length, compressed byte length.
4. One **finished** zlib stream (Z_FINISH, including Adler-32). Its inflated bytes are the DLL's
   `ICvPreGame1::write` stream followed by `Game::Write`, `Map::Write`, 64 `Team::Write` calls,
   64 `Player::Write` calls, and `WriteSupportingClassData`, in the existing order. With the
   fourteenth field, exact host callback history and its u32 byte-length footer follow the DLL
   stream. No object memory images or invented engine fields are added by the host.
5. 64 lowercase ASCII hex characters: SHA256 of every preceding byte, including the header.

| Header field | Meaning |
|---|---|
| `runtime_version` | `civ5-x64-save-v1` |
| `runtime_sha256` | SHA256 of the bundle identity described below |
| `host_sha256`, `dll_sha256` | Exact executable and engine DLL bytes |
| `db_sha256`, `text_sha256` | Input gameplay/localization DB bytes, hashed **before** the engine opens or modifies them |
| `fixture_sha256` | Original map or imported save bytes; preserved when loading and resaving v1 |
| `rules` | `VP-5.4.6-43;dll-sha256=<hash>`; DLL hash includes the applied source fixes |
| `mods` | `modded.db-sha256=<hash>;gameplay-lua=unsupported`, plus `;activated-registry-sha256=<hash>` when `--mods` is supplied; both assembled content and explicit loader input are bound, without claiming a Lua mod loader |
| `checkpoint` | `final` |
| `commands_path`, `commands_sha256` | Absolute command-journal reference and exact bytes at the checkpoint; no commands produces an empty journal |
| `parent_save_sha256` | SHA256 of the entire loaded v1 save, or 64 zeroes for a new game/original import |
| `diagnostic_history` | `host-events-v1`; omitted only in the original 13-field representation, which explicitly means absent history |

The bundle hash input is ASCII `civ5-x64-save-v1\n<host hash>\n<DLL hash>` followed by newline
and the SHA256 of each library, in this order: `r1_sqlite.dll`, `r1_lua.dll`, `zlib1.dll`,
`MSVCR90.dll`, `MSVCP90.dll`. Loaded modules supply their actual paths; an unloaded dependency
must exist beside the host. This identifies the native runtime used for serialization; the Rust
session driver is recorded separately by the stand and is not part of the serialized engine.

The loader verifies the envelope checksum, exact runtime/rules/mods/host/DLL/DB/text identities,
field and size bounds, full zlib consumption, full pregame/state consumption, and agreement of
the header's turn/player with the DLL. Fixture and journal hashes are provenance, not requests
to open paths from the save. Loading is self-contained given the matching binaries and DBs;
replay additionally requires the referenced journals and parent saves to be retained.

R8 stores host observation history as two lists: u32 combat count, length-prefixed exact combat
event JSON strings, u32 city-damage count, and their exact JSON strings. A final u32 gives the
combined list bytes (excluding the footer). The decoder splits this section before the DLL
reader, validates both lists before calling the engine, then restores event sequences before
the first loaded snapshot. Limits: 100,000 events per list, 4,096 bytes per event, 16 MiB for
strings plus their lengths, and the existing total inflated limit. Canonical JSON keys/types,
integer bounds, consecutive sequences and nondecreasing turns through the save turn are checked.
The 13-field layout reads with empty, explicitly absent history; exact binary identity checks
remain in force, so this is not cross-build migration.

The original R2 qualification covered turn 1/2 with empty combat history. R8 adds three fresh
R2 triplets, two fresh-process immediate byte comparisons on all nine PATHS after the existing
30-turn combat fixture, and 30 native decoder / four publication checks. Big-game continuation
qualification is recorded separately in `stand/evidence/r8-reload.json`; storing history alone
does not establish DLL reload determinism.

R8 also qualifies immediate representation on Huge/43: a real turn-100 v1 save is loaded
by two fresh processes on the exact same profile, and the original UTF-8 bytes of all nine
PATHS match the producer. No identity rebinding or history reconstruction is used. Production
DLL continuation still diverges. Research cache layouts and the separate
`host-events-r8-selection` marker are experimental and are rejected by the normal v1 decoder;
they are not a migration or a promoted save-format change. The research-only native-cache rollup
likewise does not change this production v1 contract: nine-PATH continuation can agree while
raw builder/player state still differs. Full raw equality remains a separate mandatory gate.

Bounds remain 64 MiB on disk and 256 MiB inflated. Publication uses a new `<file>.tmp`, checks
write/flush/close, then renames on the same volume without replacement. Existing destinations
and pre-existing temporary files are never overwritten. This is an integrity checksum, not an
authentication signature. Cross-build/architecture migration and export to `.Civ5Save` are not
supported. Original-client byte round-trip is not promised.

The x64 adapter retains 32-bit container/path counts and corrects `WriteTypeArray` plus the
14 hand-written espionage count writes to match their int/uint readers. The original readers
and rules are retained. See `vp_x64_save_counts.patch` and `check_r2_import.py`.

Verification (private output directories must be new):

    python host/check_r2_roundtrip.py --build-dir host/out/x64-save-final --out host/work/r2/save-check --repeat 3
    python host/check_r2_save.py --build-dir host/out/x64-save-final --save <checkpoint.c5rt> --out <native-check-dir>

The first runs three fresh save-at-1/load-to-2/control-to-2 triplets, checks all nine unchanged
semantic paths immediately after load and after continuation, verifies the producer against
the legacy CLI pins, and checks resave ancestry. The second tests the native decoder/publisher
without loading VP. Each saves detailed evidence; neither rewrites pins or fixtures.

# .Civ5Save layout (save version 8, game 1.0.3.279, Vox Populi 5.4.6)

What `save.cpp` reads and checks. Verified on four saves, all loaded through the installed DLL with every block
ending exactly where the next begins and the stream consumed to the last byte:

| fixture | bytes | sha256 | turn | chunks | inflated |
|---|---|---|---|---|---|
| `auto\AutoSave_Initial_0000 BC-4000` (2026-10-07 15:23) | 214,960 | 664F4120…67020D | 0 | 4 | 13,148,600 |
| `auto\prev\0ldAutoSave_Initial_0000 BC-4000` (14:50) | 208,519 | 757AD74A…AD1E91 | 0 | 3 | 13,149,208 |
| `Augustus Caesar_0030 BC-3250` (2026-10-05) | 684,154 | 1C26C21F…702733 | 30 | 11 | 39,200,349 |
| `quick\QuickSave` (2026-10-06, before the 10-07 DLL) | 1,813,118 | CC75A803…F937C | 135 | 28 | 48,401,001 |

`str` = u32 length + bytes, no terminator. All integers little-endian.

## File

1. **Exe header** (the exe's; field names are the community's reading):
   `"CIV5"`, u32 version = 8, str game version, str build, u32 turn, u8 (0), str civ, str handicap, str start era,
   str current era, str game speed, str world size, str map script;
   u32 n + n x (16-byte GUID, u32 enabled, str name) DLC;
   u32 n + n x (str id, u32 version, str name) mods;
   then, same shape in every save: u32 0, u32 0, str player colour, 16 bytes, str "1.0.0", 16 bytes, u32 0.
2. **CvPreGame block**: `CvPreGame::write` = `saveSlotHints` (u32 3, ...) + `writeArchive` (u32 6, ...).
   Its length is only known by reading it: `ICvPreGame1::read(stream, true)` must stop exactly at part 3.
3. **u32 2** (the exe's; meaning unknown, 2 in every save).
4. **Game data**: one zlib stream (`78 9c`) cut into chunks, each `[u32 length][length bytes]`; every chunk is 65536
   bytes except the last, which ends the file. The stream ends with `Z_SYNC_FLUSH` (`00 00 ff ff`), never `Z_FINISH`,
   so there is no end-of-stream marker and no Adler-32: completeness = last chunk ends the file, the stream ends
   with the sync marker and inflate stops between deflate blocks.

## Inside the game data (exe's order)

`ICvGame1::Read` -> `ICvMap1::Read` -> `ICvTeam1::Read` for teams 0..63 -> `ICvPlayer1::Read` for players 0..63
(`ICvGame1::GetPlayer`) -> `ICvGame1::ReadSupportingClassData`, which ends exactly at the end of the stream.
Team records are 20,534-20,618 bytes; supporting class data 5,316 bytes at turn 0, 98,456 at turns 30 and 135.
`CvPlayer::Read` of player 63 (`MAX_CIV_PLAYERS`) runs the "after all players are loaded" updates, so teams must
come before players.

## The earlier probe's misreadings

The first probe inflated the file from the first zlib byte to the end, so every 4-byte chunk length (`00 00 01 00`)
went into inflate as deflate data. zlib does not reject that; it decodes plausible garbage for a while and then
resynchronises. Everything unexplained came from it: the "8 missing bytes" after the pregame (u32 2 + the first
chunk's length), the "15 bytes" after the game block of the QuickSave, the "bitfield size mismatch" in the
QuickSave's and the turn-30 save's plots, and the corrupt-looking player 1 of the turn-0 autosave. In the turn-0
autosave and the turn-30 save the first wrong byte of the inflated stream is the one decoded at compressed offset
+65536 (checked byte by byte).

## Tracing a load

`CIV5_SAVE_TRACE=<from>-<to>` (positions in the inflated stream) makes the loader write every DLL read in that range
to `<out>\save_trace.txt`; `python host\save_trace.py <out>` turns it into source lines of the DLL (needs the PDB of
the exact DLL: `toolchain\out`). This is how the misread above was found: the reads stay aligned with the DLL's
`Serialize` code up to the first byte decoded from a chunk length.
