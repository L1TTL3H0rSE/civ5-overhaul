# C4-RECEIVERS — C4l BoxButton and control type inspection

Computational family for consistency of the vector inventory. ANALYST 14a.
This closes the two concrete MEASURE-C4G-RECEIVER sites, not every candidate
receiver in C4g's inventory.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-RECEIVERS-01 | BINARY | UI-C4L-BOXBUTTON-FACTORY; UI-C4L-BOXBUTTON-TYPE; DATA tag/constructor/type registration links | XML BoxButton constructs ColorBoxButtonControl. Its type registration inherits ButtonControlBase and therefore RegisterCallback and the existing button-base methods, while its own SetColor is the color-box override. Apply the mapping to instances as well as ordinary controls. Do not grant button methods to every Box or structural handle. |
| C4-RECEIVERS-02 | BINARY | UI-C4L-CONTROL-METATABLE; C4-HANDLES receiver model | Native control exposure has an inspectable metatable with CTypeName equal to its actual registered native type name, together with its inherited lookup and native equality/string behavior. This control path does not install a boolean metatable lock. Thus getmetatable(control).CTypeName is usable for a valid exposed control. Keep normal Lua tables/nil and the C2 global/environment protections separate. Event-object metatable protection is not a control rule. |
| C4-RECEIVERS-03 | CORPUS | CP MPList.lua:371; base MPList.xml ClickEntry/TeamClickEntry; CPK.UI.Control.Kind.lua:55; C4j vfs-winners.json | The selected CP MPList Lua binds callbacks to base-XML BoxButton instance handles. CPK control Kind reads getmetatable(control).CTypeName after its receiver checks. Preserve the selected XML/Lua pairing and supply the concrete handle/metatable; neither a blanket method grant nor deleting environment guards follows from these sites. |

Vectors inspect control type/method ownership and callback target identity;
they do not assert native button raster pixels or input timing.
