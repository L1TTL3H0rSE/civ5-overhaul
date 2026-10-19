# A6 r5 world measurements — run 5c PARTIAL

ANALYST 14a, 19 October 2026. **Two full-memory dumps and one idle PrintWindow
PNG obtained through the authorized unhooked fallback. Both RenderDoc routes
crashed during load completion; zero GPU captures, 0/7 measured heights.**
The idle state was **T129 / 775 BC**, after Back and REFUSE, not idle T128.
This replaces run 5/5b in place. [JSON](r5-a6-world-measurements.json),
[C5o / C6k handoff](r5-a6-handoff.md).

## Run, options and attempts

First action 2026-10-18 22:49:30 UTC (19 October 01:49:30 Moscow); deadline
2026-10-19 03:19:30 UTC. Native Computer Use gate passed: node_repl + @oai/sky,
two initial windows. The run-5b game and launchers were already absent, so no
old dialog was available to close; its exit code remains unknown. The live
63-save manifest matched the baseline before this run.

RenderDoc: **Ref All Resources OFF; API validation OFF; callstacks OFF;
verify buffer access OFF; hook children ON; allow fullscreen ON; soft memory
limit 0.** These are CLI defaults except explicit hook-children; no ref-all flag.
D3D11 overlay and target control confirmed attachment in attempts 1 and 3.
Desktop 1920×1080; actual game client 1914×1051, DPI 96, scale 1. The direct
fallback bypassed the wrapper but retained this actual profile. A4b P2 pixel
equality is inapplicable. Controller/helpers ran separately, outside the hook;
Python_DebugEnabled remained false, no helper listener was observed.

| Attempt | Route | Game start UTC | Result and observed exit UTC | Exit code |
|---|---|---|---|---|
| 1 | RenderDoc → scale-1 wrapper → game | 22:50:55.882 | Crash; 22:55:04.227 | `0xE06D7363` / -529697949 |
| 2 | Unhooked scale-1 wrapper → game | 22:55:29.345 | Normal exit without saving; 23:10:47.160 | `0` |
| 3 | Direct x86 renderdoccmd, SteamAppId/SteamGameId=8930 | 23:11:15.649 | Crash; 23:16:47.226 | `0xC0000005` / -1073741819 |

Attempt 1: Load Game 22:53:29.999 UTC; Continue Your Journey
22:54:33.570. A transient T128 HUD/world was visible. Game Crash reports
**0xe06d7363 (Unknown Exception)** at 01:54:33 Moscow. Two B1 capture requests
were sent at 22:54:34.652562 and 22:54:36.651940 UTC; no capture completed.
The dialog time precedes the first request. Its own **OK** button was clicked
at 22:55:03.411 UTC. The process exited 248.347 seconds after start. All
associated launchers/controllers were absent by 22:55:18; no kill.

Attempt 3: Load Game 23:15:27.834 UTC; **Game Crash / 0xc0000005 (Access
Violation)** at 02:16:04 Moscow, still Loading, before Continue or a capture
request. The dialog names `renderdoc.dll` as the fault module. Its own **OK**
button was clicked 23:16:46.336 UTC. Exit followed after 331.578 seconds from
start; renderdoccmd returned 0 and the standalone controller disconnected.
Both dialogs were closed: **2**. Run-5b's absent dialog is not counted.

Dialog free virtual address space / largest free block: attempt 1 54,400 /
1,024 KiB; attempt 3 54,656 / 572 KiB. These observations support investigating
32-bit address-space pressure but do not prove the root cause. System free
commit is a separate quantity. Crash screenshots remain private; hashes:
attempt 1 `5d81b00c1a83d6b43af4760b4fb9ddc39c20075de106be6c4cd67f4591be2759`;
attempt 3 `b793e4ae6f66582cdad993f1703e0e7d1a4335b339f70b5809a178afb5ac9781`.

## Unhooked B3/B4/B5 and D1

