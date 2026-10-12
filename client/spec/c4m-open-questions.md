# C4m implementation boundaries

IMPLEMENTER under 14a. This file records implementation dependencies; it does
not amend analyst contracts. Runtime outcomes and hashes are in
`stand/evidence/c4m-m2.json`.

- The ten C4l-uncovered context IDs remain **7, 28, 67, 71, 77, 78, 95, 103,
  104, 118**. Resolving a recorded cause does not certify later calls.
- **C5B-HUD-NUMBERS / 103:** C2-LOCALE-06 leaves general ToNumber unresolved;
  C2-LOCALE-12/13 qualify percent formatting only. C4-UNICODE-07 specifies
  forwarding the actual number and pattern to a qualified localization
  provider, without defining that provider's formatting grammar. C4l explicitly
  retains `#,##0`, `#,##0.00`, and `#,###,###,###` as unresolved. A generic
  grouping parser cannot supply TopPanel values under these contracts.
  The selected controls are standalone `TextButton`s: current control rectangles
  are zero-sized while glyph submissions are nonzero. C2-LAYOUT's explicit
  scope does not include this standalone type; C4-TEXTBUTTON-06 retains exact
  bounds as UNKNOWN. TopPanel's stack resize at Lua lines 932-937 is also after
  the failed numeric update. Formatting alone is therefore not claimed to
  settle the overlap; no guessed TextButton autosize rule was added.
- **C6h / 7, and later 2/6 calls:** analytic loaded XY, orientation, height
  arithmetic and supplied-matrix projection are bounded. Loaded composed
  terrain samples and the world/artwork calibration are unavailable. Null Z
  is not a valid GridToWorld return. Neither a source-piece sample nor a
  gameplay hill/water flag supplies the composed terrain height. The owner
  map has no X or Y wrap.
  Four constructor/reset/startup camera vectors remain NOT RUN: emitting
  their documented constants did not exercise a connected camera lifecycle.
  The earlier provisional PASS counts for those four are withdrawn. Supplied
  matrix projection now exercises the real WorldAnchor setter and UI layout.
- **GameEvents / 16, 30:** C4l defines the UI adapter, but the pinned CL6 ABI
  does not expose the synchronous ICvEngineScriptSystem1 hook/test/accumulator
  connection. A separate client namespace or queued callback replay cannot
  claim that engine integration. CL7/CL8 bundles are outside this pinned run.
  The now-reached dropdown callback separately passes `false` to
  `Button:SetText` at selected NotificationPanel.lua:1814
  (`not t and v.text:sub(1,3)`). C4-RICHTEXT-08 retains checked string
  conversion; C4-HANDLES-17 qualifies missing/nil on TextControl:SetString,
  not this boolean Button call. Its conversion remains a named dependency.
- **UnitPanel / 19:** C5b's real owner/type-83 no-era lookup reaches a later
  `Button.SetColor` call. C4-CONTROL-07 does not qualify this concrete override;
  C4l's BoxButton mapping does not authorize an ordinary Button receiver.
- **MPList / 20:** BoxButton callbacks now execute, then selected CP Lua line
  219 calls the initialized `Name` label's `SetColorByName("White")`.
  C2-OPTIONS-menu-17/18 qualifies the two named ColorSet palettes
  `Green_Chat`/`Magenta_Chat`; C2-STYLE-01 supplies a `White` color, but does
  not specify how this method resolves a color rather than a ColorSet or
  handles the later `COLOR_NEGATIVE_TEXT` database name. That dispatch and
  palette-layer behavior remain unqualified; no fallback was invented.
- **TechTree / 37:** the type-0 no-era case is implemented by C5b. Later
  era-enabled unit-art selection remains outside C4-UNITICONS-01..04.
- **MiniMapPanel / 14:** the real renderer predicate now succeeds; ordinary
  initialization next stops at `Locale.GetHotKeyDescription` (selected CP Lua,
  line 652). C2-LOCALE does not qualify this transform. Legend population is
  source-owned and can only be claimed when its actual callback/render path
  executes. A legend for a different overlay cannot certify the normal map.
  The explicit `OnOverlaySelected(7)` capture executes 27 unit-combat rows,
  but only the title, Recon and a clipped fragment of Archery intersect the
  viewport. The measured `LegendStack` is 200x537; its anonymous parent Stack
  remains 200x24, so `LegendFrame:DoAutoSize()` produces 260x137 at y=962
  logical units. C4-AUTOSIZE-02 uses the current direct-child size, and rule
  04 excludes recursive autosize feedback. Parent invalidation/recalculation
  and this offset-bearing nested Stack path need a contract; no extra Lua
  CalculateSize call or arbitrary legend position was injected.
- **Strategic transition / 0 and 3:** the diagnostic SV and legend captures
  complete 104/125 contexts, compared with ordinary M2's 106/125. The real
  transition reaches `InGame.lua:1307` and the unavailable `GameViewTypes`
  table (entries remain C2-CONSTANT in `ui-unknown-api-001.md`). PlotHelpManager
  also reaches the unavailable native strategic resource-hit predicate under
  C6-INPUT-02 / C4-RENDERAPI-05. No renderer-mode constants or false hit result
  were substituted. These callback failures stay in the capture ledger.
- **76 and 110:** hidden DeferLoad children retain the source-owned ordinary
  NOT RUN disposition. Increasing the ordinary ledger by forcing Replay or
  fabricating a touch session would violate C4-LIFECYCLE.
- **Tutorial / 35:** the complete include pass reaches
  `game/Assets/Tutorial/lua/TutorialEngine.lua:543`, `Game.GetTutorialLevel()`.
  The actual `c4m-includes` run terminated with exit 78 at
  `engine.GetTutorialLevel []`. The exact no-argument call on this pinned CL6
  hash is contained before forwarding, with an explicit dependency error.
  A cached menu option is not evidence for the loaded engine service.

No native pixels, loaded 3D camera, or full original-client compatibility is
implied by bounded behavior-vector or repeatability results.
