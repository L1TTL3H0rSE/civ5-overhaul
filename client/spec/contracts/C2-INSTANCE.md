# C2-INSTANCE — templates, output tables and ownership

`ButtonData`, `ScrollPanelData`, `StackData` and `InstanceData` in the C3
diagnostics are **PullDown XML sections**, not four missing Lua classes or
four tables that the executable supplies globally. The caller-created Lua
output table is a separate object populated by BuildInstance/BuildEntry.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-INSTANCE-01 | CORPUS | `game-ui:Styles.xml:1197-1234`; `game-ui:InstanceManager.lua:19-49,83-103`; `game-dlc:UI_4K/Fonts/OptionsMenu.lua:1422-1430` | GenericPullDown contains ButtonData, GridData, ScrollPanelData, StackData and named InstanceData. OptionsMenu creates a fresh local table, calls BuildEntry(`InstanceOne`,table), then uses table.Button. InstanceManager likewise allocates a table before BuildInstance/BuildInstanceForControl. None of these data-section tag names is an independent generic visual node. |
| C2-INSTANCE-02 | BINARY | UI-INSTANCE-TEMPLATE-REGISTRY | A context's XML Instance Name registers a deferred template using its first child element as root. Template declaration does not allocate a visible row. ContextPtr:BuildInstance resolves the named template in that receiving context's registry; BuildInstanceForControl uses the same receiving registry even when attaching elsewhere. Matching uses the exact name, not a lowercase file lookup or an ancestor's template registry. |
| C2-INSTANCE-03 | BINARY | UI-INSTANCE-CREATE | BuildInstance(name,out) constructs a fresh root/subtree, attaches it to the receiving context, fills the supplied output table, initializes the created subtree, and returns one control-handle table for the root. On success, immediately following Lua can use its named controls. Each successful call creates different control identities. It does not reuse the previous row merely because template names match. |
| C2-INSTANCE-04 | BINARY | UI-INSTANCE-PARENT | BuildInstanceForControl(name,out,parent) attaches the fresh root under the supplied parent. The receiving context remains its context for template/style/font/environment ownership. It returns one root handle. Geometry, clipping and child enumeration follow the actual parent. Parent ownership does not transfer the caller's Lua output table into Controls. The native implementation has a null-parent fallback to the context; malformed Lua parent arguments are not generalized here. |
| C2-INSTANCE-05 | BINARY | UI-INSTANCE-OUTPUT | Fill the existing output table with handles keyed by nonempty XML ID, walking the created subtree in child order. Preserve unrelated caller fields; do not replace the table or populate it with string IDs. Named root and named descendants are included; anonymous nodes get no invented key. Instance population uses the instance-output path rather than registering all those repeated IDs into the context's ordinary lookup index. Duplicate IDs within one produced table retain rule 11's boundary. |
| C2-INSTANCE-06 | BINARY | UI-INSTANCE-ENTRY | PullDown:BuildEntry(name,out) resolves the PullDown's local InstanceData registry and creates the row under its embedded stack. The successful menu path requires out.Button and wires that button to the PullDown's selection machinery. It returns one handle for the created root. Under AutoSizePopup the entry button width becomes the computed popup inner width; height is preserved. A context template called InstanceOne does not replace the PullDown's own InstanceData. |
| C2-INSTANCE-07 | BINARY | UI-INSTANCE-PULLDOWN-OWNERSHIP | PullDown:GetButton() returns a handle to its existing button, not a new button or the last entry. ClearEntries destroys the embedded stack's row children, preserving the PullDown, its button/popup/scroll chrome and its InstanceData definitions. New BuildEntry calls still work after clearing. ClearEntries does not clear a previously returned Lua output table or manufacture a selected value. |
| C2-INSTANCE-08 | BINARY | UI-INSTANCE-DESTROY | DestroyAllChildren processes the receiver's child list, releases owned children and clears the list. It does not destroy the receiver. Owned instance descendants leave the live tree; retained Lua handles do not keep those native controls alive. Repeating destruction on an empty child list is harmless. Stale-handle calls are not valid continued access; exact error behavior remains rule 11. |
| C2-INSTANCE-09 | CORPUS | `game-ui:InstanceManager.lua:36-49,83-143` | InstanceManager's GetInstance uses its Lua free/allocated pools; ResetInstances hides allocated rows and makes them reusable. A later GetInstance can return the same Lua table/control identity. DestroyInstances explicitly destroys the pooled controls. Implement these effects by running the existing Lua, not by making BuildInstance secretly pool every call or by treating ResetInstances as destruction. |
| C2-INSTANCE-10 | CORPUS | `game-ui:FrontEnd/PremiumContentMenu.lua:53-149`; `game-ui:FrontEnd/LoadTutorial.lua:1-2,182-207`; `game-ui:FrontEnd/Modding/InstalledPanel.lua:69-73,194-205` | M1 eager consumers include package ListingButtonInstance rows, tutorial LoadButton rows, InstalledPanel ListingButtonInstance rows and OptionsMenu InstanceOne entries. Output fields are whatever those real templates declare, including nested labels/buttons; an arbitrary `{Button=parent}` shortcut cannot satisfy their immediate setters and layout. |
| C2-INSTANCE-11 | UNKNOWN | MEASURE-C2B-INSTANCE | Missing templates, multiple template roots, duplicate IDs, malformed output/parent values, root-handle versus output-handle rawequal, and stale-handle errors remain outside the valid menu path. Later use authorized disposable probe contexts with the real templates; record return arity/types, table contents/identity, parent/owner, tree after clear/destroy, and protected stale-handle calls. Do not infer Lua-wrapper identity solely from the same underlying control. |

