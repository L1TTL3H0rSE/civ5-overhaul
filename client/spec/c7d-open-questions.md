# C7d implementation gaps and qualification

Implementer under 14a. No analysis artifacts, original executable or Firaxis
binaries were opened or inspected. This task uses the supplied contracts and
CL10 public ABI only. Original game and Computer Use were not launched.

- **Q-C7C-FILELIST:** native zero-based keys conflict with the original menus'
  `ipairs`. The explicitly named private-dense-v1 profile presents only our
  private published checkpoints, using dense keys for those unchanged menus.
  This is a private-format adaptation, not original file-list conformance.
- **Original pixels:** no original-game capture is authorized. Inspection of
  our P2 frames can identify missing art/controls, but cannot certify pixel parity.
  The selected cold LoadMenu visibly has empty circular icons and one green
  rectangle. Its raw `TXT_KEY_ERA_0/1` captions come from the supplied immutable
  CL2 `Eras.Description` rows; no DATA/pin or localization replacement was made.
- **M3 / M4 rounds:** C5f's first leader-callback refusal remains authoritative.
  Completed-round autosave triggering and ten played rounds are NOT RUN in C7d.
- **Cloud:** private local storage has no Steam backend; cloud writes refuse
  visibly, and cannot become successful local writes.
- **C2-EDIT-15/23:** the private own-window adapter sends `(nil,nil,bEnter)` to
  the unchanged SaveMenu callback, whose first two parameters are unused.
  Original native keyboard payload and supplementary UTF-16 input are NOT RUN.
  Non-ASCII name entry and case folding are also NOT RUN on frozen CL10.
- **LoadScreen setters:** the unchanged source requests three
  `PreGame.SetGameOption` calls. The private adapter sends these exact false
  writes through the installed native `Game.SetOption` binding and requires
  native readback. Full LoadScreen runtime results are reported separately
  from isolated persistence diagnostics; no successful no-op is valid.
- **Quickload route:** the C7d acceptance driver reloads the persisted QuickSave
  row through the original LoadMenu. The separate global quickload hotkey is
  NOT RUN; its provider alone is not runtime acceptance.
- **Journal observability:** CL9 documents an explicit 25-file set, but its
  public header lists only present hash-bound journals. Earlier T128 diagnostic
  runs had `city_damage.jsonl` and `selection.jsonl`; final M4 sessions exclude
  the inherited mutating bridge probe. Each checkpoint carries its actual
  native header inventory. C7d records every present output
  journal and compares exact bytes, including diagnostic differences, but does
  not claim an independently enumerated 25-name absence audit.
- **Path races:** ordinary path/reparse/device checks and native CL9 validation
  are implemented. Concurrent adversarial ancestor replacement is NOT RUN.
- **Refusal coverage:** busy/pending save guards and incompatible/corrupt-load
  validation are implemented, but these runtime fault cases are NOT RUN at this
  idle checkpoint. C5f's pending leader boundary is never altered to force them.
- **Inherited SV lifecycle:** ordinary M2 remains a separate required 119/125
  gate. The explicit strategic transition reaches the existing unknown
  `GameViewTypes` and native resource-hit services (contexts 0/3, already named
  in C4m/C4o), leaving the extended T128 SV ledger at 117/125. C7d retains those
  errors and never supplies guessed enum values or a false hit result.

Runtime results and remaining implementation gaps are recorded in
`stand/evidence/c7d-saveload.json` and the task status.