Attempt 2: Load Game 22:58:10.098; Continue Your Journey 22:59:09.563;
France **Back** 22:59:41.802; Venice **REFUSE** 23:00:23.104 UTC. The game
then settled without further gameplay input at T129 / 775 BC with the Rome
banner and CHOOSE PRODUCTION visible. No End Turn, world click, unit order,
notification, production choice or save was issued. This observed phase is
not relabelled as T128. No UI transition establishes C5p queue-drain timing.

Idle PrintWindow PNG: `r5c-a2-idle-hud-1.png`, 4,468,127 bytes,
1914×1051, cursorless; 23:01:06.585861–23:01:06.916991 UTC;
SHA256 `23ae776e190e24afd6212701a7884ccac4837b0cb5eb704f5d9cf082dcf145cf`. It confirms the idle visual state and is not
a GPU capture, terrain-height measurement or camera measurement.

D1 used the independent Python ctypes MiniDumpWriteDump helper with
FullMemory | HandleData | ThreadInfo. Two successful dumps are 17.420 seconds
apart measured from first completion to second start (80.144 seconds between
starts). Requested `T128` filenames are retained, but both represent the
observed T129 idle state. No GPU captures occurred between the fallback pair.

| Private artifact | Bytes | SHA256 |
|---|---:|---|
| r5c-T128-idle-1.dmp | 2,976,301,356 | `196b9e0bcb541dc42cb5c18c47fb6566fa0047cda289f05b955bc13072535412` |
| r5c-T128-idle-2.dmp | 2,977,609,132 | `7e0896e93318acbaddf78bd1bb6c45cb6916b686d0e7448285c25f25fcf28d82` |

Full module lists/base addresses, game PID, dump timestamps and sampled
main-thread state are recorded in the adjacent private JSON files and the
status file. The listed modules include `CivilizationV_DX11.exe`,
`CvGameCore_Expansion2.dll`, `d3dx9_42.dll`; no separately named terrain/granny
DLL was found. That does not establish how those components are linked.
Only artifact hashes/sizes and module names from D1 enter git. No raster,
decrypted code, camera getter or event queue was extracted or analysed.

F10 entered strategic view at 23:09:48.426 and returned to 3D at 23:10:01.862
UTC, with the required settling waits. These were visible UI observations,
not strategic/3D GPU captures. B5 used Escape → EXIT TO WINDOWS; **Yes** was
clicked at 23:10:40.398 to: “This will close Civilization V without saving
your game. Are you sure you want to do this?” Exit code 0 confirmed.

## C1 — seven plot centres

No captured resource → no qualified texel/vertex → no raw16 → no measured Z.
All values remain **null / NOT MEASURED**; no height uncertainty can be assigned.
C6j analytical target indices and C6h XY tolerance 0.003 are inherited, not new
measurements. Terrain/seabed, visual water and hover-plane Z remain distinct.

| Plot | Grid | Model raster index | raw16 | Z |
|---|---|---|---|---|
| Rome | 65,33 | 4319,2240 | null | null |
| east | 66,33 | 4383,2240 | null | null |
| northeast forest | 66,34 | 4351,2304 | null | null |
| northwest hill | 65,34 | 4287,2304 | null | null |
| west | 64,33 | 4255,2240 | null | null |
| southwest coast | 65,32 | 4287,2176 | null | null |
| southeast coast | 66,32 | 4351,2176 | null | null |

## C2–C5 and Part A

C2: 0/19,588 samples, no raster dimensions/format/decoded hash/table; no terrain
draw/shader/input-layout/buffer/constants/SRV/sampler/RTV extraction. C3: no view,
projection, near/far/FOV or Rome banner anchor. C4: **NOT RUN**; the two memory
dumps are not a second-load height-resource repeatability comparison. B6 did
not run after both permitted RenderDoc routes failed. C5: no strategic GPU
analysis or twelve C6i proposal measurements. No C6i report was fabricated.
Part A: **NOT RUN**, despite budget remaining: the authorized fallback was
exhausted and another restart was not permitted. Reuse prior r3 BC1 results;
no device probe or replay was run. C5p queue-drain UNKNOWN stays unchanged.

