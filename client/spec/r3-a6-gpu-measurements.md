# A6 run 3 GPU measurements

**Required Mods/HUD/SV captures BLOCKED; device probe completed. ANALYST under 14a.**
17 October 2026. Implementers receive `client/spec` only. They must not read
captures, shaders, texture data, replay scripts or other private analysis files.
This run adds measured device data and does not establish native M1 acceptance.

The run-3 profile is Full HD, launcher scale 1 through the owner's unchanged
scale-1 wrapper. Launch began at 22:06:56 UTC. RenderDoc target control confirmed
`CivilizationV_DX11`, D3D11 and the wrapper-to-game child relationship. The game
client rectangle is 1914x1051 at screen origin (3,26), 96 DPI; desktop 1920x1080.
A4b frame equality at 3834x2120 is NOT APPLICABLE. The actual mods main menu was
not reached: a Windows Security prompt for the own instrumented probe remained
above Docker and the game, and Computer Use could not target that prompt.

One diagnostic capture of the ordinary main menu exists: `r3-native-a1_frame16784`,
RenderDoc capture id 0, frame 16784, 352,212,325 bytes, SHA256
`d6f14fc43d61ae16f685987e61a1835c115184a2b25d88b131f052ad4045e37c`.
It is not an M1 mods-menu capture and was not replayed. A client-area PrintWindow
PNG of that ordinary menu has SHA256
`ae568af01b224fdeb0e3ceef29e3a8e853bba8ed52f517f846e8d2e1657b7a2d`.
Its composition has a centred ornamental menu frame, right-top Civilization V
logo, Babylon background, separators and unhovered captions. This does not
establish the A4b mods-menu layout comparison: menu state, size and RenderDoc's
visible overlay differ, and no equality or same-layout acceptance is claimed.

## Results by measurement

| Measurement | Observed result | Remaining UNKNOWN |
|---|---|---|
| MEASURE-C2E-PIPELINE | 0/12 required mods-menu observation groups. An ordinary-main-menu diagnostic RDC exists but was not replayed; no native draw, shader hash, input layout, vertex/UV, constant, SRV/sampler, blend/write mask, raster/scissor/viewport, RTV, swapchain or final composite was measured. | All original-menu bindings and output-path rules. The 12-group inventory is a reporting denominator, not a count of contract rules. |
| MEASURE-C2E-BC1 | The 16 supplied synthetic blocks were uploaded as BC1_UNORM in a separate D3D11 probe on RTX 3060 Ti, driver 32.0.16.1692, feature level 11.0. Point centres, horizontal halfway samples and clamp-edge samples were read into R32G32B32A32_FLOAT and R8G8B8A8_UNORM targets. Two fresh uninstrumented runs were byte-identical. A separate Texture.Load shader matched every point texel in both formats. A RenderDoc-wrapped run also produced identical readbacks. | Original-game background resource/view, compressed upload versus CPU expansion, actual sampler, shader and final output path remain UNKNOWN. A general device decoder formula is not derived from 16 blocks. Overall BC1 closure: NO. |
| MEASURE-C2E-SOURCES, texture part | Own bounded DDS reader decoded and hashed mip 0 for 229 of 289 historical manifest candidates; 60 paths were absent. Those are candidate hashes, not native winners. | 0 actual textures identified; visible native texture population UNKNOWN. No captured resource mip was replayed for matching. XML/Lua/style/font activation and mount ordering remain UNKNOWN. |
| MEASURE-C2E-CLIP | No native menu viewport or scissor states. | Isolated control fixtures NOT RUN as instructed; generic clipping behavior is not inferred from the probe. |
| MEASURE-C4A-COMPOSITE | NOT RUN; no HUD or leader/HUD frame. | Native render-pass targets, HUD blending and final presentation. |
| C6a strategic view | NOT RUN; no load or strategic-view input. | All requested native SV geometry, resource, layer and camera measurements. |

