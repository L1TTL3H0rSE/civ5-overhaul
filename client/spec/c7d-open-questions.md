# C7d remaining qualification limits

Implementer under 14a, frozen CL10. Run 4 receipts and exact acceptance results
are in `stand/evidence/c7d-saveload.json`. No analysis artifacts, Firaxis binaries,
original game, Computer Use or direct script-to-core calls were used.

- **M3 and M4 rounds:** C5f still stops at the first pending leader callback
  (`InfoTooltipInclude.lua:4482`, `GetOpinionTable`). No M4 turn is played.
  Private M4-P1 interval 2 / retention 20 remains wired; its completed-round
  trigger and ten played rounds are NOT RUN.
- **Q-C7C-FILELIST:** the explicit private-dense-v1 adapter presents our private
  v2 publications to the unchanged menus using dense keys. Original native
  zero-based enumeration versus source `ipairs` remains UNKNOWN. This is no
  claim of original save-file or directory enumeration conformance.
- **Equality scope:** exact observation, native UI state, game HUD values and
  every present hash-bound native journal are compared. Raw `CurrentTime`
  control changes and excluded CL9 `calls.jsonl` differences remain in the
  receipts. Quick reload also records an empty `commands.jsonl` before versus
  an absent file after; command ledgers are explicitly outside CL9 restored
  gameplay journals. No state normalization or new tolerance was introduced. The public
  header does not enumerate absent journals; an independent 25-name absence
  audit remains unqualified.
- **Original pixels:** own P2 screenshots and 1917x1060 previews do not establish
  pixel parity with the original game. The original game was not captured.
  Direct inspection found empty portrait/setup icons, a green setup square,
  cold LoadMenu `TXT_KEY_ERA_1` / `TXT_KEY_ERA_0` captions, and SaveMenu's
  selected-save detail saying `0 Turns` while its native header is T128.
  The completed-reload frame has a black minimap and uses the diagnostic
  strategic camera; native camera restoration is not qualified. Menu map art
  is decorative, not a checkpoint map preview. These visual gaps remain open;
  installed DATA and pins are unchanged.
- **Quickload route:** acceptance uses the original GameMenu QuickSave button
  and original LoadMenu QuickSave row. The separate global quickload hotkey is
  NOT RUN.
- **Input:** the bounded own-window edit adapter passes `(nil,nil,bEnter)` to
  the original SaveMenu callback. Original native keyboard payload,
  supplementary UTF-16 and non-ASCII name/case handling are NOT RUN on CL10.
  The Continue mouse fix is covered by a shared-input regression self-check
  and the unchanged 707-vector baseline; full original input parity is not
  inferred from this bounded route.
- **Refusal coverage:** idle cancelled/failed overwrite and private deletion are
  distinct from busy/pending save refusal, incompatible/corrupt reload and
  adversarial ancestor replacement. Those additional runtime cases are NOT RUN.
  Ordinary containment/reparse/device guards are retained.
- **Cloud:** the private service has no Steam backend. Cloud writes refuse;
  there is no successful local fallback disguised as a cloud save.
- **Resource floor:** compiler/linker uses 6144 MiB, native process start uses
  4096 MiB, and an already running C7d client uses 1024 MiB. The low-memory
  normal-unwind branch below 1024 MiB has not been triggered in run 4.
- **Inherited UI gaps:** ordinary M2 119/125 remains separate from strategic
  view lifecycle qualification. Missing GameViewTypes/resource-hit services
  are not replaced with guessed enums or successful stubs.

The owner-folder proof is a separate metadata-only before/after directory
comparison. It is not an OS-wide file-access audit and opens no owner save
contents. All client persistence paths remain under the private E: root.
