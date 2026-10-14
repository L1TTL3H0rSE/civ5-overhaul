# C4-BUTTONVALUE — Ordinary Button values in EUI callbacks

Computational family. This concrete Button receiver extends the earlier narrower control scope. No change to Locale return types, Label/TextButton conversion or GameEvents scheduling is authorized.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-BUTTONVALUE-01 | CORPUS | mods/(3a) VP - EUI Compatibility Files/LUA/NotificationPanel.lua:1763-1814 | The dropdown computes t=v.art or predefined[v.text]. For a nonempty icon name it sets texture, then not t and v.text:sub(1,3) evaluates to false. With no icon it passes the first3 bytes of the string. Explicit empty icon is skipped. The boolean is source expression output, not a faulty Locale/Game provider. |
| C4-BUTTONVALUE-02 | BINARY | UI-C4O-BUTTON-TEXT | Ordinary Button:SetText with one explicit argument uses unchecked Lua string conversion. False, true or explicit nil become a null text pointer and clear the internal text to empty. A string is set literally; numeric Lua-to-string conversion is retained. Setter returns zero Lua values. Missing-argument arity does not invoke the setter. Do not generalize this to every control type. |
| C4-BUTTONVALUE-03 | BINARY | UI-C4O-BUTTON-COLOR | Ordinary Button accepts inherited SetColor: read finite x/y/z/w components, narrow to float, dispatch its concrete virtual setter and store normal/tint RGBA without clamping. Return zero values. This does not replace a named text palette or prove hover/pressed raster composition. |
| C4-BUTTONVALUE-04 | CORPUS | mods/(3a) VP - EUI Compatibility Files/LUA/UnitPanel.lua:405-406,437-450 | City button percent=1-damage/maxHP. Small unit button percent=1 for no damage, else1-damage/maxHP. Main Controls unit uses1-damage/maxHP/3 when damaged. Source sends Color(1,percent,percent,1). Preserve the distinct main/small arithmetic. |
| C4-BUTTONVALUE-05 | UNKNOWN | MEASURE-C4O-BUTTON-RASTER | Measure normal/hover/pressed/disabled color precedence, text bounds and rendered pixels later with supplied damage values. Synchronous GameEvents engine integration remains separately CL8; accepting false text does not close that provider. |

All vectors are declarative analyst expectations. `contract_vectors.py` validates schema/references and per-rule coverage; UI/engine behavior is NOT RUN. See [C4o provenance](../c4o-provenance.md) and [unresolved proposals](../c4o-unresolved.md).
