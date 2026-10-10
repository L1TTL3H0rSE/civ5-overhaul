# C2e provenance — nine rendering questions

ANALYST under mandate 14a and the owner's 10 October 2026 decision
“Выбираю свой клиент”. Worktree `C:\Dev\_Personal\_Mods\civ5-c2e`, branch
`codex/C2e`, launch base `ede2caaa5f10fb189d5ce2c4cdbd8fccd9643886`.
**The implementer C3f receives `client/spec` only.** C3e's concurrent
provider/context work, client/src and client/out were not changed or executed.
The only tracked exception outside spec is the authorized schema extension
in client/tools/contract_vectors.py. No push or merge is part of C2e.

**No analysis artifact is referenced from the contracts or vectors.** Binary
area IDs below identify purpose only. No native addresses, storage offsets,
disassembly, decompiled implementation or transcription of native code is
delivered. Independent fixtures express the written contracts and original
DATA. Private project copies, static extracts and authoring helpers remain
under this worktree's ignored `host/work/analysis/ui/C2E-RENDER/`; they are
not implementer inputs. Contract pseudocode from decompilation: none.

## Evidence order and scope

Read first: C3d's nine open questions and A4c discrepancy ledger; M1 profile,
landmarks and tolerances; LAYOUT/STACK/TEXT/TEXTURE/STYLE/SCALE/DEFAULTS/
LIFETIME/LOAD contracts; C3d, A4c and A4b evidence; C3d's REPORT checkpoint;
mandate decisions 21,22(14a),27,41,42,46,47 and plan sections 8x,8y,8ab,9a,9b.
The launch baseline has 27 families and 481 vectors. Original corpus/data
were inspected before native analysis, and missing runtime evidence was
turned into the four proposals in [c2e-unresolved.md](c2e-unresolved.md).

| Evidence tier | Work performed and limit |
|---|---|
| CORPUS / DATA first | Compared unchanged BaseGame/Expansion1 MainMenu XML, styles, package UISkin declarations, font metrics, launcher scale/smooth source, installed texture/index entries and C3d own draw observations. No source winner was inferred from C1's candidate rank or from PNG colors. |
| CORPUS-public | Consulted official Microsoft API/specification pages listed below for sample centers, BC1 storage/reference precision and UNORM conversion. These do not identify the native bound state or exact owner-GPU rounding. |
| BINARY by UI area | Used the copied earlier UI Ghidra project, matching the original DX11 executable identity below; followed bounded control traversal, caption, Image, skin selection and UI renderer/state paths. Static results are not game execution. |
| Later measurement | Actual A4b post-activation sources and complete draw-to-sampler/blend/output bindings remain UNKNOWN. Registered states, shader bytecode and an API default are insufficient to assert the state of a reference draw. |

The reference PNG was hashed and treated as immutable measurement input.
No rule, offset, border, decoder rounding, tolerance or sampler was fitted
to its pixels. C3d's own dumps describe its renderer; they are not native
draw traces. The archived launcher log corroborates P2 dimensions, but is
not a source-selection or GPU-state trace.

## Source qualifications and corrections

1. **Eligibility before priority:** native UI selection retains BaseGame
   Common/current-platform skins and one selected non-BaseGame set. Package
   Common art is a distinct eligibility question. Applying priority to every
   installed expansion UI directory was not the native rule.
2. **Conditional MainMenu:** with selected set Expansion2 and no stronger
   imported hit, installed DATA selects BaseGame MainMenu.xml; no MainMenu
   XML is present in the scoped Expansion2/UI_4K/EUI/VPUI roots. This XML has
   a 480×480 Grid, Grid9Detail140, distinct Exit offset and full-size side
   Images, and no upper detail Image. Expansion1's alternative remains a
   valid separately identified source. A4b's actual selected set is UNKNOWN.
3. **Negative detail inventory:** all 147 installed FPK entry tables were
   examined for the detail DDS and index names; only the two Expansion1
   entries below matched. The Assets loose-name scan found no alternative.
   The rule remains conditional on actual mount/override eligibility.
4. **Landmarks:** the former default table was arithmetically correct for its
   explicit Expansion1 source, but lacked that source qualification. New
   BaseGame geometry is separate; all old vector input/expected objects stay.
   The default/P2 stack and Exit corrections come from XML fields plus the
   unchanged anchor and stack rules. Both XMLs declare 300×1 separators;
   the table's 300×2 control claim was incorrect. DDS extent remains 512×2.
