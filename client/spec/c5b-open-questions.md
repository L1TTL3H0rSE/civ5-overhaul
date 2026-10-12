# C5b implementation boundaries

IMPLEMENTER 14a; this file records integration gaps, not new native contracts.
The pinned CL6 bundle and unchanged C4i source profile remain authoritative.

| ID | M3 path and inherited boundary | Required qualification |
|---|---|---|
| C5B-HOOKS | NotificationPanel initialization reaches `GameEvents`: C4-SIGNALS-13 / C5-EVENT-08 require a synchronous hook bridge. CL6 does not publish an attached-client hook API. | An engine-owned hook connection, preserving return aggregation and teardown. Queued replay or ignoring registration is not equivalent. |
| C5B-UNIT-ART | UnitPanel reaches the owner-specific portrait/flag route; C4-STATE-09 only qualifies the no-owner fallback. | Owner override selection contract and an actual loaded provider. Do not mark absent overrides as an empty registry. |
| C5B-REMOTE-WAIT | ActionInfoPanel reaches `UI.WaitingForRemotePlayers`; C4-SESSION-03/10 leave its producer unresolved. | A qualified session state provider. Single-player PreGame alone is not the contracted answer. |
| C5B-HUD-NUMBERS | TopPanel reaches `Locale.ToNumber` with `#,##0`; C4i/CL6 leave that installed-language transform unavailable. | Qualified number grammar and implementation; the independent core HUD values cannot fill the control directly. |
| C5B-CALLBACKS | C5c resolves blocker argument semantics and separate event channels, but C5-EVENT-09 / Q-C5C-EVENT retain cross-buffer timing, selection coordinates, AI progress and dirty mapping gaps. | Implement only established mappings, retain raw order and unresolved records, and keep own delivery boundaries distinct from original-client conformance. |
| C5B-POPUP | C5c resolves ordinary native Type bookkeeping and CvPopupInfo fields; extended Choice/text fields and reentrant context-queue changes remain UNKNOWN. | Bounded ordinary conversion/queue checks; no invented extended payload or implicit gameplay answer. |
| C5B-REFERENCE | The real-game reference is NOT RUN (elevated Steam; original game launch prohibited). | Separate authorized Astra reference. Client/standalone parity cannot establish original-client visual or scheduling parity. |

All measured runs and remaining action/phase coverage are retained in
`stand/evidence/c5b-m3.json`; schema-vector validation is separate from runtime
execution. No existing contract or expected vector is changed by C5b.
