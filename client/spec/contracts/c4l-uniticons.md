# C4-UNITICONS — C4l no-era owner icon selection

Computational family. ANALYST 14a. The remainder is gameplay unit types 0
and 83 with owner 0, not ArtInfo.TypeID 0/83. Both loaded Units rows have
UnitArtInfoEraVariation=0. The bounded branch below therefore does not need
an invented current era or the unqualified compound era/culture selector.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-UNITICONS-01 | BINARY | UI-C4L-UNIT-OWNER-ART; no-era branch assembly; C4j unit dictionary DATA | For a valid unit type with era variation off, choose its base UnitArtInfo. If cultural variation is on and a valid owner art suffix is supplied, try base+that suffix first, then base. The suffix is the civilization/minor art suffix supplied by the real owner provider, not civilization ID, ArtStylePrefix or a localized name. If no requested art record resolves, the inspected selector tries ART_DEF_UNIT_SPEARMAN. Lookups use the existing case-sensitive art dictionary, whose first registration wins. A missing final fallback is rule 05. |
| C4-UNITICONS-02 | BINARY | UI-C4L-UNIT-ART-DEFAULTS; UI-C4L-UNIT-ART-ROW | ArtDefine_UnitInfos portrait and flag indices initialize to -1, atlas names to empty. A SQL NULL icon index leaves -1; a non-NULL value replaces it. Do not numeric-convert SQL NULL to zero. The portrait and flag fields are independent. |
| C4-UNITICONS-03 | BINARY | UI-C4L-UNIT-PORTRAIT; UI-C4L-UNIT-FLAG | After owner art resolution, a nonnegative art portrait index overrides Units.PortraitIndex/IconAtlas; otherwise use that Units pair. Independently, a nonnegative art flag offset overrides Units.UnitFlagIconOffset/UnitFlagAtlas; otherwise use that Units pair. Return index then atlas. Do not require a nonempty atlas as an extra override predicate or substitute an ArtInfo TypeID. |
| C4-UNITICONS-04 | DATA | c4l-unit-art.json; loaded Units/ArtDefine_UnitInfos/Civilizations | Unit 0 is UNIT_SETTLER with cultural variation on and era variation off; unit 83 is UNIT_WARRIOR with both off. All loaded settler base/cultural candidates and warrior base have NULL icon indices and empty atlas fields. The bounded owner-0 calls therefore return (0,UNIT_ATLAS_1)/(0,UNIT_FLAG_ATLAS) for settler and (3,UNIT_ATLAS_1)/(3,UNIT_FLAG_ATLAS) for warrior. Austria's _EURO and Rome's _MED settler variants are absent and fall back to base; available _ASIA/_AMER/_AFRI candidates likewise have no icon overrides. This DATA does not assert which civilization player 0 currently owns. |
| C4-UNITICONS-05 | UNKNOWN | MEASURE-C4L-UNIT-ART-ERA; A6-C6E-UNITS; CL-C4G-UI-SELECTION | Qualify era-enabled and combined cultural/era candidate priority, invalid/missing owners, unresolved final fallback and embarked/strategic representative selection separately. Record real owner civilization/minor identity, art suffix, era, candidate order, resolved record and returned portrait/flag pairs. These broader cases are not necessary to the two recorded no-era unit types and are not closed by their fallback values. |

The owner input remains real provider state. A public DATA-invariant result
for these two types does not authorize globally ignoring owner arguments.


## C4o addendum — era-only owner art

[C4o unit-era contract](c4o-unitera.md) closes the era-only subset of rule05 for all15 loaded era-enabled unit types (each has cultural variation off). It uses the real owner's team current era, descending era candidates, conditional late art, base and Spearman fallback, and independent portrait/flag index overrides. Its120 DATA selections are hypothetical supplied team-era inputs, not current player observations. Combined culture/era, invalid owners and missing final fallback remain UNKNOWN. The no-era vectors above are unchanged.