5. **Frozen closure:** the 399-candidate manifest remains byte-identical.
   It contains Grid9Detail140's candidate texture but omitted BaseGame
   MainMenu.xml. That additional DATA identity is recorded here and in
   LOAD-26. C3f must regenerate its own closure for its declared source set;
   C2e does not alter reference fixtures, pins or installed resources.

## Native areas examined

| Area identifier | Purpose / established boundary |
|---|---|
| UI-C2E-CLIP-ORDINARY | Ordinary and clipped base/container, Grid, Image and GridButton traversal; no implicit ordinary-parent rectangle clip. |
| UI-C2E-CLIP-NOCLIP | Generic parent's child dispatch, aggregate-bounds rejection and NoClip receiver/descendant distinction. |
| UI-C2E-CLIP-STACK | Specialized Stack ordinary/clipped traversal; outside children bypass coarse rejection, not an inherited shader clip; direct NoClip differs from generic traversal. |
| UI-C2E-CLIP-SCROLL | ScrollPanel FullClip/axis clip construction, nested incoming clip treatment and outside unscrolled children. Scrollbar internals and untraced controls are not generalized. |
| UI-C2E-CAPTION-INIT | Built-in label construction, GridButton parent/context, forced center anchor, embedded grid size and label measurement during initialization. |
| UI-C2E-CAPTION-OFFSET | TextOffset setter and anchor recalculation; numeric component flooring. |
| UI-C2E-CAPTION-DRAW | Normal/clipped caption placement, measured rectangle versus font baseline and glyph draw padding. Existing font metric rules were retained. |
| UI-C2E-IMAGE-EXTENT | Image initialization/XML stretch path and ImageData source/UV construction; confirms omitted crop and ignored TextureSize. Existing explicit stretch rules retained. |
| UI-C2E-SKIN-SET | Set selection, matching criteria, retention/deactivation and selected-set activation; separated UI roots from Common art. |
| UI-C2E-SCREEN-SIZE | Native integer UI screen-size getter and its shared screen dimensions, reconciled with launcher CORPUS. |
| UI-C2E-DRAW-ORDER | Drawable submission versus child traversal and GridButton caption; no separate outside-child overlay pass. |
| UI-C2E-PIPELINE-REGISTRY | UI primitive jobs, renderer sampler/blend registries and state registration. Several alternatives exist; complete draw-to-state binding was not established, so no native blend/sampler rule is promoted. |
| UI-C2E-SHADER-PATH | Embedded UI pixel shader groups and their relation to the open smooth helper. Static bytecode was inspected as data. No shader/GPU workload was executed; final presentation/format chain remains unproved. |

Decompiler completion was checked in the headless results, and bounded
instruction/data cross-references were used to check entry boundaries and
field use. A provisional shader-registration entry with an incorrect start
and unrelated renderer candidates were rejected as evidence. Tool completion
alone was not treated as proof of a behavioral rule.

## Tools, execution boundary and memory gate

- Ghidra **11.0.3 PUBLIC**, Microsoft OpenJDK **17.0.19+10-LTS**, headless only;
  earlier `civ5-c2d` UI project copied into the owned ignored analysis area.
  The source project and Ghidra installation in `civ5-c2` stayed read-only.
  Each admitted invocation used `MAXMEM=3G` (`-Xmx3G`) and two analysis CPUs,
  with owned project/home/temp/cache paths and no full-program reanalysis.
- PowerShell **7.6.6**, Python **3.13.2**, existing pefile **2024.8.26**, LLVM objdump **19.1.7**,
  repository FPK reader and standard-library data/hash tools. No dependency
  was installed. PE mapping was from file bytes, never live process memory.
- Existing Windows D3DCompiler **10.0.26100.9457** was used only for static
  shader disassembly; neither the original executable nor its shader code
  was loaded for execution. No CEG handling, patching or debugger attachment.
- No game, engine, own client, launcher, GPU probe or test render was run.
  No installed file, mod, save, reference, pin, vp-src or other worktree was
  changed. The explicitly requested pipeline status file is the sole write
  outside this worktree. No .env was read and no secret was exported.
- No software/tool download occurred. Public documentation was read through
  the browser tool; the already installed toolchain was reused.

