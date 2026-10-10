# C3d: rendering questions for the analyst

IMPLEMENTER 14a, 10 October 2026. These are questions, not amended contracts
or replacement vector expectations. No analyst artifacts or Firaxis binaries
were read. A4b screenshots are read-only measurement inputs. P2 is 3834x2120,
scale 2, logical 1917x1060. A4c rectangles and tolerances are unchanged.

The launch baseline reproduces A4c byte for byte: own PNG SHA256
`fda8f35d9b92d8f4da935186539bda9528dd94c2b2f49d5366d6e40b629dc6e7`;
577881 pixels over 2, RGB RMSE 24.27444132191567. Baseline vectors are
387 PASS / 3 unchanged C2-GAMECORE-exposure FAIL. The current owner DATA
snapshot drifted; the vector loader uses local copies of the original
hash-identified C3c DATA snapshots, without editing vectors or source inputs.

The own draw dump now records incoming/child clips, actual image/nine-slice
source and destination rectangles, reconstructed texture extents, and text
origin/size/baseline. These describe our renderer, not the native renderer.
Raw dumps/PNGs stay ignored under `host/work/astra/20261010-c3d/`.

## A4c-06: six labels, -24 physical pixels

**Disposition: OPEN; no geometry correction justified by the current rules.**

C2-LAYOUT-04/07 and C2-STACK-01/04/05 calculate grid
`[717,310,484,504]` and MainStack `[799,364,320,270]` at P2. At the default
1920x1080 logical viewport, the published stack is `[800,374,320,270]`;
the P2 screen change explains -1 x / -10 y logical units, exactly as our tree
reports. Six 320x45 buttons advance 45 with zero padding. C2-TEXT-01/02
gives TwCenMT22 baseline/height 15, from ascent 19 minus ascadj 4.
The own renderer centers this 15-high text within each 45-high button.

The reference ink boxes are nevertheless 24 physical pixels lower for all
six labels. Their x, width and height match. Changing the stack offset by
12 logical units would contradict the published landmark instead of
implementing its rule. Changing font baseline alone also cannot explain
Exit's different -8 displacement with the same font.

**Analyst request:** reconcile the calculated landmark with the actual
post-activation MainMenu source and final control rectangles. Specify the
GridButton caption parent/anchor/vertical-centering rule, its initialization
and size replacement, and any relevant padding or setter. Supply independent
geometry vectors for both the six-button stack and Exit at P2 and the default
viewport. If the existing landmark/vector is wrong, revise it in the analyst
track; this implementer has not changed any expected value.

Validation: the A4c-06 rebuild, all 390 vectors, three stable frames and fixed
45-region comparison are retained in `a4c-06/`; numeric before/after results
are published in the C3d evidence and progress report. This is an investigation
commit, not a closed pixel discrepancy.

## A4c-07: Exit label, -8 physical pixels

**Disposition: OPEN; bottom anchoring matches the supplied rule.**

Exit is a direct grid child, outside MainStack. Its anchor is `C,B`, inside,
offset `(0,60)`, size 320x45. C2-LAYOUT-04 gives
`y = 310 + 504 - 45 - 60 = 709`; the default-profile landmark is 719.
The draw observation has text origin `(942,724)`, size 35x15, baseline 15,
TextOffset `(0,0)` and the same TwCenMT22 Shadow as the six stack labels.
The measured ink bbox is `[1887,1451,64,27]`, versus reference
`[1887,1459,64,27]`. A separate +4 logical adjustment would be pixel tuning.

**Analyst request:** provide Exit's native final parent/rect and caption
anchor/metrics alongside A4c-06. Is a final source/layout difference affecting
the whole button, its caption, or its ancestor? Its separator is also eight
physical pixels high relative to the reference, so a text-only baseline
change is not established. Keep the independent bottom-anchor case in the
revised geometry vectors. No global menu translation or per-control offset
was introduced. Rebuild, 390 vectors and three-frame comparison: `a4c-07/`.