## Gates and integrity

Launch free commit: 12,378.332 / 11,608.023 / 8,176.859 MiB. D1-1 waited six
60-second intervals from 23:01:07.448 to 23:07:09.529 UTC: free commit
2,612.953; 2,648.945; 2,454.090; 2,323.387; 2,275.293; 2,412.418 MiB.
The gate then passed at 6,885.063 MiB; D1-2 passed at 6,463.910 MiB.
Immediate helper checks also passed. No process was killed or settings changed
to free memory. Disk gates C: ≥30 GiB / E: ≥100 GiB passed; owned E: data
remains below 40 GB. External-input pauses 0; firewall prompts 0; STOP absent
at executed phase boundaries. Concurrent clients/probes and ChatGPT were left
untouched. All original-game/capture/launcher processes have ended.

Post-exit manifest at 2026-10-18T23:17:11.038741+00:00: 63 files, two automatic saves
changed during the unhooked load, no additions/deletions. Nothing restored:

- `auto/AutoSave_0128 BC-0800.Civ5Save`: `c6ba4b7e2503b02181f6975af140d4bc10ac2929a2cbb64105d6088f8dcf000c` → `5e9dc08e7bf2f62de51db7a03997665ba85857e80f2460558fd3136fe3684f72`.
- `auto/AutoSave_Post_0128 BC-0800.Civ5Save`: `678a87a39670b0649c15af0e8959c117857123affbdf6745523334d5d53325a9` → `631fdb692e2adc37f443503e950ce3b4e6a999f50184472ae2da6d3f8da01306`.

The reference save retains SHA256
`613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`. config.ini, UserSettings.ini,
GraphicsSettingsDX11.ini, launcher INI/scripts and scale-1 wrapper are
byte-identical before/after; hashes are in JSON. The game created its own
crash artifacts; their contents were not read. Logs were inspected by names,
sizes and timestamps only: attempt 1 `Logs/init_host.log` 42 → 0 bytes;
attempt 3 changed entries (same size may have a newer timestamp):

- `Logs/APP.log`: 39 → 39 bytes.
- `Logs/CustomMods.log`: 42869 → 42699 bytes.
- `Logs/Database.log`: 2269 → 2269 bytes.
- `Logs/Localization.log`: 5929 → 5929 bytes.
- `Logs/Lua.log`: 35853 → 33949 bytes.
- `Logs/SteamCloud.log`: 646 → 646 bytes.
- `Logs/achievements_debug.log`: 33587 → 33587 bytes.
- `Logs/init_host.log`: 42 → 42 bytes.
- `Logs/modding.log`: 88 → 88 bytes.
- `Logs/net_message_debug.log`: 91091 → 569 bytes.
- `Logs/stopwatch.log`: 50621 → 50621 bytes.
- `Logs/system_init.log`: 3991 → 3852 bytes.
- `Logs/xml-perf.log`: 8101 → 8101 bytes.
- `Logs/xml.log`: 3769 → 3769 bytes.

## Qualification and validation

Decision 130 / UNRESOLVED-Z stays in force. **Zero new measured world vectors
and zero resolved rules.** The requested measured-vector replacement is not
possible without a qualifying source. The isolated `a6` suite instead guards
this partial-result evidence, the two artifact identities and the null heights;
its PASS must not be called native conformance. All inherited suites remain
present. All 17 suites and all 17 self-tests PASS (5,285 inherited vectors); a6 rejects
23 corrupt reports. The first a6 check rejected legitimate .drv/.asi/.flt module
filenames; its name allowlist was corrected before the full passing run. No game pixels, textures, shaders, code or addresses
enter git; data and helpers stay on E:. Local commits only, no push/merge.
