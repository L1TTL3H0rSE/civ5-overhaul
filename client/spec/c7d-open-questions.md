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
- **M3 / M4 rounds:** C5f's first leader-callback refusal remains authoritative.
  Completed-round autosave triggering and ten played rounds are NOT RUN in C7d.
- **Cloud:** private local storage has no Steam backend; cloud writes refuse
  visibly, and cannot become successful local writes.

Runtime results and remaining implementation gaps are recorded in
`stand/evidence/c7d-saveload.json` and the task status.