Full numerical results, device identity and artifact hashes are in
[r3-a6-gpu-measurements.json](r3-a6-gpu-measurements.json). The original C2e
public-reference vectors remain unchanged. The fixture comparison found
64 point texels differing from that reference across 9 of the 16 blocks.
For `ffff0000e4e4e4e4`, the two intermediate point RGBA8 values were
`[170,175,170,255]` and `[85,80,85,255]`; the public reference has
`[170,170,170,255]` and `[85,85,85,255]`. Float results are retained as the
actual float32 values, not replaced by rounded byte values.

The float readback SHA256 is
`e726fbd2f4cbd51c41d44a080d03d2cce9ef3d5d8b0578ef27ca4e62f38c9a96`;
the UNORM readback SHA256 is
`7d6333c3c49a6cf3af2b2308e64829a41184c4054a95c9e546131443e9dc5914`.
These identify synthetic probe output, not game pixels or a native menu frame.

## A6 measurement addendum — proposed C2 family amendments

These are new, narrowly qualified proposals. Existing contract text, UNKNOWN
rules, acceptance regions, tolerances and vectors are unchanged. In particular,
C2-TEXTURE-15, C2-STYLE-14 and C2-SCALE-14 are not closed by the probe.

| Proposed rule | Provenance | Measured statement and scope |
|---|---|---|
| C2-TEXTURE-16 | MEASURED; capture id `r3-bc1-probe`, repeated fresh processes and `r3-probe_capture` | On the recorded GPU/driver/FL11_0 profile, the 16 exact eight-byte stimuli, a single mip, BC1_UNORM SRV, point sampling at `(x+0.5,y+0.5)/4`, and a 4x4 float target produce the point results in the attached vectors. Texture.Load independently produces the same point results. This is a bounded device observation, not portable BC1 arithmetic. |
| C2-TEXTURE-17 | MEASURED; capture id `r3-bc1-probe`, repeated fresh processes and `r3-probe_capture` | For those same inputs, MIN_MAG_MIP_LINEAR, CLAMP on U/V/W, MinLOD=MaxLOD=0 and SampleLevel 0 produce the attached float results at horizontal halfway coordinates and the Cartesian edge grid `[-0.125,0,1,1.125]`. The halfway mode uses `((x+0.5)/4+0.125,(y+0.5)/4)`. No mip-chain, anisotropic, wrap, sRGB or game-sampler behavior is claimed. |
| C2-TEXTURE-18 | MEASURED; capture id `r3-bc1-probe`, repeated fresh processes and `r3-probe_capture` | The same own probe, with blending disabled, all channels writable, one sample and an R8G8B8A8_UNORM RTV, produces the listed byte readbacks. It has no swapchain, game gamma/composite pass or Present. These results therefore do not establish the game's output rounding. |

[r3-a6-bc1-vectors.json](r3-a6-bc1-vectors.json) contains 48 new cases: 16
blocks times three sampling modes, each with both output formats. The unchanged
`contract_vectors.py` `validate_document` function accepts all 48 using these
three proposed rule IDs and the explicitly enumerated source-fixture identities.
The current vector schema permits `DATA` but has no `MEASURED` label; vectors
therefore classify the recorded readbacks as DATA while the proposed rules and
evidence retain MEASURED provenance. This is explicit schema validation of the
new document, not automatic discovery by the default suite and not execution
of an implementer's native decoder. Existing suites are checked separately.

## Capture and replay limits

RenderDoc 1.46 captured the own 4x4 probe (12,837-byte RDC) and one diagnostic
ordinary-game-menu frame. Neither is one of the three required M1 mods-menu
captures. The scale-1 wrapper child hook succeeded; no x86 fallback or retry was
needed. Native capture used the RenderDoc Python target-control API, not a hotkey.
Hook children and reference-all-resources were ON; validation and callstacks OFF.
The game overlay remained visible. No isolated clipping fixture was run.

