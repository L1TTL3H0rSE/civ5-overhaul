# C6-CAMERA — C6c addendum, computational family

ANALYST under decision 14a. A declared test camera and a restored native
camera are different qualifications. All supplied calibration points must
refer to the same coordinate space, map orientation, wrap image and phase.
See [contract](../c6c-contract.md), [provenance](../c6c-provenance.md) and
[identities](../c6c-source-profile.json).

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-CAMERA-01 | DATA | repository/stand/evidence/c6b-strategic-view.json; c6b-open-questions.md | C6b declared pan=(14669,16448), zoom=1 and renderer viewport=(3834,2120), HD=true. For W=166,H=118 this places the artwork center of grid (65,33) at screen (1917,1060). Retain this named diagnostic camera for comparison with C6b. It is a caller declaration, not a saved/native camera observation. C6c's terrain test additionally declares phaseU=0, normal overlay and grid off. |
| C6-CAMERA-02 | BINARY | UI-C6C-MAPSHADER; UI-C6-SCREEN-MAP; UI-C6-HEX-CENTER | At supplied positive z, artwork to renderer screen is S=V/2+z*(A-P); inverse A=P+(S-V/2)/z. Use the global even/odd row lattice C6-HEX-02 and apply X copy translation before projection. These transforms are orthographic and invertible; UI scale is not multiplied into them. Their use does not identify the physical/DPI/content-viewport bridge or native picking polygon. |
| C6-CAMERA-03 | BINARY | UI-C6C-WRAP | With L=222*W>0, the examined X-wrap camera helper repeatedly adds L while panX<0 and subtracts L while panX>L. Its range is closed [0,L]: panX=L stays L, positive exact multiples reduce to L, negative exact multiples reduce to 0. Y and zoom are preserved. Rendering also visits adjacent strips, so normalization is not a pan clamp or a distinct core plot. |
| C6-CAMERA-04 | BINARY | UI-C6C-WORLD-CALIBRATION | Native strategic startup derives componentwise artwork-to-world scale from two paired calibration results: scale=(world0-world1)/(art0-art1), offset=world0-scale*art0. It stores these coefficients separately from pan/zoom. For nonzero scale, world=scale*art+offset and art=(world-offset)/scale. This is a conditional bridge: supplied paired samples make it computable; this pass does not establish their loaded P2 numerical world values, view-dependent cube basis or world-anchor elevation. |
| C6-CAMERA-05 | CORPUS | CP CameraView.lua:129-151; base LoadScreen.lua:132-168; candidate LoadScreen alternatives; CP InGame.lua:444 | CP CameraView calibrates its own UI culling conversion through GridToWorld(0,0),(1,0),(0,1), rounds row first and applies odd-row X offset. Its 29x19 strategic preload rectangle remains a UI set, not projection or visibility. The inspected load-screen completion callbacks do not contain an unconditional LookAt; CP InGame's active LookAt here belongs to leaving a city. These facts do not establish which unit/capital/save position the native loader chooses. |
| C6-CAMERA-06 | UNKNOWN | A6-C6C-BASE; A6-C6C-CAMERA | Resolve native camera on save completion, first human-active T129 frame and first strategic frame, including selected entity/capital identity, pan/zoom/phase, basis and physical viewport. Distinguish a saved camera from selection/capital recentering with a toggle/re-entry observation. No capital-on-load rule is asserted. |
| C6-CAMERA-07 | UNKNOWN | A6-C6C-CAMERA | C6-HEX-07's startup bounds remain valid configured bounds, not measured wheel limits. Capture one positive and negative wheel step, limits, pan, resize, and re-entry at known points; identify cursor anchoring and any recenter/clamp. City camera Defines 500/700/800 and offset 20 are not strategic zoom defaults. |
| C6-CAMERA-08 | CORPUS | CP CameraView.lua:129-151 | Given GridToWorld samples B00=(a,b), B10=(c,b), B01=(d,e), with c!=a and e!=b, CP UI culling converts world (u,v) to row r=floor((v-b)/(e-b)+.5), then column floor((u-a-(r mod 2)*(d-a))/(c-a)+.5). This function returns raw unwrapped/unclamped grid coordinates. Negative rows use Lua modulo; this rounding function is not the native six-edge hit test. Samples in vectors are synthetic calibration inputs. |

Computational groups: `declared` (01), `projection` (02), `wrap` (03),
`calibration` (04), `cp-grid` (08), ten vectors each. Declared-profile cases show several
plot centers relative to the same camera; they are not ten native loads.
The calibration group intentionally supplies different nonzero coefficients:
none is presented as the P2 world basis.

## C6e addendum

[C6-PICK](C6-PICK.md) uses this family's declared pan/zoom/viewport
and closed-interval wrapped pan. C6e resolves the geometric inverse and
candidate/tie order, not the restored native camera or texture phase.
A diagnostic camera must remain labelled diagnostic, including for clicks.
The existing A6-C6C-BASE/CAMERA request is shared by C6e; no second camera
capture session is requested.

## C4l addendum — strategic WorldAnchor composition

[C4-WORLDHUD-04/05](c4l-world.md) follows the native GridToWorld/HexToWorld
and anchor consumers. With supplied rule-04 calibration, the strategic anchor
uses world XY, ignores Z for screen position, projects the supplied wrap
images and rounds ordinary UI coordinates with halves away from zero.
A grid-derived anchor plus a pure Z offset can therefore use the existing
artwork projection as a composed result. The observable native world tuple,
loaded basis/terrain height and restored camera remain qualified inputs;
C4l does not replace them with an assumed identity transform.
