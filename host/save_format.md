# Runtime save v1 (AMD64)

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