No input callback is synthesized by construction, table population or pool
reset. Selection behavior and CalculateInternals geometry are specified by
C2-EDIT; scroll chrome and clipping are specified by C2-SCROLL and C2-LAYOUT.


## C2d addendum — BuildInstanceForControlAtIndex

Rules 01–11 remain unchanged. The valid indexed insertion path extends
BuildInstanceForControl without changing template or output-table ownership.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-INSTANCE-12 | CORPUS | `game-ui:FrontEnd/GameSetup/SelectGameSpeed.lua:52-79` | SelectGameSpeed sorts GameSpeeds, iterates it with ipairs and inserts ItemInstance using i−1. It immediately uses Icon, Help, Name and Button from the caller-created table, then performs stack/scroll layout. The same eager code is reached by ordinary, modding and scenario setup. |
| C2-INSTANCE-13 | BINARY | UI-C2D-INSTANCE-INDEX-CALL | ContextPtr:BuildInstanceForControlAtIndex(name,out,parent,index) has four explicit arguments after the receiver and returns one handle for the fresh root on success. The index is an integer child-list position; valid menu inputs are 0 through the parent's current direct-child count. This is not a one-based Lua array index or a sort key. |
| C2-INSTANCE-14 | BINARY | UI-C2D-INSTANCE-INDEX-ORDER | Index 0 inserts before the first existing direct child. An interior index inserts before the child previously at that zero-based position, shifting subsequent children and preserving their order. Index equal to the count appends; index 0 in an empty parent creates its first child. Existing direct children count even if hidden or not created from this template. |
| C2-INSTANCE-15 | BINARY | UI-C2D-INSTANCE-INDEX-OWNERSHIP | Indexed construction uses the receiving context's template/style/environment registry, attaches the new root under the supplied parent and fills the same supplied output table under rules 03–05. It creates fresh controls for every call, initializes them before returning and preserves unrelated output fields. It does not reorder children later by the ID/value stored on their buttons and does not call input handlers. |
| C2-INSTANCE-16 | UNKNOWN | MEASURE-C2D-INSTANCE | Negative/out-of-range/fractional indices, malformed parent/output, construction failure and duplicate-ID edge cases are not established valid inputs. Do not infer clamping, wrapping or insertion failure behavior. Later Astra may observe the valid boundary cases with an authorized disposable context and log order/ownership/return arity; any invalid-index probe needs separate safety review rather than issuing it against the ordinary owner session. |


## C4c addendum

C4-SOURCES-06 narrows rule 11 for NotificationPanel.xml:329: a present empty Name with one Container child is a registered empty-name template, not a missing-name or multiple-root error. This is a declaration rule; it does not replace existing instance ownership/build/destruction rules or generalize malformed templates.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4e addendum

C4-CONTROL-03 exposes the existing PullDown grid. C4-CONTROL-01/02 move an existing subtree with identity preserved, rather than rebuilding an instance. C4-CONTROL-15 exports declared ScrollPanel chrome IDs through the normal context/output-table route.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