The first own-probe replay extraction was incorrectly estimated to stay below
1 GiB. It grew to 5.54 GiB without a passing 6144-MiB admission gate and was
suspended at 21:54:26 UTC to stop further allocations. It had no top-level window
for ordinary closing. This is an execution error, not evidence against the
memory rule. At 22:04:44 UTC that PID was absent; the analyst did not terminate
or resume it, and the reason for its disappearance is unknown.

The extractor recursively followed `previousAction`/`nextAction` metadata links.
The revised extractor excludes those links, bounds traversal and buffer reads,
streams each action, and has cooperative cancellation, time and own-memory limits.
A corrected replay was admitted with 6820.77 MiB free commit and completed all 289
own-probe actions, two shaders and 32 textures; final private bytes 311,746,560,
working set 223,895,552. That is runtime validation on the small own probe only,
not evidence that native replay fits memory or that its generic extraction is
complete. The game was separately admitted with 6335.74 MiB free commit.

Three earlier qrenderdoc instances remain in Analytics startup modals that
Computer Use did not enumerate. Permission to terminate only owned instances
was requested under the brief's no-kill constraint; no termination permission
has been received. RenderDoc's existing UI settings were changed only to opt out
of analytics and automatic update checks, as explicitly requested. This is
separate from the game/launcher/ini safety audit.

The foreground Windows Security prompt belongs to the own `r3-bc1-rdc.exe`
probe; it is not attributed to C7d/CL11. Computer Use returned no targetable
window for it. No firewall permission was granted or cancelled and no game UI
input was sent. The ordinary menu continues rendering behind it. After 618 seconds of foreground waiting, the requested mods-menu route, load,
HUD/SV captures and ordinary menu exit remain blocked. The game is still running;
no post-exit audit or clean process shutdown is claimed. At the final live snapshot,
all 63 saves and the three game ini files, launcher, launcher ini, wrapper and
smoothing module match their before hashes. The only baseline save drift is the
pre-existing A5 autosave. No save was loaded or written by user input.
No process or window belonging to C7d/CL11 was controlled.

All 13 existing suites passed, with separate self-tests: c2 1840, 3d 303, sv 1068,
m4 191, c5c 200, c4l 222, c6h 141, c5e 112, c4o 347, c7c 277, c4q 152, c4s 141,
c6i 185; total 5179. These are schema/reference checks, with 58 bounded C6i
arithmetic cases; they are not native-renderer acceptance. The 48 new probe cases
also passed explicit validation through the unchanged validator. The own DDS
reader passed the 16 inherited BC1 vectors and seven focused synthetic checks.

## Ordered C3h handoff

1. Preserve existing public BC1 reference arithmetic and all P2 acceptance
   fixtures. Do not substitute the probe byte values as a universal decoder.
2. After the blocked foreground is cleared and a passing memory gate, obtain three settled native
   Full-HD scale-1 mods-menu captures and the client-area PrintWindow PNG.
   Confirm the game process and RenderDoc child hook, and measure its rectangle.
3. For every requested menu element, qualify the actual shader, vertices/UVs,
   constants, descriptors, samplers, blend/raster state and pass targets. Match
   captured resource mip hashes to independently decoded source candidates.
4. Close only the native-profile subrules supported by those captures. The
   unpatched scale-1 shaders do not prove the launcher's P2 smooth replacements.
5. Use the attached device probes to test decode/filter/output stages separately.
   Keep the native background format and final-output-path questions open until
   observed. Run the existing computational and renderer checks without relaxing
   tolerances, then perform native acceptance for the declared profile.

## C6a / C4u capture note

A5 run 6, read before this attempt, documents transient T128 followed by automatic
processing and the France diplomacy dialog. That is the authorized first stopping
state for a later run-3 continuation. Attempt a transient HUD capture, then capture
the un-dismissed France scene with its HUD ribbon. Back and diplomatic answers
are forbidden. Try the strategic-view hotkey only within the addendum's allowed
scope; if the dialog blocks it, record that fact and do not force the transition.
This run supplies no new native HUD/SV GPU evidence and no idle-turn claim.
