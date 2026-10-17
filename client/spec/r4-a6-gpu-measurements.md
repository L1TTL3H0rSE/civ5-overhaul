# A6 run 4 GPU measurements

**STATUS: BLOCKED. ANALYST under 14a.** 17 October 2026. Implementers receive `client/spec` only; private captures, screenshots, shader/texture data and analysis scripts are not implementation inputs.

The fresh approved scale-1 route worked: RenderDoc capture -> owner scale-1 wrapper -> CivilizationV_DX11. Target control confirmed D3D11. Desktop 1920x1080; game client 1914x1051, origin (3,26), DPI 96. The launcher took its unpatched scale-1 branch. Hook children and reference all resources ON; API validation and callstacks OFF; overlay visible. No direct-exe fallback, second launch or probe run.

An existing Chrome window covered the game from 02:10:10.900 to 02:20:23.364 UTC (612.46 seconds). Repeated GetLastInputInfo samples retained the same tick; no external-input pause or agent game input occurred. The brief requires waiting up to ten minutes for covering windows. The requested permission to activate only the game had no response. Mods -> Next and normal Exit were therefore not attempted. The game remains running; this is not successful cleanup or an after-exit audit.

## Capture evidence and profile limits

One diagnostic **ordinary main menu** capture: `r4-native-a1_frame25314`, capture id 0, frame 25314, 352,220,360 bytes, SHA256 `4b8520c5dc0e38383848732d4fd084dd18d3fa1310f9867ae2cfc46a2e6268d1`. Triggered through RenderDoc target control without a game hotkey. This is not one of the three required mods-menu captures. Required M1 count: **0**.

One client-area PrintWindow PNG, 1914x1051, SHA256 `2e374a821e0f05183d3c82468651a7bbf9d1dd64ea300df283d3853f916de31d`, shows the Babylon background, upper-right Civilization V logo and centred ornamental frame with ordinary Single Player / Multiplayer / Mods / Options / Other / DLC / Exit entries. The A4b mods-menu composition was not reached, so its control layout cannot be qualified from this image. Frame/logo/background placement has the familiar overall menu composition, but that is a qualitative observation only. P2/A4b 3834x2120 pixel equality is NOT APPLICABLE; no resize, equality or acceptance claim. Pointer parking was not performed. Three earlier BitBlt diagnostics captured Chrome and are excluded.

The RDC was not replayed. Launch passed at 8243.41 MiB free commit. All 9 replay admission samples failed 6144 MiB (minimum 4788.64, last 4853.88); samples were spaced at least 60 seconds. The own waiter was cancelled after the UI wait expired. No replay process or allocation was started, and no other process was stopped to free memory.

## Results by measurement

| Measurement | Result | Remaining UNKNOWN |
|---|---|---|
| MEASURE-C2E-PIPELINE | 0/12 observation groups; inventory in JSON. | Draw-role mapping, shader hashes, layout, vertices/UVs, constants, SRVs, samplers, blend/write mask, raster/viewport/scissor/MSAA, pass RTVs, swapchain and final conversion. |
| MEASURE-C2E-BC1 | Existing r3 device results reused, no rerun. Current adapter/driver still RTX 3060 Ti / 32.0.16.1692. Existing 48-vector document revalidated. | Native background compressed upload versus CPU expansion, resource/view format, shader/sampler and final output path; overall closure NO. |
| MEASURE-C2E-SOURCES, textures | 0 identified; actual visible resource population UNKNOWN. The r3 corpus has 229 decoded candidates of 289, not observed winners. | Every native resource-to-file match; XML/Lua/styles/fonts and activation/mount questions also remain open. |
| MEASURE-C2E-CLIP | Real menu states NOT MEASURED. Isolated fixtures NOT RUN as instructed. | No new generic clip or sample-boundary rule. |
| MEASURE-C4A-COMPOSITE | NOT RUN. No save loaded, transient HUD or France/HUD frame. | HUD/world or HUD/leader compositing targets and state. |
| C6a strategic view | NOT RUN; hotkey not sent. | Native SV textures, hex geometry, layer order and camera. |

The r3 probe remains bounded device evidence for sixteen BC1 blocks and three sampling modes. Its float/UNORM readbacks and proposed C2-TEXTURE-16/17/18 are reused from [r3 measurements](r3-a6-gpu-measurements.md) and [r3 vectors](r3-a6-bc1-vectors.json). Revalidation is schema/reference validation, not new GPU execution or a portable decoder formula. File hashes are in [r4 numerical evidence](r4-a6-gpu-measurements.json).

## A6 measurement addendum

No new contract rule is proposed: this run has no qualifying replay observation. C2-SCALE-14, C2-STYLE-14 and C2-TEXTURE-15 retain UNKNOWN. Existing contracts, expected outcomes, tolerances and vectors are byte-unchanged. No fabricated vector is added for unmeasured state. All thirteen existing suites and their self-tests PASS: 5179 vectors, schema/references plus 58 bounded C6i arithmetic cases; native rendering acceptance NOT RUN. The 48 reused r3 cases also pass explicit `validate_document` validation.

## Ordered C3h handoff

1. Keep current UNKNOWN diagnostics and native acceptance gates. The ordinary-menu diagnostic supplies no implementation state binding.
2. Use r3 BC1 device vectors only for their exact GPU/driver and synthetic inputs; do not generalize them to native texture upload, blending or presentation.
3. Complete the authorized three settled mods-menu captures and one PrintWindow at the actual Full-HD scale-1 profile when foreground access is available. Preserve the distinct P2 scale-2 smooth profile.
4. Replay only after the 6144-MiB admission gate. Retain v2's 64-KiB constant-buffer, 64M-texel, 4-MiB action-record bounds, cooperative stop file and independent 3-GiB commit guard. The latter was prepared but not exercised in r4.
5. Match decoded mip hashes to independently read DDS candidates, then append only qualified draw/state rules and vectors. Follow the full target chain to Present before assigning gamma or blend behavior.

## C6a / C4u phase note

No new phase evidence. The permitted next load is the exact m2ref T128 save, hash `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`. A5 establishes the opportunity for transient T128 HUD, then automatic processing and France diplomacy. Capture the transient if possible and the France/HUD composite. Back or diplomatic answers remain forbidden. Record whether the allowed strategic-view hotkey works; a blocked hotkey is not an SV capture. Part C is gated on completion of A and B and remains [NOT RUN](3d/r4-a6-c6i-measurements.md).

## Integrity and procedural account

All 63 saves matched the baseline manifest before launch and at the 02:20:48 UTC running-game snapshot: no new/deleted/changed files and no restoration. The three game ini files, owner launcher, launcher ini, smooth helper and scale-1 wrapper remain byte-identical. This does not certify state after the game eventually exits.

The first standalone qrenderdoc controller inherited Python_DebugEnabled=true and briefly listened on localhost port 5678. It was stopped cooperatively; that RenderDoc preference was disabled and the replacement checked with no listener. No helper/probe ran under the hook, no firewall prompt was observed, and no permission was answered. The game and explicitly required launcher wrapper are the capture targets. A separate own `qrenderdoc --help` process was stopped after it opened a GUI. The required literal first-tool ordering was missed because tool discovery and skill loading preceded successful `sky.list_windows`; it was the first native Computer Use call. These deviations are retained rather than hidden.