Before every headless admission, free system commit was checked using the
owner's Win32_PerfFormattedData_PerfOS_Memory formula. The five admitted
checks (UTC, MiB) were 17:30:56 **8306.18**, 17:32:02 **6655.44**,
17:36:15 **7902.29**, 17:39:58 **8392.11**, 17:41:40 **11111.78**.
At 17:46:20 the next request saw **6029.44**, below **6144**, and did not
start. Subsequent wait/recheck timestamps and values are recorded in the
requested operational status; the waiting monitor rechecks every 60 seconds.
It only logs memory and cannot automatically launch analysis. The remaining
pipeline bindings are delivered as UNKNOWN with measurement proposals.
No process was killed to create headroom. Lower-memory corpus/schema work
continued while headless work waited.

## Validation and handoff limits

`python client/tools/contract_vectors.py --self-test` passes 27 synthetic
family sets, 34 rejection cases and rule-name parsing, including the new
CORPUS-public class and optional changelog. The full validator passes **27
families / 650 vectors**, schema/references only. New fixture arithmetic has
author-side assertions for representative intersections, anchor ties,
P2/default Grid/stack/Exit, crop, caption and BC1 boundaries. These assertions
do not execute C3f or validate native UI behavior.

The delivery audit verified that all 481 baseline vector input/expected
objects are preserved, including the
existing explicit Expansion1 cases. Six appended changelogs describe the new
source-qualified fixtures; no expectation was relaxed to improve a measured
image. Contract rows are appended, with superseded assumptions explicitly
identified. Remaining UNKNOWNs have proposals, not fabricated pixel vectors.
No new tracked file exceeds 1 MiB. The four local delivery commits are listed
in the operational status after their creation; no merge/push is authorized.

## Public provenance

Accessed 10 October 2026; primary Microsoft sources. URL and section also
appear at their contract rules/vector evidence. No native convention follows
merely from an API's documented default.

