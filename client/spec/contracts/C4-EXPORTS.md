# C4-EXPORTS — C4e in-game constants

ANALYST contract for the examined installed executable. These are native
environment exports, available before the unchanged context Lua runs. They
are not gamecore values inferred from a similarly named enum. Source hashes
and area identities are in `../c4e-provenance.md` and `../c4e-source-index.json`.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-EXPORTS-01 | BINARY | UI-C4E-CONSTANTS | Extend MouseEvents with PointerUpdate=581, PointerDown=582 and PointerUp=583. These are integer-valued Lua numbers in the native enum table. Preserve the existing mouse-message constants; do not confuse these values with Mouse callback-slot indices. The same registration also exports MouseFirst=512, MouseLast=526, XButtonDown=523, XButtonUp=524 and XButtonDoubleClick=525. |
| C4-EXPORTS-02 | CORPUS | mods/(1) Community Patch/Core Files/Overrides/InGame.lua:195-197,1325-1349; C4-LOAD-03–06 | The nil table key at line 197 is MouseEvents.PointerUp. Its table entry uses the same interface-mode handler table as LButtonUp and RButtonUp immediately above. Supplying that export permits this statement to finish; it does not itself execute an addin. Later unchanged Lua enumerates InGameUIAddin, resolves each evaluated path and synchronously loads its context. The declared owner profile contains 22 entrypoints; current Activated=0 is a different database snapshot, not a reason to fabricate query results. |
| C4-EXPORTS-03 | BINARY | UI-C4E-CONSTANTS | Export YieldDisplayTypes with USER_ALL_ON=0, USER_ALL_OFF=1, USER_ALL_RESOURCE_ON=2, USER_ALL_RESOURCE_OFF=3, EMPIRE=4, CITY_OWNED=5, CITY_WORKED=6, CITY_PURCHASABLE=7 and AREA=8. Provide the table before YieldIconManager's local YDT capture, CityView initialization and PlotHelpManager initialization. No event or yield operation is emitted merely by reading it. |
| C4-EXPORTS-04 | BINARY | UI-C4E-CONSTANTS | The initial native InfoCornerID contribution is None=0, Tech=1, Units=2, Cities=3, Diplo=4. It is a Lua table. Native registration does not supply Resources or GP in this contribution. Preserve the Lua writes which extend it; do not make it an immutable enum proxy. |
| C4-EXPORTS-05 | CORPUS | game/Assets/UI/InGame/InfoCorner.lua:4-14,19-47 | If Resources is absent, this source counts the existing InfoCornerID entries, assigns Resources to that count and GP to count+1. With exactly the five native entries, the results are Resources=5 and GP=6. If Resources already exists, the source uses the existing GP. This is source execution, not an unconditional native Resources/GP default. |
| C4-EXPORTS-06 | CORPUS | game/Assets/UI/CommonBehaviors.lua:78; mods/(3a) VP - EUI Compatibility Files/LUA/SocialPolicyPopup.lua:78; C2-INPUT-01; C4-CONTROL-16 | The selected CommonBehaviors calls Mouse.eLclick (lowercase c), while the examined native contribution spells eLClick. These bytes differ. The reached button binding accepts the resulting explicit nil as slot zero under C4-CONTROL-16. Repair that native coercion; do not add a case-insensitive enum table or lowercase alias. |
| C4-EXPORTS-07 | UNKNOWN | MEASURE-C4E-SOURCE-ERRORS | Record the original session's selected CommonBehaviors hash and any earlier enum mutation when qualifying the owner profile. C4-CONTROL-16 closes the nil-slot adapter behavior; this remaining trace is not a reason to keep rejecting that valid bounded call. Cross-generation enum table identity and arbitrary unknown spellings in other APIs remain unresolved. |

Vectors cover the native contributions and conditional Lua extension, not
successful execution of all 22 addins or native touch-input dispatch.
