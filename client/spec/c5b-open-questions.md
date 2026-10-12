# C5b implementation boundaries

IMPLEMENTER 14a; this file records integration gaps, not new native contracts.
The pinned CL6 bundle and unchanged C4i source profile remain authoritative.

| ID | M3 path and inherited boundary | Required qualification |
|---|---|---|
| C5B-HOOKS | NotificationPanel initialization reaches `GameEvents`: C4-SIGNALS-13 / C5-EVENT-08 require a synchronous hook bridge. CL6 does not publish an attached-client hook API. | An engine-owned hook connection, preserving return aggregation and teardown. Queued replay or ignoring registration is not equivalent. |
| C5B-UNIT-ART | The bounded no-era route is now implemented from C4l, using live owner identity and the loaded art rows. Real original consumers returned warrior `(3,UNIT_ATLAS_1)` and settler `(0,UNIT_ATLAS_1)` for player 0, whose native civilization was 14/Rome; `_MED` settler lookup fell back to base. | Era variation, invalid owners and missing final fallback remain NOT RUN. No empty override registry or assumed owner civilization is used. The next UnitPanel failure is C5B-UNIT-COLOR. |
| C5B-REMOTE-WAIT | C4l now qualifies reset/wait/kick state. The client explicitly creates its local SP session with one participant bound to the actual human player; reset clears waiting and 64 kick flags. InGame and ActionInfoPanel complete in the fresh L128 lifecycle. | This is the new client's actual SP session, not an inference from AI/PreGame slot count or an original network-history capture. MP/hotseat, remote membership and kick transitions remain NOT RUN. |
| C5B-HUD-NUMBERS | TopPanel reaches `Locale.ToNumber` with `#,##0`; C4i/CL6 leave that installed-language transform unavailable. | Qualified number grammar and implementation; the independent core HUD values cannot fill the control directly. |
| C5B-CALLBACKS | C5c resolves blocker argument semantics and separate event channels, but C5-EVENT-09 / Q-C5C-EVENT retain cross-buffer timing, selection coordinates, AI progress and dirty mapping gaps. | Implement only established mappings, retain raw order and unresolved records, and keep own delivery boundaries distinct from original-client conformance. |
| C5B-POPUP | C5c resolves ordinary native Type bookkeeping and CvPopupInfo fields; extended Choice/text fields and reentrant context-queue changes remain UNKNOWN. C5b changes only UIManager context replacement; native Type bookkeeping/acknowledgements are still unimplemented. | Connect the bounded ordinary conversion/queue to qualified native delivery; no invented extended payload or implicit gameplay answer. |
| C5B-REFERENCE | The real-game reference is NOT RUN (elevated Steam; original game launch prohibited). | Separate authorized Astra reference. Client/standalone parity cannot establish original-client visual or scheduling parity. |
| C5B-PENDING-SNAPSHOT | Both final UI prefixes agree byte-for-byte with each other. At the common T128 pending boundary their observation matches CL5, but the snapshot differs at `volatile.state_hash_players`: client `1f2288e10c769211`, reference `12e2f2aab57b597d`. | Engine-owned explanation of this hash difference and its scope. Its placement under volatile does not establish harmlessness; no snapshot-normalization rule or parity PASS is introduced. |
| C5B-RESUME-UI | C4i's synchronous resume is a diagnostic probe with recorded direct answers. It does not establish original-UI resume. CL6 interactive pending decisions retain idle-only guards on ordinary attached Lua/CL4 operations. | A committed engine/client connection for the original diplomacy popup and its explicit source-owned answer on the opening thread. `--m3` stops at the pending decision; it does not import the probe answer policy. |
| C5B-CITY-SELECT | Winning CityView:2826 calls `UI.DoSelectCityAtPlot(city:Plot())` after a choose-production popup. The published CL4/CL5 contract retains this complete variant as G02 / MAP-105 ABI_gap. | Qualify its production/selection effects through the shared boundary. A direct city setter cannot silently replace the original entry point. |
| C5B-AI-PROGRESS | CL5 interactive continuation returns at a decision/completion and exposes no attached-client progress callback. Global/native event scheduling remains G12. | A qualified producer/delivery opportunity for original turn-processing UI during native execution, retaining privacy and the opening thread. No fabricated start/progress events. |
| C5B-UNIT-COLOR | After the real owner-art lookup, original UnitPanel.lua:450 reaches `Button:SetColor`. C4-CONTROL-07 qualifies the reached Image/ColorBox paths and a plain Container no-op; C4-CONTROL-14 keeps other receiver overrides UNKNOWN. | Qualify the actual Button override, texture/state tint and original consumer result. A blanket Image drawable or no-op would hide this new failure. |
| C5B-ACTUAL-CONTROLS | The own-window posted-input self-test invokes one retained Lua button callback. The five canonical original gameplay controls are all NOT RUN because the strict loader never reaches R129. | Execute their actual selection/cycle, notification, production and end-turn routes after the pending-Lua and synchronous-hook dependencies are supplied. The driver refuses absent, hidden, disabled, ambiguous or occluded controls rather than invoking handlers directly. |
| C5B-FRAME-COVERAGE | L128 diagnostic frames show unfilled/overlapping TopPanel defaults and absent world content. Requested R129, per-human-action and H130 frames cannot be captured from the blocked client. | Keep these phase frames NOT RUN; L128 previews and stable M1 raster hashes are not M3 visual acceptance. |

C4l was consumed only through committed `client/spec` files: initial DATA at
`65189f88a9ce500c61dad3f3d2fa4a33aa0cd2b7`, the SP/unit-icon families at
`6b8e93c169265671fd24e0baf3c8d900dac7f9ad`, and the final handoff at
`5727e773eb0345928ec7400708f7a6f2e20ae409`. No analyst work/analysis artifacts
were read. Fresh L128 execution preserved all 93 old complete contexts and
added IDs 0 and 15, reaching 95/125; the owner-icon improvement exposes the
new Button color boundary rather than completing UnitPanel.

The command adapter currently admits exact offered `human_active` envelopes.
Pending diplomacy observations are copied safely, but original popup/answer
providers and continuation resumption are not connected. The loader stops
even for its recognized recorded dialog rather than importing the standalone
probe's direct-answer policy. This is a bounded implementation, not full
M3 command-map or C5c family acceptance.

All measured runs and remaining action/phase coverage are retained in
`stand/evidence/c5b-m3.json`; schema-vector validation is separate from runtime
execution. No existing contract or expected vector is changed by C5b.