- [D3D11.3 Functional Specification, version 1.17](https://microsoft.github.io/DirectX-Specs/d3d/archive/D3D11_3_FunctionalSpec.htm),
  sections 19.5.1–3, 19.5.6 and 3.2.3.6.
- [Coordinate Systems (Direct3D 10)](https://learn.microsoft.com/en-us/windows/win32/direct3d10/d3d10-graphics-programming-guide-resources-coordinates),
  Pixel Coordinate System and Texel Coordinate System.
- [D3D11 Rasterization Rules](https://learn.microsoft.com/en-us/windows/win32/direct3d11/d3d10-graphics-programming-guide-rasterizer-stage-rules),
  Triangle Rasterization Rules.
- [Block Compression](https://learn.microsoft.com/en-us/windows/win32/direct3d10/d3d10-graphics-programming-guide-resources-block-compression), BC1.
- [Opaque and 1-Bit Alpha Textures](https://learn.microsoft.com/en-us/windows/win32/direct3d9/opaque-and-1-bit-alpha-textures),
  DXT1 block memory layout only; its illustrative interpolation rounding is
  not substituted for the named D3D11 reference profile.

## Input identities

`game/` is the read-only installation at
`Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V`.
`repo/` is the C2e launch checkout. `C3d/` and `A4b/` name the owner's
read-only `civ5-c3d` and `civ5-a4b` worktrees. Package-entry hashes identify
original payload bytes, not reconstructed or decoded images. Source hash
identity does not prove reference-session selection. CORPUS line references
use the established normalized newline convention; DATA cites named fields.

The following tables contain input identities only, with no asset payload,
binary-analysis locations or private extract references.

### Source, evidence and executable inputs

| Input | Bytes | SHA256 |
|---|---:|---|
| `game/Assets/UI/Styles.xml` | 54465 | `99294277279db2462fbf15dee401905351b80dc4dd5ecb151c0b4db1770d4374` |
| `game/Assets/UI/FrontEnd/MainMenu.lua` | 9170 | `ba20efc79f50b7ceeecc4a1fc6c2531ecfd64eaa06bd1dce7c0eec96b0251bc5` |
| `game/Assets/UI/FrontEnd/MainMenu.xml` | 12589 | `24182a32479ba935563da7fd6afaa0d8fea5f9d46f2407175893cfc4f9d4bbc3` |
| `game/Assets/UI/Fonts/Tw Cent MT/TwCenMT22.ggxml` | 23601 | `cc34055436e177b365a51aba2616e9cfe7b8127a2c3f5b24fa55f47daa711b36` |
| `game/Assets/DLC/Expansion/Expansion1.Civ5Pkg` | 16365 | `bf3a4ce8985b1b3de8bbb959d3e2695478ffdab238bff4d3a734ec8a2ec4fdff` |
| `game/Assets/DLC/Expansion2/Expansion2.Civ5Pkg` | 22555 | `c5886615f8c15f1f78c10f61ee8c708c12834756604c361a4273a1afb86281c7` |
| `game/Assets/DLC/Expansion2/UI/Styles_Expansion2.xml` | 610 | `e3f22aed79e910d5d11d3fe1eedde4897e8fdb52c09d72b07e56a26f3115050e` |
| `game/Assets/DLC/Expansion/UI/Styles_Expansion1.xml` | 10478 | `0b415c193b759217b302b6544f186fee82b9868830b036ec30d4b6499e561038` |
| `game/Assets/DLC/Expansion/UI/FrontEnd/MainMenu.xml` | 12928 | `6bbedbae42552bb76ac1a5f583b3e70016f3262726be5ffd767d3fde1f606138` |
| `game/CivilizationV_DX11.exe` | 16982584 | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| `game/civ5_uiscale.ini` | 472 | `951dca6e6e797edf4ea6caa306157d0caaf26998311403a5fde6ad00a20f1b51` |
| `repo/civ5-plan.md` | 287342 | `f34b2297f0d1434fa5f334e160d3d22f92a915ec89a5b63bfeb0f2311e74a9a6` |
| `repo/uiscale/civ5_uiscale.pyw` | 34958 | `7cfd5b27b6cb5799ffdc8733ae4baf5c40dc883c1cd75e9736442fbdab9e258a` |
| `repo/uiscale/civ5_uismooth.py` | 9987 | `c4e3ebe582f79ac5885900cf604e0c19a9af06333f853e5546a2b66f098c3e76` |
| `repo/stand/evidence/c3d-m1-pixels.json` | 535314 | `e882ecef99c6ccecbb369bceaa369df256a47393d2321e9b1db70e89d8fc80f5` |
| `repo/stand/evidence/a4c-m1-comparison.json` | 199287 | `c0c394794a6e35fe64265b2caf698ad591191104f1d20fc6914437e97cddb028` |
| `repo/stand/evidence/a4b-m1-reference.json` | 380974 | `799e35367f0f8417507dfbd14e905748e9e1b4467557645ff34329d8c5426bba` |
| `repo/client/spec/m1-main-menu-assets.json` | 288261 | `96a88e33745f8f65283e6e74a7c632f6501610fdf78490aa4dcf327a3297030c` |
| `repo/client/spec/c3d-open-questions.md` | 14334 | `8986213fa9c3200e130a63af7ca58c3dd99a45dca9fb2102285caae2536cb346` |
| `repo/client/spec/a4c-c3d-discrepancies.md` | 9541 | `2ae90eacc4a73d226526be385272aa7bce30de3fcb08da23946e2c99e93ccf52` |
| `C3d/host/work/astra/20261010-c3d/a4c-06/own-p2-tree.json` | 1768549 | `ddbe1e985006f201eff33cfbf57aff9fea49daf74c93b10ea21deb6c013dd236` |
| `C3d/client/out/m1-mounts.json` | 725588 | `8101103376758217ab91eb6e1c96591fdf3d06ffdf0eecd2272e5c4295680def` |
| `C3d/client/out/m1-assets.json` | 24535 | `4c4472e34d3dfbc1306e254f2a9d7094253e207e9e6ff7b54c6a615f8e015a49` |
| `A4b/host/work/astra/20261010-a4b/ref-1.png` | 6083661 | `a331d009d2b4586247a4aa9f1ed415bd4df64326cbaf5e630e067e86010fdc2a` |
| `A4b/host/work/playlogs/2026-10-10-183803/civ5_uiscale.log` | 32282 | `2318345235ec6433fa7c0db2546192c4f635851eeb234f9c18a4deb15807853a` |

### Selected and competing DDS payload identities

| Input | Bytes | SHA256 |
|---|---:|---|
| `game/Resource/DX9/Expansion1UITextures.fpk::civilzationvatlas.dds` | 1152128 | `8ee3eb48c699cc36500f9f7c76781aa5f8461d8bfc1f4712211f5ab63ffa1bee` |
| `game/Resource/DX9/Expansion1UITextures.fpk::civilzationv_logo.dds` | 124208 | `24f0106d65468ca2ffc8721f643e1a1e25f5c5ea08a5423fbb5f8541402ce4c3` |
| `game/Resource/DX9/Expansion1UITextures.fpk::bottomframe.dds` | 38656 | `d1ca3b25ea1e353fbb2cdf98d3d632dbc642e835a8c6cfe0113f4435bf1314a7` |
| `game/Resource/DX9/Expansion1UITextures.fpk::topframe.dds` | 80448 | `a498010b5cefbcbf82e1d06cfc6f0b23b406d6ef49e35c221249313203c87255` |
| `game/Resource/DX9/Expansion1UITextures.fpk::topframe_mainmenu_detail.dds` | 3600 | `6f43f9139cb1ba2c5b8460a2ffd900724e4396efe2b3a57ebd04bf3fb0258f72` |
| `game/Resource/DX9/Expansion1UITextures.fpk::windowtrimleft.dds` | 129688 | `89f38f79a5c8bb16c507963a38bf6b9e68998cc8baaece1337a70838670392ed` |
| `game/Resource/DX9/Expansion1UITextures.fpk::windowtrimright.dds` | 129688 | `0f8b9134086f02097743f2fcd45562e73110c854f34b62dd4ff2957f8e076ef5` |
| `game/Resource/DX9/Expansion1UITextures.fpk::grid9detail140.dds` | 349652 | `04966f61d3f57b9dc4161aae7ba9474d363faad7ca7979042ca586b0d01b32f3` |
| `game/Resource/DX9/Expansion1UITextures.fpk::grid9detail162.dds` | 349652 | `694d323892b2e970c6cd79d81eba03de7290431492e5dd4fc03642fb5b842773` |
| `game/Resource/DX9/Expansion1UITextures.fpk::civilzationv_logo-index.dds` | 63128 | `d1f6f7bdcd8933a7e7bf345c5db7b706037c7ccc9d54d8013a63c62aa0137196` |
| `game/Resource/DX9/Expansion1UITextures.fpk::bottomframe-index.dds` | 8320 | `16bf352f36cc0647dcebb441ba9a4cc926125ed2823281d0f4ea87d43e960a74` |
| `game/Resource/DX9/Expansion1UITextures.fpk::topframe-index.dds` | 8320 | `f0618cb5ec41b8744f5af3257c53cc7beebabef3ff8a85e78382580c77c251b2` |
| `game/Resource/DX9/Expansion1UITextures.fpk::topframe_mainmenu_detail-index.dds` | 4224 | `6d44ea7aead2cd7eb0455a5b00f880de93eeaf6174b838ff2cdb2fce652cc881` |
| `game/Resource/DX9/Expansion2UITextures.fpk::civilzationvatlas.dds` | 1152128 | `fb139d18f02169b40ac5b3270f703aec62e076da6cd51b22f444f71b09991dd7` |
| `game/Resource/DX9/Expansion2UITextures.fpk::civilzationv_logo.dds` | 115232 | `a38558797abfef41d2ec5f5ee2eed9a1adb7020cbb51be81a2ddf3d2addfa2ae` |
| `game/Resource/DX9/Expansion2UITextures.fpk::bottomframe.dds` | 62528 | `ee795ee7ddfb518b2613476135ca33d3e37c2aa2de029c328e9da9bc73c17414` |
| `game/Resource/DX9/Expansion2UITextures.fpk::topframe.dds` | 160064 | `e94cbc4df662df588be99cdb9869d7c804d0edd098dfac962719839728e20827` |
| `game/Resource/DX9/Expansion2UITextures.fpk::windowtrimleft.dds` | 92576 | `f35b701eba02004bfdd0a362fa20b5e01a695448bf69cd04f2506406d2cb51a6` |
| `game/Resource/DX9/Expansion2UITextures.fpk::windowtrimright.dds` | 89184 | `9f11995d76301281082df06a99f678716f72978917a775f9a5c0f4de2a8d1d72` |
| `game/Resource/DX9/Expansion2UITextures.fpk::bar300x2.dds` | 5248 | `5b5ab8588153d0c6bfbac31025dcad5a58cbf5a32559c434e2e0f4c60741bd07` |
| `game/Resource/DX9/Expansion2UITextures.fpk::grid9detail140.dds` | 349652 | `5b90210e806964f4cb4327ba8bd6dfd560ba23d66f9f0368c39db2d1fd4f997c` |
| `game/Resource/DX9/Expansion2UITextures.fpk::civilzationv_logo-index.dds` | 63128 | `2ba1261124bc5175c4d2437a47ec5872277a4eb99da79d2383a13427df36c65f` |
| `game/Resource/DX9/Expansion2UITextures.fpk::bottomframe-index.dds` | 8320 | `699e35848432f228486614146ed4c696fb6a19babd0b49e20649c1574a734833` |
| `game/Resource/DX9/Expansion2UITextures.fpk::topframe-index.dds` | 8320 | `aa68c4e04b38bb5a6c42c7fb8860c539b4e861ab0b71605366192aa4c569de78` |
| `game/Resource/DX9/Expansion2UITextures.fpk::windowtrimleft-index.dds` | 19434 | `3c9093520806a60b0f8b41ec8f800fa671d6995c54263ae1cee21eef2b7cf63b` |
| `game/Resource/DX9/Expansion2UITextures.fpk::windowtrimright-index.dds` | 19434 | `809a4a8281ce2286721ffb7ae4c4966183087f40b2b5c3606727c11135e89795` |
| `game/Resource/DX9/UITextures.fpk::civilzationvatlas.dds` | 9100928 | `ca081cb3ff482bbec884af3bd580836c3f78dc124691f5697fd24de2fede6ecc` |
| `game/Resource/DX9/UITextures.fpk::civilzationv_logo.dds` | 131056 | `aa573d6bc01d4469316c0f257705a92e47b6e1131ebf4a9956ddb1b604baba4f` |
| `game/Resource/DX9/UITextures.fpk::bottomframe.dds` | 35072 | `2d964804126241ec024e07b08eb9aea5552feea8e148156405f861a0268dfac6` |
| `game/Resource/DX9/UITextures.fpk::topframe.dds` | 116544 | `d7e3168124238aa8f313bd27305010e079b0287d1901b21acc44d0244a333cba` |
| `game/Resource/DX9/UITextures.fpk::bar300x2.dds` | 5248 | `7cb1edd1c17ea8cebd51a8646b791c9f853075c7115f2d6d4c2fee4363c31888` |
| `game/Resource/DX9/UITextures.fpk::grid9detail140.dds` | 349652 | `22fbef452b8d5b1c6e8833b2f65d72bf7040917f7d4d2a323591f15fa1c0c555` |
| `game/Resource/DX9/UITextures.fpk::windowtrimleft.dds` | 26624 | `e88e86a5d5d10eba1dfb9e9e868d0b1007ed87ed9102ee4e2d8b893adcb40f2b` |
| `game/Resource/DX9/UITextures.fpk::windowtrimright.dds` | 26624 | `0e76cb3f1d094c1692fd383c6df7dbe5f8d6cbd798e3539a5292cbd94a75f0c0` |
| `game/Resource/DX9/UITextures.fpk::civilzationv_logo-index.dds` | 63128 | `b1960a3245f26fd4df3e640a76a9bde67a26c4328ed644c01b9ee34aa81ffce5` |
| `game/Resource/DX9/UITextures.fpk::bottomframe-index.dds` | 8320 | `46a74214ec1bb90edc1c9908ec0b05d7b25056891dc10627d00731a80e30cff4` |
| `game/Resource/DX9/UITextures.fpk::topframe-index.dds` | 8320 | `c1545fadd11a5fdc62665cdeefb81c5c3c84536c5e603aa6295d87cd5f5dc3d7` |
| `game/Resource/DX9/UITextures.fpk::windowtrimleft-index.dds` | 19434 | `d8a4f052df6b4a599b4aa2efb72586d7dacde5a4ee9c8843b7b50a348687b6a1` |
| `game/Resource/DX9/UITextures.fpk::windowtrimright-index.dds` | 19434 | `80e7ffad36b6fc2b7e45b31790f964f0dbda8e6bea82e430026cb60564305ab8` |
