# C0 — complete Context element/attribute grammar index

All observations DERIVED, native interpretation UNKNOWN. Examples are bounded; every observed value and its source evidence is retained in the XML JSON shards. Structural/template elements are not proof of constructible native control classes.

## AlphaAnim

DERIVED: 3419 elements in 290 files. Runtime semantics UNKNOWN.

Observed Lua methods: `BranchResetAnimation`, `GetAlpha`, `GetSize`, `IsHidden`, `IsStopped`, `Play`, `RegisterAnimCallback`, `Reverse`, `SetHide`, `SetPauseTime`, `SetSize`, `SetSizeVal`, `SetSizeX`, `SetSizeY`, `SetTexture`, `SetTextureOffsetVal`, `SetToBeginning`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `AlphaEnd` | 3048 | number: 2001; symbol-or-text: 1047 | `.0`; `.01`; `.25` |
| `AlphaStart` | 3048 | number: 2031; symbol-or-text: 1017 | `.1`; `.2`; `.25` |
| `Anchor` | 3028 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 3011; tuple(symbol-or-text,anchor-or-enum-letter): 6; tuple(symbol-or-text,symbol-or-text): 11 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 964 | symbol-or-text: 964 | `O.I`; `O.O` |
| `Cycle` | 3049 | symbol-or-text: 3049 | `Bounce`; `Once`; `once` |
| `Function` | 4 | symbol-or-text: 4 | `Square` |
| `Hidden` | 1027 | number: 1027 | `0`; `1` |
| `ID` | 363 | symbol-or-text: 363 | `ActiveTurn`; `ActiveTurnAnim`; `AlphaAnim` |
| `MaskTexture` | 6 | asset-path: 6 | `ActionItemsMask.dds`; `NotificationShineMask.dds` |
| `Offset` | 1981 | tuple(number,number): 1981 | `-1,0`; `-10,0`; `-10,20` |
| `Pause` | 3042 | number: 3042 | `0`; `0.75`; `1` |
| `Sampler` | 15 | symbol-or-text: 15 | `Linear` |
| `Size` | 3005 | number: 520; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 3; tuple(number,layout-keyword): 5; tuple(number,number): 2477 | `0.0`; `100,100`; `100,24` |
| `Speed` | 3041 | number: 2947; symbol-or-text: 94 | `.5`; `.7`; `.75` |
| `Stopped` | 9 | number: 9 | `1` |
| `Style` | 370 | symbol-or-text: 370 | `NewFinger`; `NewFingerRed` |
| `Texture` | 1766 | asset-path: 1766 | `AdvisorSpecShine.dds`; `Art\IgeTile256Glow.dds`; `Assets/DLC/Expansion/UI/Art/Notification/NotificationIconsArchaeologicalDigGlow2.dds` |
| `TextureOffset` | 1084 | number: 1033; tuple(number,number): 51 | `0,0`; `0,117`; `0,56` |
| `ause` | 2 | number: 2 | `0` |

## Bar

DERIVED: 107 elements in 30 files. Runtime semantics UNKNOWN.

Observed Lua methods: `SetAlpha`, `SetFGColor`, `SetHide`, `SetPercent`, `SetToolTipString`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 102 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 102 | `C,B`; `C,C`; `C,T` |
| `BGColor` | 9 | tuple(number,number,number,number): 9 | `0,0,0,255` |
| `Direction` | 107 | anchor-or-enum-letter: 11; symbol-or-text: 96 | `D`; `L`; `R` |
| `FGColor` | 107 | tuple(number,number,number,number): 16; tuple(symbol-or-text,number): 91 | `0,255,0,100`; `0,255,0,255`; `0,255,255,255` |
| `Hidden` | 62 | number: 62 | `0`; `1` |
| `ID` | 107 | symbol-or-text: 107 | `Bar1`; `Bar2`; `Bar3` |
| `Offset` | 89 | tuple(number,number): 89 | `-1,2`; `0,0`; `0,32` |
| `Size` | 107 | tuple(number,number): 107 | `100,3`; `138,3`; `2,32` |

## Box

DERIVED: 4661 elements in 332 files. Runtime semantics UNKNOWN.

Observed Lua methods: `EnableToolTip`, `GetOffsetX`, `GetOffsetY`, `GetSize`, `GetSizeVal`, `GetSizeX`, `GetSizeY`, `IsHidden`, `LocalizeAndSetToolTip`, `ReprocessAnchoring`, `SetAlpha`, `SetColor`, `SetColorChannel`, `SetColorVal`, `SetHide`, `SetOffsetVal`, `SetSize`, `SetSizeVal`, `SetSizeX`, `SetSizeY`, `SetToolTipString`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 3040 | symbol-or-text: 27; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 2913; tuple(symbol-or-text,symbol-or-text): 100 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 244 | symbol-or-text: 190; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 8; tuple(symbol-or-text,symbol-or-text): 46 | `I.I`; `I.O`; `O,I` |
| `AnchorSize` | 2 | symbol-or-text: 2 | `I.I` |
| `Anchorside` | 7 | symbol-or-text: 7 | `I.O` |
| `Color` | 3988 | symbol-or-text: 1280; tuple(number,number,number,number): 2592; tuple(symbol-or-text,number): 116 | `0,0,0,0`; `0,0,0,100`; `0,0,0,128` |
| `ConsumeMouse` | 97 | number: 97 | `0`; `1` |
| `ConsumeMouseButton` | 77 | number: 77 | `1` |
| `ConsumeMouseOver` | 145 | number: 145 | `0`; `1` |
| `Hidden` | 645 | number: 644; symbol-or-text: 1 | `0`; `1`; `1=` |
| `HideBox` | 42 | number: 42 | `0`; `1` |
| `ID` | 1378 | empty: 2; symbol-or-text: 1376 | ``; `AdvisorDisplayBack`; `AdvisorDisplayFront` |
| `Offset` | 2314 | number: 41; symbol-or-text: 5; tuple(number,number): 2268 | `-10,0`; `-12,0`; `-16.0` |
| `Padding` | 20 | number: 4; tuple(number,number): 16 | `0`; `0,0`; `5` |
| `Size` | 3977 | number: 35; symbol-or-text: 121; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 1; tuple(layout-keyword,layout-keyword): 45; tuple(layout-keyword,number): 9; tuple(number,layout-keyword): 18; tuple(number,number): 3748 | `1,1`; `1,10`; `1,12` |
| `StateOffsetIncrement` | 3 | tuple(number,number): 3 | `0,0` |
| `String` | 5 | localization-key: 5 | `<text-or-long-value>` |
| `Style` | 668 | symbol-or-text: 668 | `BGBlock`; `BGBlock_ClearTopBar`; `MenuBottomTreatment` |
| `Texture` | 2 | asset-path: 2 | `assets\UI\Art\Notification\AdvisorEconomic001.dds` |
| `ToolTip` | 116 | empty: 8; localization-key: 78; symbol-or-text: 30 | `<text-or-long-value>` |

## BoxButton

DERIVED: 2 elements in 1 files. Runtime semantics UNKNOWN.

Observed Lua methods: `RegisterCallback`, `SetHide`, `SetSizeX`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 2 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 2 | `R,T` |
| `Color` | 2 | tuple(number,number,number,number): 2 | `0,0,0,0` |
| `ID` | 2 | symbol-or-text: 2 | `ClickEntry`; `TeamClickEntry` |
| `Size` | 2 | tuple(number,number): 2 | `200,30`; `232,28` |

## Button

DERIVED: 3300 elements in 253 files. Runtime semantics UNKNOWN.

Observed Lua methods: `CalculateSize`, `ClearCallback`, `EnableToolTip`, `GetOffsetX`, `GetSizeVal`, `GetSizeX`, `GetSizeY`, `HasMouseOver`, `IsHidden`, `LocalizeAndSetText`, `LocalizeAndSetToolTip`, `RegisterCallback`, `ReprocessAnchoring`, `SetAlpha`, `SetColor`, `SetConsumeMouseOver`, `SetDisabled`, `SetHide`, `SetOffsetVal`, `SetOffsetY`, `SetSize`, `SetSizeVal`, `SetSizeX`, `SetSizeY`, `SetText`, `SetTexture`, `SetTextureHandle`, `SetTextureOffset`, `SetTextureOffsetVal`, `SetToolTipCallback`, `SetToolTipString`, `SetToolTipType`, `SetVoid1`, `SetVoid2`, `SetVoids`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 3085 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 3059; tuple(anchor-or-enum-letter,symbol-or-text): 17; tuple(symbol-or-text,symbol-or-text): 9 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 95 | symbol-or-text: 70; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 25 | `I.O`; `O,I`; `O,O` |
| `BranchAlpha` | 2 | number: 2 | `1.5` |
| `Color` | 159 | symbol-or-text: 37; tuple(number,number,number,number): 122 | `0,0,0,0`; `0,0,0,255`; `255,255,255,0` |
| `Color0` | 3 | tuple(symbol-or-text,number): 3 | `Beige,255`; `Green,128` |
| `Color1` | 2 | tuple(symbol-or-text,number): 2 | `Black,155` |
| `ColorSet` | 6 | symbol-or-text: 6 | `Beige_Black`; `Beige_Black_Alpha` |
| `ConsumeConsumeMouse` | 1 | number: 1 | `1` |
| `ConsumeMouse` | 57 | number: 57 | `0`; `1` |
| `ConsumeMouseOver` | 92 | number: 92 | `0`; `1` |
| `Disabled` | 16 | number: 16 | `0`; `1` |
| `Font` | 125 | symbol-or-text: 125 | `TwCenMT14`; `TwCenMT16`; `TwCenMT18` |
| `FontStyle` | 8 | empty: 1; symbol-or-text: 7 | ``; `Shadow`; `Stroke` |
| `Hidden` | 601 | boolean-word: 44; number: 557 | `0`; `1`; `True` |
| `ID` | 3183 | empty: 2; symbol-or-text: 3181 | ``; `AcceptButton`; `AcePatrolPromoButton` |
| `NoDefaultSound` | 6 | number: 6 | `1` |
| `NoStateChange` | 207 | number: 207 | `1` |
| `Offset` | 1652 | number: 69; symbol-or-text: 32; tuple(number,empty): 6; tuple(number,number): 1545 | `-1,24`; `-100,0`; `-12,52` |
| `Padding` | 6 | tuple(number,number): 6 | `0,0` |
| `Sampler` | 5 | symbol-or-text: 5 | `Linear` |
| `Size` | 2509 | number: 74; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 5; tuple(anchor-or-enum-letter,number): 8; tuple(layout-keyword,layout-keyword): 1; tuple(layout-keyword,number): 1; tuple(number,anchor-or-enum-letter): 8; tuple(number,number): 2412 | `100,100`; `100,24`; `100.100` |
| `StateOffsetIncrement` | 85 | number: 3; tuple(number,number): 82 | `0`; `0,0` |
| `String` | 819 | empty: 1; localization-key: 572; number: 3; symbol-or-text: 238; tuple(symbol-or-text,symbol-or-text): 3; tuple(symbol-or-text,symbol-or-text,number): 2 | `<text-or-long-value>` |
| `Style` | 847 | symbol-or-text: 847 | `BackButton`; `BaseButton`; `BoxButton` |
| `TextAnchor` | 91 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 91 | `C,C`; `L,C`; `R,B` |
| `TextOffset` | 122 | tuple(number,number): 122 | `0,0`; `30,0`; `32,0` |
| `Texture` | 1373 | asset-path: 1373 | `32x32CityWorker.dds`; `45x45FrameButton.dds`; `64x64CityWorker.dds` |
| `TextureOffset` | 155 | number: 16; tuple(number,number): 139 | `0,0`; `0,20`; `0,384` |
| `ToolTip` | 790 | empty: 14; localization-key: 711; symbol-or-text: 63; tuple(symbol-or-text,symbol-or-text): 2 | `<text-or-long-value>` |
| `ToolTipType` | 71 | symbol-or-text: 71 | `EUI_CityViewLeftTooltip`; `EUI_CityViewRightTooltip`; `EUI_TopPanelProgressTooltip` |
| `Tooltip` | 1 | symbol-or-text: 1 | `<text-or-long-value>` |
| `TruncateWidth` | 2 | number: 2 | `200` |
| `Void1` | 136 | number: 136 | `-1`; `-10`; `-2` |
| `Void2` | 28 | number: 28 | `-1`; `0`; `1` |

## ButtonData

DERIVED: 18 elements in 11 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|

## CheckBox

DERIVED: 287 elements in 58 files. Runtime semantics UNKNOWN.

Observed Lua methods: `GetSizeY`, `GetTextButton`, `IsChecked`, `LocalizeAndSetToolTip`, `RegisterCallback`, `RegisterCheckHandler`, `SetAlpha`, `SetCheck`, `SetDisabled`, `SetHide`, `SetToolTipString`, `SetVoid1`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 271 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 269; tuple(anchor-or-enum-letter,symbol-or-text): 2 | `C,C`; `L,B`; `L,C` |
| `AnchorSide` | 4 | symbol-or-text: 2; tuple(symbol-or-text,symbol-or-text): 2 | `I.O`; `o,i` |
| `ButtonSize` | 10 | number: 8; tuple(number,number): 2 | `45,45`; `45.45`; `64,64` |
| `ButtonTexture` | 36 | asset-path: 36 | `Assets/UI/Art/Controls/CheckBox.dds`; `Blank.dds`; `assets/UI/Art/Controls/CheckBox.dds` |
| `CheckOffset` | 1 | tuple(number,number): 1 | `5,5` |
| `CheckSize` | 8 | number: 8 | `45.45`; `64.64` |
| `CheckTexture` | 2 | asset-path: 2 | `assets/UI/Art/Icons/IconFrame32Check.DDS`; `assets/UI/Art/Icons/IconFrame32Unlock.DDS` |
| `ColorLayer0` | 9 | symbol-or-text: 9 | `Beige` |
| `ColorLayer1` | 9 | symbol-or-text: 9 | `Black` |
| `ConsumeMouse` | 23 | number: 23 | `1` |
| `Disabled` | 9 | number: 9 | `0`; `1` |
| `Font` | 54 | symbol-or-text: 54 | `TwCenMT16`; `TwCenMT18`; `TwCenMT20` |
| `FontStyle` | 17 | symbol-or-text: 17 | `Shadow` |
| `Hidden` | 3 | number: 3 | `1` |
| `ID` | 286 | symbol-or-text: 286 | `AlarmCheckBox`; `AllCultures`; `AutoCheck` |
| `IsChecked` | 163 | boolean-word: 2; number: 161 | `0`; `1`; `True` |
| `LeadingOffset` | 70 | number: 70 | `-10`; `0` |
| `NoStateChange` | 9 | number: 9 | `1` |
| `Offset` | 106 | number: 2; tuple(number,number): 104 | `-25,0`; `-30.0`; `-32,0` |
| `RadioGroup` | 2 | symbol-or-text: 2 | `one` |
| `Size` | 11 | number: 8; tuple(number,number): 3 | `128,36`; `45.45`; `64.64` |
| `String` | 234 | empty: 1; localization-key: 207; symbol-or-text: 26 | `<text-or-long-value>` |
| `Style` | 34 | symbol-or-text: 34 | `Button_16`; `SquareCheck` |
| `TextAnchor` | 44 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 44 | `L,C`; `R,C` |
| `TextAnchorSide` | 84 | symbol-or-text: 72; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 11; tuple(number,number): 1 | `0,0`; `O,O`; `Right` |
| `TextOffset` | 75 | tuple(number,number): 75 | `0,0`; `30,0`; `32,-2` |
| `Texture` | 1 | asset-path: 1 | `Assets/UI/Art/Controls/buttons_256.dds` |
| `ToolTip` | 166 | localization-key: 164; symbol-or-text: 1; tuple(symbol-or-text,symbol-or-text): 1 | `<text-or-long-value>` |
| `Void1` | 3 | number: 3 | `0`; `1`; `2` |
| `Void2` | 18 | number: 18 | `1`; `10`; `11` |
| `WrapWidth` | 70 | number: 70 | `350`; `450` |

## Container

DERIVED: 918 elements in 164 files. Runtime semantics UNKNOWN.

Observed Lua methods: `ChangeParent`, `GetOffsetY`, `GetSizeX`, `GetSizeY`, `IsHidden`, `LocalizeAndSetToolTip`, `ReleaseChild`, `ReprocessAnchoring`, `SetAlpha`, `SetHide`, `SetOffsetVal`, `SetOffsetY`, `SetSize`, `SetSizeX`, `SetSizeY`, `SetToolTipString`, `SetToolTipType`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 637 | symbol-or-text: 2; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 619; tuple(symbol-or-text,symbol-or-text): 16 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 16 | symbol-or-text: 14; tuple(symbol-or-text,symbol-or-text): 2 | `I.I`; `I.O`; `O.I` |
| `BranchAlpha` | 10 | number: 10 | `0.5`; `0.8` |
| `Color` | 6 | symbol-or-text: 3; tuple(number,number,number,number): 3 | `0,0,0,0`; `Black.0` |
| `ConsumeMouse` | 5 | number: 5 | `1` |
| `ConsumeMouseButton` | 370 | number: 370 | `1` |
| `Hidden` | 301 | boolean-word: 5; number: 296 | `0`; `1`; `true` |
| `ID` | 750 | symbol-or-text: 750 | `Actions`; `AirAnchor`; `AirCraftFlags` |
| `Offset` | 401 | tuple(number,number): 401 | `-194,0`; `-2,13`; `-20,16` |
| `Padding` | 1 | tuple(number,number): 1 | `0,0` |
| `Size` | 818 | number: 26; symbol-or-text: 4; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 18; tuple(layout-keyword,layout-keyword): 25; tuple(number,number): 745 | `0,0`; `1,1`; `1,20` |
| `StackGrowth` | 1 | symbol-or-text: 1 | `Bottom` |
| `ToolTip` | 10 | localization-key: 10 | `<text-or-long-value>` |

## Context

DERIVED: 406 elements in 406 files. Runtime semantics UNKNOWN.

Observed Lua methods: `BuildInstance`, `BuildInstanceForControl`, `BuildInstanceForControlAtIndex`, `CallParentShowHideHandler`, `ClearUpdate`, `DestroyChild`, `GetID`, `IsHidden`, `IsHotLoad`, `LoadNewContext`, `LookUpControl`, `SetHide`, `SetInputHandler`, `SetShowHideHandler`, `SetShutdown`, `SetUpdate`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Color` | 58 | symbol-or-text: 58 | `Beige` |
| `Color0` | 32 | symbol-or-text: 32 | `Beige` |
| `Color1` | 82 | symbol-or-text: 53; tuple(symbol-or-text,number): 29 | `Black`; `Black,256` |
| `ColorSet` | 260 | symbol-or-text: 260 | `Beige_Black`; `Beige_Black_Alpha` |
| `ConsumeMouse` | 16 | number: 16 | `0`; `1` |
| `ConsumeMouseButton` | 1 | number: 1 | `1` |
| `ConsumeMouseOver` | 1 | number: 1 | `1` |
| `Font` | 332 | symbol-or-text: 332 | `TwCenMT14`; `TwCenMT16`; `TwCenMT18` |
| `FontStyle` | 326 | symbol-or-text: 326 | `Base`; `Shadow`; `SoftShadow` |
| `Hidden` | 3 | number: 3 | `1` |
| `ID` | 9 | symbol-or-text: 9 | `ChooseAdmiralNewPortPopup`; `ChooseArchaeologyPopup`; `ChooseIdeologyPopup` |
| `Name` | 29 | symbol-or-text: 29 | `AlertStack`; `Antiquities`; `ContentSwitch` |

## DownButton

DERIVED: 421 elements in 204 files. Runtime semantics UNKNOWN.

Observed Lua methods: `SetHide`, `SetOffsetVal`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 421 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 416; tuple(symbol-or-text,anchor-or-enum-letter): 5 | `L,B`; `L,T`; `R,B` |
| `AnchorSide` | 368 | symbol-or-text: 12; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 279; tuple(symbol-or-text,symbol-or-text): 77 | `I,I`; `O,I`; `O.I` |
| `ID` | 75 | symbol-or-text: 75 | `DownButton`; `EADownButton`; `EmpireStatsButton` |
| `Offset` | 305 | number: 130; tuple(number,number): 175 | `-0.2`; `-15.0`; `-20,0` |
| `Style` | 421 | symbol-or-text: 421 | `Button_16`; `ScrollBarDown`; `ScrollBarRight` |

## EditBox

DERIVED: 141 elements in 51 files. Runtime semantics UNKNOWN.

Observed Lua methods: `ClearString`, `GetText`, `LocalizeAndSetText`, `RegisterCallback`, `SetText`, `SetVoid1`, `SetVoid2`, `TakeFocus`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 141 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 141 | `C,C`; `C,T`; `L,C` |
| `CallOnChar` | 34 | number: 34 | `0`; `1` |
| `Color0` | 4 | symbol-or-text: 4 | `Beige` |
| `Color1` | 4 | symbol-or-text: 4 | `0.0.0.160` |
| `EditMode` | 118 | number: 118 | `0`; `1` |
| `FocusStop` | 13 | number: 13 | `0`; `1`; `2` |
| `Font` | 129 | symbol-or-text: 129 | `TwCenMT14`; `TwCenMT16`; `TwCenMT18` |
| `FontStyle` | 4 | symbol-or-text: 4 | `Shadow` |
| `ID` | 141 | symbol-or-text: 141 | `AlarmHours`; `AlarmMinutes`; `AmountEdit` |
| `KeepFocus` | 1 | number: 1 | `1` |
| `MaxLength` | 140 | number: 140 | `15`; `16`; `2` |
| `NumberInput` | 108 | number: 108 | `0`; `1` |
| `Obscure` | 15 | number: 15 | `0`; `1` |
| `Offset` | 17 | tuple(number,number): 17 | `0,0`; `1,0`; `10,0` |
| `Size` | 141 | tuple(number,number): 141 | `120,18`; `140,16`; `140,24` |
| `TextAlign` | 1 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 1 | `C,C` |

## FlipAnim

DERIVED: 157 elements in 33 files. Runtime semantics UNKNOWN.

Observed Lua methods: `SetHide`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 157 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 157 | `C,C`; `L,B`; `L,C` |
| `Columns` | 157 | number: 157 | `15`; `4`; `8` |
| `EndPause` | 9 | number: 9 | `2` |
| `FrameCount` | 157 | number: 157 | `15`; `30`; `31` |
| `Hidden` | 6 | number: 6 | `0` |
| `ID` | 15 | symbol-or-text: 15 | `PromotionAnimation` |
| `Offset` | 125 | tuple(number,number): 125 | `0,0`; `0,6`; `12,-12` |
| `Pause` | 148 | number: 91; symbol-or-text: 57 | `-2`; `.5`; `0` |
| `Size` | 157 | tuple(number,number): 157 | `64,64` |
| `Speed` | 157 | number: 157 | `10`; `12`; `16` |
| `StepSize` | 157 | tuple(number,number): 157 | `64,0`; `64,64` |
| `Texture` | 157 | asset-path: 157 | `CapitalAnimation.dds`; `Diplomacy.dds`; `Diplomacy_X.dds` |

## Grid

DERIVED: 3386 elements in 362 files. Runtime semantics UNKNOWN.

Observed Lua methods: `DoAutoSize`, `GetOffsetVal`, `GetOffsetY`, `GetSize`, `GetSizeVal`, `GetSizeX`, `GetSizeY`, `IsHidden`, `LocalizeAndSetToolTip`, `ReprocessAnchoring`, `SetColor`, `SetHide`, `SetOffsetVal`, `SetOffsetX`, `SetSize`, `SetSizeVal`, `SetSizeX`, `SetSizeY`, `SetToolTipString`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 2682 | symbol-or-text: 7; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 2672; tuple(symbol-or-text,anchor-or-enum-letter): 3 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 73 | symbol-or-text: 54; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 19 | `I,I`; `I.I`; `O,I` |
| `AutoSize` | 11 | number: 11 | `1` |
| `BranchAlpha` | 8 | number: 8 | `1.0`; `1.2` |
| `CSize` | 22 | tuple(number,number): 22 | `1,1`; `123,12`; `20,20` |
| `CTexStart` | 20 | tuple(number,number): 20 | `3,2`; `60,0`; `70,70` |
| `Color` | 158 | symbol-or-text: 63; tuple(number,number,number,number): 73; tuple(symbol-or-text,number): 22 | `0,255,0,255`; `0,255,255,255`; `255,255,255,0` |
| `ConsumeMouse` | 230 | number: 230 | `0`; `1` |
| `ConsumeMouseButton` | 5 | number: 5 | `1` |
| `ConsumeMouseOver` | 11 | number: 11 | `1` |
| `Hidden` | 1567 | boolean-word: 8; number: 1559 | `0`; `1`; `True` |
| `ID` | 1373 | empty: 11; symbol-or-text: 1362 | ``; `AbilitiesFrame`; `AbilitiesInnerFrame` |
| `LCSize` | 30 | tuple(number,number): 30 | `1,0`; `1,70`; `123,2` |
| `LCTexStart` | 18 | tuple(number,number): 18 | `3,14`; `60,0`; `70,70` |
| `LLSize` | 30 | tuple(number,number): 30 | `0,0`; `2,2`; `5,50` |
| `LLTexStart` | 18 | tuple(number,number): 18 | `0,0`; `0,14`; `65,90` |
| `LRSize` | 30 | tuple(number,number): 30 | `0,0`; `2,2`; `60,1` |
| `LRTexStart` | 18 | tuple(number,number): 18 | `126,14`; `240,0`; `70,90` |
| `LSize` | 24 | tuple(number,number): 24 | `0,20`; `0,25`; `0,28` |
| `LTexStart` | 19 | tuple(number,number): 19 | `0,0`; `0,2`; `0,8` |
| `NoClip` | 27 | number: 27 | `1` |
| `NoStateChange` | 3 | number: 3 | `1` |
| `Offset` | 3149 | number: 67; tuple(number,number): 3082 | `-100,40`; `-14,-100`; `-14,26` |
| `Padding` | 2511 | number: 3; tuple(number,number): 2508 | `0`; `0,0`; `0,20` |
| `RSize` | 24 | tuple(number,number): 24 | `0,20`; `0,28`; `2,12` |
| `RTexStart` | 19 | tuple(number,number): 19 | `126,2`; `240,0`; `36,8` |
| `Size` | 3372 | number: 12; tuple(layout-keyword,number): 8; tuple(number,layout-keyword): 19; tuple(number,number): 3333 | `0,0`; `100,24`; `100,26` |
| `StateOffsetIncrement` | 26 | tuple(number,number): 26 | `0,0` |
| `Style` | 3366 | symbol-or-text: 3366 | `Grid9Bar`; `Grid9BlackTint8`; `Grid9BlueFrame` |
| `Texture` | 28 | asset-path: 28 | `Art\IgeSelectHL.dds`; `Art\IgeSelectN.dds`; `BarCulture128.dds` |
| `ToolTip` | 10 | localization-key: 10 | `<text-or-long-value>` |
| `UC` | 3 | empty: 3 | `` |
| `UCSize` | 29 | tuple(number,number): 29 | `1,2`; `123,2`; `13,0` |
| `UCTexStart` | 18 | tuple(number,number): 18 | `3,0`; `60,0`; `70,40` |
| `UL` | 3 | number: 3 | `0` |
| `ULSize` | 29 | tuple(number,number): 29 | `0,0`; `2,2`; `5,2` |
| `ULTexStart` | 18 | tuple(number,number): 18 | `0,0`; `65,40` |
| `URSize` | 29 | tuple(number,number): 29 | `0,0`; `2,2`; `60,1` |
| `URTexStart` | 18 | tuple(number,number): 18 | `126,0`; `240,0`; `70,40` |

## GridButton

DERIVED: 1302 elements in 271 files. Runtime semantics UNKNOWN.

Observed Lua methods: `ClearCallback`, `GetSizeVal`, `GetSizeX`, `LocalizeAndSetText`, `LocalizeAndSetToolTip`, `RegisterCallback`, `ReprocessAnchoring`, `SetAlpha`, `SetAnchor`, `SetConsumeMouseOver`, `SetDisabled`, `SetHide`, `SetOffsetVal`, `SetSizeVal`, `SetText`, `SetToolTipCallback`, `SetToolTipString`, `SetVoid1`, `SetVoid2`, `SetVoids`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 1080 | symbol-or-text: 6; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 1042; tuple(anchor-or-enum-letter,symbol-or-text): 32 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 53 | symbol-or-text: 44; tuple(symbol-or-text,symbol-or-text): 9 | `I.I`; `I.O`; `O.I` |
| `Anhor` | 1 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 1 | `L,T` |
| `Color` | 89 | tuple(number,number,number,number): 89 | `0,255,255,100`; `255,128,128,255`; `255,255,255,128` |
| `Color0` | 39 | symbol-or-text: 39 | `Beige.255` |
| `Color1` | 39 | symbol-or-text: 39 | `Black.128` |
| `ColorSet` | 11 | symbol-or-text: 11 | `Beige_Black`; `Beige_Black_Alpha` |
| `ConsumeMouse` | 26 | number: 26 | `1` |
| `Disabled` | 8 | boolean-word: 4; number: 4 | `0`; `1`; `true` |
| `Font` | 128 | symbol-or-text: 128 | `TwCenMT14`; `TwCenMT16`; `TwCenMT18` |
| `FontStyle` | 54 | symbol-or-text: 54 | `Shadow`; `SoftShadow`; `Stroke` |
| `Hidden` | 518 | number: 518 | `0`; `1` |
| `ID` | 1259 | symbol-or-text: 1259 | `ATTACKED`; `ATTACKED_OPEN`; `AcceptButton` |
| `Offset` | 841 | tuple(number,number): 841 | `-100,0`; `-16,-32`; `-5,5` |
| `Size` | 1138 | tuple(number,number): 1138 | `100,26`; `100,27`; `100,28` |
| `StateOffsetIncrement` | 342 | tuple(number,number): 342 | `0,0`; `0,10` |
| `String` | 308 | empty: 45; localization-key: 215; number: 20; symbol-or-text: 28 | `<text-or-long-value>` |
| `Style` | 1060 | symbol-or-text: 1060 | `BaseButton`; `BaseButton2`; `BoxButton` |
| `TextOffset` | 5 | tuple(number,number): 5 | `0,-2` |
| `ToolTip` | 218 | localization-key: 216; symbol-or-text: 2 | `<text-or-long-value>` |
| `ToolTipType` | 46 | symbol-or-text: 46 | `EUI_CityViewLeftTooltip`; `TypeUnitAction` |
| `TruncateWidth` | 4 | number: 4 | `200`; `300` |
| `Void1` | 28 | number: 28 | `0`; `1`; `2` |

## GridData

DERIVED: 148 elements in 67 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 18 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 18 | `C,B`; `L,B`; `L,T` |
| `AnchorSide` | 13 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 9; tuple(anchor-or-enum-letter,symbol-or-text): 4 | `I,O`; `O,i` |
| `AutoSize` | 5 | number: 5 | `1` |
| `ConsumeMouse` | 1 | number: 1 | `1` |
| `Offset` | 18 | symbol-or-text: 9; tuple(number,number): 9 | `-10,-44`; `-105.-40`; `-200,-41` |
| `Padding` | 18 | tuple(number,number): 18 | `0,0`; `00,46`; `30,44` |
| `Size` | 5 | number: 5 | `200.276`; `400.276` |
| `Style` | 148 | symbol-or-text: 148 | `Grid9BlackTint8`; `Grid9DarkBlue8Button`; `Grid9DetailFive140` |

## HideOnMouseOver

DERIVED: 76 elements in 4 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|

## Image

DERIVED: 8798 elements in 363 files. Runtime semantics UNKNOWN.

Observed Lua methods: `ChangeParent`, `EnableToolTip`, `GetOffsetX`, `GetSize`, `GetSizeVal`, `GetSizeX`, `GetSizeY`, `IsHidden`, `LocalizeAndSetToolTip`, `NormalizeTexture`, `RegisterCallback`, `ReprocessAnchoring`, `Resize`, `SetAlpha`, `SetAnchor`, `SetColor`, `SetHide`, `SetOffsetVal`, `SetOffsetX`, `SetSize`, `SetSizeVal`, `SetSizeX`, `SetSizeY`, `SetTexture`, `SetTextureAndResize`, `SetTextureOffset`, `SetTextureOffsetVal`, `SetTextureSizeVal`, `SetToolTipString`, `UnloadTexture`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 8574 | symbol-or-text: 1; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 8560; tuple(anchor-or-enum-letter,symbol-or-text): 6; tuple(symbol-or-text,symbol-or-text): 7 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 1463 | symbol-or-text: 1358; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 65; tuple(symbol-or-text,symbol-or-text): 40 | `0.O`; `I,I`; `I,O` |
| `BranchAlpha` | 8 | number: 8 | `0.7`; `4` |
| `CSize` | 1 | tuple(number,number): 1 | `140,290` |
| `CTexStart` | 1 | tuple(number,number): 1 | `25,0` |
| `Color` | 1057 | symbol-or-text: 749; tuple(number,number,number,number): 232; tuple(symbol-or-text,number): 76 | `0,0,0,128`; `0,0,0,200`; `0,0,0,255` |
| `ConsumeMouse` | 37 | boolean-word: 14; number: 23 | `0`; `1`; `true` |
| `ConsumeMouseOver` | 3 | number: 3 | `1` |
| `Disabled` | 12 | number: 12 | `1` |
| `Hidden` | 1060 | boolean-word: 4; number: 1056 | `0`; `1`; `True` |
| `ID` | 4384 | anchor-or-enum-letter: 4; empty: 12; symbol-or-text: 4368 | ``; `ASortByActivityImage`; `ASortByLocationImage` |
| `LSize` | 1 | tuple(number,number): 1 | `25,290` |
| `LTexStart` | 1 | tuple(number,number): 1 | `0,0` |
| `MaskTexture` | 4 | asset-path: 4 | `Assets/UI/Art/Controls/GreatWorks128_MASK.dds`; `SocialPolicies_Rounded_MASK_190x290.dds` |
| `NoClip` | 1 | number: 1 | `1` |
| `NoStateChange` | 6 | number: 6 | `1` |
| `Offset` | 6904 | number: 101; symbol-or-text: 24; tuple(number,number): 6779 | `   0,  200`; `   0, -200`; ` 160,  100` |
| `RSize` | 1 | tuple(number,number): 1 | `25,290` |
| `RTexStart` | 1 | tuple(number,number): 1 | `165,0` |
| `Sample` | 8 | symbol-or-text: 8 | `Linear` |
| `Sampler` | 61 | anchor-or-enum-letter: 10; symbol-or-text: 51 | `D`; `Linear`; `None` |
| `Size` | 8798 | number: 2700; symbol-or-text: 25; tuple(layout-keyword,layout-keyword): 3; tuple(layout-keyword,number): 1; tuple(number,layout-keyword): 6; tuple(number,number): 6063 | `0.0`; `10,10`; `100,100` |
| `StretchMode` | 11 | symbol-or-text: 11 | `UniformToFill` |
| `Texture` | 8611 | asset-path: 8598; empty: 13 | ``; `1920_LeftSide.DDS`; `1920_RightSide.DDS` |
| `TextureOffset` | 1940 | number: 642; tuple(number,number): 1298 | `-4.0`; `0,0`; `0,117` |
| `ToolTip` | 364 | empty: 8; localization-key: 344; symbol-or-text: 12 | `<text-or-long-value>` |
| `ToolTipType` | 2 | symbol-or-text: 2 | `IGE_ToolTip` |
| `hidden` | 2 | number: 2 | `1` |

## Instance

DERIVED: 1160 elements in 261 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Name` | 1160 | empty: 6; symbol-or-text: 1154 | ``; `ActiveEffectSummaryEntry`; `AgentInstance` |
| `Offset` | 15 | tuple(number,number): 15 | `0,0`; `0,2` |
| `Size` | 25 | number: 7; tuple(number,number): 18 | `320.24`; `340,16`; `420,60` |

## InstanceData

DERIVED: 19 elements in 12 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Name` | 19 | symbol-or-text: 19 | `InstanceOne`; `InstanceTwo`; `SwapWorkPulldownInstance` |

## Label

DERIVED: 7146 elements in 384 files. Runtime semantics UNKNOWN.

Observed Lua methods: `EnableToolTip`, `GetOffsetVal`, `GetOffsetX`, `GetSize`, `GetSizeVal`, `GetSizeX`, `GetSizeY`, `GetText`, `IsHidden`, `LocalizeAndSetText`, `LocalizeAndSetToolTip`, `RegisterCallback`, `SetAlpha`, `SetColor`, `SetColorByName`, `SetFontByName`, `SetHide`, `SetOffsetVal`, `SetOffsetX`, `SetString`, `SetText`, `SetToolTipCallback`, `SetToolTipString`, `SetToolTipType`, `SetVoid1`, `SetWrapWidth`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 6838 | symbol-or-text: 41; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 6768; tuple(anchor-or-enum-letter,symbol-or-text): 6; tuple(symbol-or-text,anchor-or-enum-letter): 8; tuple(symbol-or-text,symbol-or-text): 15 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 420 | symbol-or-text: 318; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 35; tuple(symbol-or-text,symbol-or-text): 67 | `I,O`; `I.O`; `O,I` |
| `Anchorside` | 442 | symbol-or-text: 442 | `I.I`; `I.O` |
| `BranchAlpha` | 9 | number: 9 | `1.5`; `1.8`; `2.5` |
| `Color` | 47 | symbol-or-text: 30; tuple(number,number,number,number): 17 | `0x00000000`; `234,227,113,255`; `255,255,200,160` |
| `Color0` | 1413 | symbol-or-text: 1288; tuple(number,number,number,number): 58; tuple(symbol-or-text,number): 67 | `0,255,0,255`; `0.200.0.255`; `111,51,0,222` |
| `Color1` | 1425 | symbol-or-text: 1281; tuple(number,number,number,number): 78; tuple(symbol-or-text,number): 66 | `0,0,0,200`; `0,0,0,255`; `0.0.0.128` |
| `Color2` | 501 | symbol-or-text: 489; tuple(number,number,number,number): 12 | `0,0,0,0`; `133,184,186,255`; `133.184.186.255` |
| `ColorLayer0` | 6 | symbol-or-text: 6 | `Beige` |
| `ColorLayer1` | 6 | symbol-or-text: 6 | `Black` |
| `ColorSet` | 3002 | symbol-or-text: 3002 | `Beige_Black`; `Beige_Black_Alpha`; `Gray_Chat` |
| `ConsumeMouse` | 5 | number: 5 | `0` |
| `Font` | 5660 | symbol-or-text: 5660 | `TwCenMT14`; `TwCenMT16`; `TwCenMT18` |
| `FontStyle` | 4458 | symbol-or-text: 4458 | `Base`; `Shadow`; `SoftShadow` |
| `ForceNonIME` | 44 | number: 44 | `1` |
| `Hidden` | 340 | boolean-word: 23; number: 317 | `0`; `1`; `True` |
| `ID` | 4596 | empty: 1; symbol-or-text: 4595 | ``; `3DConvergenceLabel`; `AbilitiesLabel` |
| `LeadingOffset` | 844 | number: 844 | `-10`; `-2`; `-4` |
| `Offset` | 5912 | number: 66; symbol-or-text: 64; tuple(number,number): 5782 | `-1,-1`; `-10,-2`; `-100,285` |
| `Padding` | 5 | tuple(number,number): 5 | `0,0` |
| `Size` | 65 | number: 2; tuple(number,number): 63 | `100,16`; `1024,36`; `116,24` |
| `String` | 5236 | anchor-or-enum-letter: 16; empty: 452; localization-key: 2925; number: 336; symbol-or-text: 1499; tuple(symbol-or-text,symbol-or-text): 4; tuple(symbol-or-text,symbol-or-text,symbol-or-text): 3; tuple(symbol-or-text,symbol-or-text,symbol-or-text,symbol-or-text,symbol-or-text,symbol-or-text,symbol-or-text,symbol-or-text): 1 | `<text-or-long-value>` |
| `Style` | 80 | symbol-or-text: 80 | `MenuTitleCaption` |
| `TextAnchor` | 12 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 12 | `R,C` |
| `TextAnchorSide` | 14 | symbol-or-text: 2; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 12 | `O,O`; `Right` |
| `TextOffset` | 2 | tuple(number,number): 2 | `40,0` |
| `ToolTip` | 231 | localization-key: 193; symbol-or-text: 37; tuple(symbol-or-text,symbol-or-text): 1 | `<text-or-long-value>` |
| `TruncateWidth` | 229 | number: 229 | `100`; `105`; `108` |
| `WorldWrap` | 3 | number: 3 | `800` |
| `WrapWidth` | 1235 | number: 1235 | `100`; `120`; `132` |
| `hidden` | 1 | number: 1 | `1` |

## Line

DERIVED: 1368 elements in 6 files. Runtime semantics UNKNOWN.

Observed Lua methods: `SetColor`, `SetColorVal`, `SetEndVal`, `SetHide`, `SetStartVal`, `SetWidth`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 5 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 5 | `L,T` |
| `Color` | 1368 | tuple(number,number,number,number): 1365; tuple(symbol-or-text,number): 3 | `0,0,0,0`; `0,255,255,120`; `255,0,0,255` |
| `End` | 1368 | tuple(number,number): 1368 | `0,360`; `0,370`; `1,1` |
| `Hidden` | 1157 | number: 1157 | `1` |
| `ID` | 1176 | symbol-or-text: 1176 | `HorizontalMouseCrosshair`; `HorizontalMouseGuide`; `LegendLine` |
| `Start` | 1368 | tuple(number,number): 1368 | `0,0`; `0,360`; `1,1` |
| `Width` | 1368 | number: 1368 | `1`; `2` |

## LuaContext

DERIVED: 419 elements in 84 files. Runtime semantics UNKNOWN.

Observed Lua methods: `IsHidden`, `SetHide`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 10 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 10 | `R,T` |
| `DeferLoad` | 40 | number: 40 | `0`; `1` |
| `FileName` | 419 | symbol-or-text: 419 | `Assets/DLC/Expansion/UI/InGame/Popups/ChoosePantheonPopup`; `Assets/DLC/Expansion/UI/InGame/Popups/ChooseReligionPopup`; `Assets/DLC/Expansion/UI/InGame/Popups/EspionageOverview` |
| `Hidden` | 361 | boolean-word: 170; number: 191 | `0`; `1`; `True` |
| `ID` | 411 | symbol-or-text: 411 | `ActionInfoPanel`; `ActivePlayerSelection`; `AdvancedSetup` |
| `Offset` | 12 | tuple(number,number): 12 | `-11,-40`; `0,-5`; `0,10` |

## Meter

DERIVED: 32 elements in 26 files. Runtime semantics UNKNOWN.

Observed Lua methods: `SetHide`, `SetPercents`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 30 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 30 | `C,C`; `L,B` |
| `Color` | 13 | symbol-or-text: 2; tuple(number,number,number,number): 10; tuple(symbol-or-text,number): 1 | `255,255,255,0`; `255,255,255,255`; `Red,128` |
| `HasShadow` | 32 | number: 32 | `0`; `1` |
| `ID` | 32 | symbol-or-text: 32 | `BlankMeter`; `EndTurnTimeMeter`; `EndTurnTimeMeter_TurnEnded` |
| `ShadowColor` | 12 | tuple(number,number,number,number): 12 | `0,0,0,100`; `255,255,255,0`; `255,255,255,100` |
| `Size` | 32 | number: 7; tuple(number,number): 25 | `0.0`; `100,100`; `128,128` |
| `Texture` | 32 | asset-path: 32 | `ProductionPanelBack.dds`; `ProductionPanelMeter.dds`; `ProductionPanelMeter128.dds` |

## PullDown

DERIVED: 155 elements in 41 files. Runtime semantics UNKNOWN.

Observed Lua methods: `BuildEntry`, `CalculateInternals`, `ClearEntries`, `GetButton`, `GetGrid`, `GetSizeX`, `LocalizeAndSetToolTip`, `RegisterSelectionCallback`, `ReprocessAnchoring`, `SetAlpha`, `SetDisabled`, `SetHide`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 82 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 82 | `C,C`; `C,T`; `L,B` |
| `AnchorSide` | 5 | tuple(symbol-or-text,symbol-or-text): 5 | `o,i` |
| `AutoSizePopUp` | 50 | number: 50 | `0`; `1` |
| `AutoSizePopup` | 6 | number: 6 | `0` |
| `ConsumeMouse` | 6 | number: 6 | `1` |
| `Font` | 3 | symbol-or-text: 3 | `TwCenMT18` |
| `FontStyle` | 3 | symbol-or-text: 3 | `Shadow` |
| `Hidden` | 19 | number: 19 | `0`; `1` |
| `ID` | 155 | symbol-or-text: 155 | `AutomaticPurchasePD`; `BindMousePull`; `ChatPull` |
| `Offset` | 99 | number: 7; tuple(number,number): 92 | `-25,0`; `-6,0`; `0,-2` |
| `ScrollThreshold` | 155 | number: 155 | `110`; `200`; `210` |
| `Size` | 155 | tuple(number,number): 155 | `100,27`; `110,27`; `128,27` |
| `SpaceForScroll` | 149 | number: 149 | `0`; `1` |
| `Style` | 137 | symbol-or-text: 137 | `GenericPullDown`; `GenericPullUp` |
| `ToolTip` | 7 | localization-key: 7 | `<text-or-long-value>` |
| `TruncateWidth` | 1 | number: 1 | `60` |

## RadioButton

DERIVED: 133 elements in 20 files. Runtime semantics UNKNOWN.

Observed Lua methods: `RegisterCallback`, `RegisterCheckHandler`, `SetCheck`, `SetDisabled`, `SetHide`, `SetVoid1`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 5 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 5 | `L,T` |
| `ButtonTexture` | 96 | asset-path: 96 | `Assets/UI/Art/Controls/CheckBox.dds`; `CheckBox.dds` |
| `ColorLayer0` | 69 | symbol-or-text: 69 | `Beige` |
| `ColorLayer1` | 69 | symbol-or-text: 69 | `Black` |
| `Font` | 82 | symbol-or-text: 82 | `TwCenMT16` |
| `FontStyle` | 50 | symbol-or-text: 50 | `Shadow` |
| `ID` | 114 | symbol-or-text: 114 | `AlertOnArrivalRadioButton`; `AttackUnit_Button`; `BalancedFocusButton` |
| `IsChecked` | 133 | number: 133 | `0`; `1` |
| `Offset` | 3 | tuple(number,number): 3 | `-25,0`; `-25,15` |
| `RadioGroup` | 133 | symbol-or-text: 133 | `ClickToGroup`; `ClockOptionGroup`; `FocusGroup` |
| `String` | 131 | localization-key: 99; symbol-or-text: 32 | `<text-or-long-value>` |
| `TextAnchor` | 130 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 130 | `C,B`; `R,C` |
| `TextAnchorSide` | 131 | symbol-or-text: 3; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 128 | `O,O`; `Right` |
| `TextOffset` | 3 | tuple(number,number): 3 | `40,0` |
| `ToolTip` | 82 | localization-key: 82 | `<text-or-long-value>` |
| `Void2` | 27 | number: 27 | `0`; `1`; `10` |

## ReplayMap

DERIVED: 3 elements in 3 files. Runtime semantics UNKNOWN.

Observed Lua methods: `SetMapSize`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 3 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 3 | `L,T` |
| `ID` | 3 | symbol-or-text: 3 | `ReplayMap` |
| `Offset` | 3 | tuple(number,number): 3 | `0,0` |
| `Size` | 3 | tuple(number,number): 3 | `920,360` |

## ScrollAnim

DERIVED: 182 elements in 53 files. Runtime semantics UNKNOWN.

Observed Lua methods: `SetHide`, `SetMask`, `SetSizeY`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 8 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 8 | `C,C` |
| `Hidden` | 4 | number: 4 | `1` |
| `ID` | 11 | symbol-or-text: 11 | `BubblesAnim`; `CurrentlyResearchingAnim2`; `HealthBarScrollAnim` |
| `MaskTexture` | 182 | asset-path: 182 | `AdvisorMaskEconomic.dds`; `AdvisorMaskForeign.dds`; `AdvisorMaskMilitary.dds` |
| `Offset` | 145 | tuple(number,number): 145 | `0,-6`; `0,0`; `0,1` |
| `Pause` | 93 | number: 1; symbol-or-text: 92 | `.5`; `2.0` |
| `Size` | 182 | number: 152; symbol-or-text: 1; tuple(number,number): 29 | `100.100`; `196,34`; `200.32` |
| `Speed` | 182 | number: 65; symbol-or-text: 117 | `-.50`; `.05`; `.2` |
| `Texture` | 182 | asset-path: 182 | `AdvisorShine.dds`; `Assets/UI/Art/Controls/BubbleAnim.dds`; `Assets/UI/Art/Controls/ShineAnim.dds` |

## ScrollBar

DERIVED: 431 elements in 212 files. Runtime semantics UNKNOWN.

Observed Lua methods: `GetSize`, `SetHide`, `SetOffsetVal`, `SetSize`, `SetSizeX`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 431 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 427; tuple(anchor-or-enum-letter,symbol-or-text): 4 | `C,T`; `L,B`; `L,C` |
| `AnchorSide` | 378 | symbol-or-text: 12; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 289; tuple(symbol-or-text,symbol-or-text): 77 | `I,I`; `O,I`; `O.I` |
| `Color` | 2 | tuple(number,number,number,number): 2 | `150,150,150,255` |
| `ID` | 97 | symbol-or-text: 97 | `EAScrollBar`; `EmpireStatsScrollBar`; `FAScrollBar` |
| `Length` | 407 | number: 407 | `100`; `1000`; `104` |
| `Offset` | 335 | number: 145; symbol-or-text: 3; tuple(number,number): 187 | `-0.0`; `-15.0`; `-25,0` |
| `Style` | 431 | symbol-or-text: 431 | `ScrollBar`; `VertSlider` |

## ScrollPanel

DERIVED: 439 elements in 221 files. Runtime semantics UNKNOWN.

Observed Lua methods: `CalculateInternalSize`, `GetOffsetY`, `GetRatio`, `GetScrollValue`, `GetSize`, `GetSizeVal`, `GetSizeX`, `GetSizeY`, `IsHidden`, `RegisterDownEndCallback`, `RegisterUpEndCallback`, `ReprocessAnchoring`, `SetHide`, `SetOffsetVal`, `SetOffsetX`, `SetOffsetY`, `SetScrollValue`, `SetSize`, `SetSizeVal`, `SetSizeX`, `SetSizeY`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 377 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 375; tuple(symbol-or-text,symbol-or-text): 2 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 22 | symbol-or-text: 10; tuple(symbol-or-text,symbol-or-text): 12 | `I.I`; `I.O`; `O.I` |
| `AutoScollbar` | 6 | number: 6 | `1` |
| `AutoScrollBar` | 225 | number: 225 | `0`; `1` |
| `Color` | 1 | tuple(number,number,number,number): 1 | `255,255,255,0` |
| `ConsumeMouse` | 2 | number: 2 | `1` |
| `ConsumeMouseButton` | 12 | number: 12 | `1` |
| `ConsumeMouseOver` | 18 | number: 18 | `1` |
| `Disabled` | 11 | number: 11 | `0`; `1` |
| `FullClip` | 10 | number: 10 | `1` |
| `Hidden` | 36 | number: 36 | `0`; `1` |
| `HideScrollBar` | 3 | number: 3 | `0` |
| `ID` | 429 | symbol-or-text: 429 | `ActiveEffectsScrollPanel`; `AdvancedMapScrollPanel`; `AestheticsPanel` |
| `Offset` | 410 | tuple(number,number): 410 | `-100,0`; `-100,25`; `-100,50` |
| `OffsetX` | 1 | tuple(number,number): 1 | `8,0` |
| `Padding` | 3 | tuple(number,number): 3 | `0,0` |
| `Size` | 431 | number: 4; tuple(layout-keyword,number): 4; tuple(number,layout-keyword): 2; tuple(number,number): 421 | `100,60`; `1000,980`; `1002,980` |
| `Vertical` | 421 | number: 421 | `0`; `1` |

## ScrollPanelData

DERIVED: 18 elements in 11 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 18 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 18 | `C,C`; `L,T`; `R,C` |
| `AutoScrollBar` | 13 | number: 13 | `0`; `1` |
| `HideScrollBar` | 5 | number: 5 | `1` |
| `Offset` | 1 | tuple(number,number): 1 | `-10,0` |
| `Size` | 13 | tuple(number,number): 13 | `140,200`; `18,18` |
| `Vertical` | 18 | number: 18 | `1` |

## ShowOnMouseOver

DERIVED: 1705 elements in 253 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|

## Shuttle

DERIVED: 18 elements in 6 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Size` | 18 | tuple(number,number): 18 | `144,38`; `16,16`; `230,38` |
| `Style` | 14 | symbol-or-text: 14 | `Grid3Shuttle` |
| `Texture` | 4 | asset-path: 4 | `Blank.dds` |
| `Vertical` | 4 | number: 4 | `1` |

## SlideAnim

DERIVED: 380 elements in 16 files. Runtime semantics UNKNOWN.

Observed Lua methods: `Play`, `SetEndVal`, `SetPauseTime`, `SetToBeginning`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 380 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 374; tuple(symbol-or-text,symbol-or-text): 6 | `C,C`; `L,T`; `c,c` |
| `Cycle` | 10 | symbol-or-text: 10 | `Once`; `once` |
| `End` | 10 | tuple(number,number): 10 | `0,-100`; `0,-46000`; `0,0` |
| `Function` | 3 | symbol-or-text: 3 | `Root` |
| `ID` | 380 | symbol-or-text: 380 | `NotificationSlide`; `SlideAnim`; `ToolTipStore` |
| `Pause` | 3 | number: 3 | `1` |
| `Size` | 3 | tuple(number,number): 3 | `1024,768` |
| `Speed` | 10 | number: 3; symbol-or-text: 7 | `.5`; `0.003`; `7` |
| `Start` | 6 | tuple(number,number): 6 | `0,0`; `20,0`; `226,0` |
| `Stopped` | 3 | number: 3 | `1` |
| `Style` | 370 | symbol-or-text: 370 | `NotificationSlide` |

## Slider

DERIVED: 55 elements in 19 files. Runtime semantics UNKNOWN.

Observed Lua methods: `GetValue`, `GetVoid1`, `IsTrackingLeftMouseButton`, `RegisterSliderCallback`, `SetDisabled`, `SetHide`, `SetSizeY`, `SetValue`, `SetVoid1`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 43 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 43 | `C,B`; `C,C`; `C,T` |
| `ConsumeMouseWheel` | 4 | number: 4 | `0` |
| `Gutter` | 1 | number: 1 | `25` |
| `ID` | 55 | symbol-or-text: 55 | `3DConvergenceSlider`; `AmbienceVolumeSlider`; `BackgroundBSlider` |
| `Length` | 42 | number: 42 | `1000`; `128`; `200` |
| `Offset` | 26 | tuple(number,number): 26 | `0,-100`; `0,-50`; `0,0` |
| `Size` | 17 | tuple(number,number): 17 | `144,1`; `190,8`; `230,1` |
| `Style` | 51 | symbol-or-text: 51 | `Slider`; `TestSlider` |
| `Texture` | 4 | asset-path: 4 | `Blank.dds` |
| `ToolTip` | 7 | localization-key: 6; tuple(symbol-or-text,symbol-or-text): 1 | `<text-or-long-value>` |
| `Value` | 1 | number: 1 | `0.5` |
| `Vertical` | 4 | number: 4 | `1` |
| `WheelSteps` | 37 | number: 37 | `1`; `10`; `20` |

## Stack

DERIVED: 2421 elements in 332 files. Runtime semantics UNKNOWN.

Observed Lua methods: `CalculateSize`, `ChangeParent`, `DestroyAllChildren`, `GetNumChildren`, `GetOffsetVal`, `GetOffsetY`, `GetSize`, `GetSizeVal`, `GetSizeX`, `GetSizeY`, `IsHidden`, `RegisterCallback`, `ReleaseChild`, `ReprocessAnchoring`, `SetAnchor`, `SetHide`, `SetOffsetVal`, `SetOffsetX`, `SetSize`, `SetSizeX`, `SetSizeY`, `SetVoid1`, `SetVoid2`, `SetWrapWidth`, `SortChildren`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 2085 | symbol-or-text: 51; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 2016; tuple(anchor-or-enum-letter,symbol-or-text): 8; tuple(symbol-or-text,symbol-or-text): 10 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 28 | symbol-or-text: 16; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 4; tuple(symbol-or-text,symbol-or-text): 8 | `O,I`; `O.I`; `i,o` |
| `Ancor` | 3 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 3 | `L,T` |
| `Color` | 53 | symbol-or-text: 23; tuple(number,number,number,number): 30 | `0,222,0,202`; `0.0.0.0`; `255,255,255,0` |
| `ConsumeMouse` | 1 | number: 1 | `1` |
| `Growth` | 29 | symbol-or-text: 29 | `Bottom`; `Left`; `Right` |
| `Hidden` | 304 | number: 304 | `0`; `1` |
| `ID` | 1502 | symbol-or-text: 1502 | `ActionStack`; `ActionsStack`; `ActiveDealsStack` |
| `Offset` | 1646 | number: 16; symbol-or-text: 3; tuple(number,number): 1626; tuple(symbol-or-text,number): 1 | `-10.-10`; `-2,-4`; `-47,0` |
| `Padding` | 1847 | number: 1847 | `-12`; `-2`; `-20` |
| `Size` | 852 | tuple(layout-keyword,layout-keyword): 4; tuple(layout-keyword,number): 1; tuple(number,layout-keyword): 1; tuple(number,number): 846 | `0,0`; `1,1`; `100,10` |
| `StackGrowth` | 2235 | anchor-or-enum-letter: 252; symbol-or-text: 1983 | `B`; `Bottom`; `Down` |
| `String` | 3 | symbol-or-text: 3 | `<text-or-long-value>` |
| `Style` | 3 | symbol-or-text: 3 | `GridSquareHL8` |
| `WrapGrowth` | 38 | symbol-or-text: 38 | `Bottom`; `Down`; `Right` |
| `WrapPadding` | 13 | number: 13 | `-6`; `-7`; `0` |
| `WrapWidth` | 38 | number: 38 | `200`; `225`; `250` |

## StackData

DERIVED: 18 elements in 11 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 18 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 18 | `C,T`; `L,T`; `R,T` |
| `Padding` | 16 | number: 16 | `0` |
| `Size` | 5 | tuple(number,number): 5 | `140,300` |
| `StackGrowth` | 18 | symbol-or-text: 18 | `Bottom` |

## TextButton

DERIVED: 369 elements in 96 files. Runtime semantics UNKNOWN.

Observed Lua methods: `ClearCallback`, `LocalizeAndSetText`, `LocalizeAndSetToolTip`, `RegisterCallback`, `SetAlpha`, `SetHide`, `SetOffsetX`, `SetText`, `SetToolTipCallback`, `SetToolTipString`, `SetVoid1`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 355 | symbol-or-text: 9; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 344; tuple(symbol-or-text,symbol-or-text): 2 | `C,B`; `C,C`; `C,T` |
| `AnchorSide` | 29 | symbol-or-text: 19; tuple(symbol-or-text,symbol-or-text): 10 | `I.I`; `O.I`; `i,o` |
| `BranchAlpha` | 6 | number: 6 | `1.4`; `1.5` |
| `ButtonDown` | 9 | symbol-or-text: 9 | `Beige_Black_Alpha` |
| `Color` | 6 | symbol-or-text: 6 | `Science` |
| `Color0` | 7 | symbol-or-text: 3; tuple(number,number,number,number): 2; tuple(symbol-or-text,number): 2 | `255,255,200,255`; `Culture,255`; `Food` |
| `Color1` | 5 | tuple(number,number,number,number): 2; tuple(symbol-or-text,number): 3 | `0,0,0,200`; `Black,200` |
| `ColorLayer0` | 43 | tuple(number,number,number,number): 43 | `255,0,255,255`; `255,235,0,255`; `255,255,200,255` |
| `ColorSet` | 199 | symbol-or-text: 199 | `Beige_Black_Alpha` |
| `ConsumeMouse` | 179 | number: 179 | `1` |
| `Font` | 168 | symbol-or-text: 168 | `TwCenMT14`; `TwCenMT16`; `TwCenMT18` |
| `FontStyle` | 213 | symbol-or-text: 213 | `Shadow`; `SoftShadow` |
| `Hidden` | 72 | number: 72 | `0`; `1` |
| `ID` | 369 | symbol-or-text: 369 | `ASortByActivity`; `ASortByLocation`; `ASortByNameRank` |
| `MouseOver` | 12 | symbol-or-text: 12 | `Beige_Black_Alpha`; `White_Black` |
| `MouseOverStyle` | 183 | symbol-or-text: 183 | `SoftShadow` |
| `NormalState` | 12 | symbol-or-text: 12 | `Beige_Black`; `White_Black` |
| `Offset` | 283 | tuple(number,number): 283 | `-0,0`; `-30,0`; `-6,0` |
| `String` | 342 | empty: 6; localization-key: 238; number: 30; symbol-or-text: 63; tuple(number,symbol-or-text,number): 5 | `<text-or-long-value>` |
| `Style` | 60 | symbol-or-text: 60 | `Font14or20`; `Font16or20` |
| `ToolTip` | 143 | localization-key: 140; symbol-or-text: 3 | `<text-or-long-value>` |
| `ToolTipType` | 53 | symbol-or-text: 53 | `EUI_TopPanelProgressTooltip`; `TooltipTypeTopPanel` |

## TextureBar

DERIVED: 163 elements in 70 files. Runtime semantics UNKNOWN.

Observed Lua methods: `SetHide`, `SetPercent`, `SetPercents`, `SetTexture`, `SetToolTipString`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 163 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 163 | `C,C`; `L,B`; `L,C` |
| `Color` | 4 | tuple(symbol-or-text,number): 4 | `Green,255` |
| `Direction` | 144 | symbol-or-text: 144 | `Down`; `Left`; `Right` |
| `HasShadow` | 10 | number: 10 | `1` |
| `Hidden` | 90 | number: 90 | `0`; `1` |
| `ID` | 163 | symbol-or-text: 163 | `AgentActivityProgress`; `BuildMeter`; `CultureMeter` |
| `Offset` | 59 | tuple(number,number): 59 | `-1,-1`; `0,-1`; `0,0` |
| `ShadowColor` | 10 | tuple(number,number,number,number): 6; tuple(symbol-or-text,number): 4 | `255,255,255,120`; `White,99` |
| `Size` | 163 | number: 102; tuple(number,number): 61 | `156.7`; `214,29`; `214.29` |
| `Texture` | 163 | asset-path: 163 | `64x64FrameButtons.dds`; `Assets/UI/Art/Civilopedia/LoadingMeterHL.dds`; `Assets/UI/Art/Notification/CityStateMeterBaseBlue.dds` |

## ToolTipType

DERIVED: 39 elements in 31 files. Runtime semantics UNKNOWN.

Observed Lua methods: No typed call-site link established.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Name` | 39 | symbol-or-text: 39 | `EUI_CityBannerTooltip`; `EUI_CityViewLeftTooltip`; `EUI_CityViewRightTooltip` |

## UpButton

DERIVED: 421 elements in 204 files. Runtime semantics UNKNOWN.

Observed Lua methods: `SetHide`, `SetOffsetVal`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 421 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 416; tuple(symbol-or-text,anchor-or-enum-letter): 5 | `L,B`; `L,T`; `R,T` |
| `AnchorSide` | 368 | symbol-or-text: 12; tuple(anchor-or-enum-letter,anchor-or-enum-letter): 279; tuple(symbol-or-text,symbol-or-text): 77 | `I,I`; `O,I`; `O.I` |
| `ID` | 75 | symbol-or-text: 75 | `EAUpButton`; `EmpireStatsUpButton`; `FAUpButton` |
| `Offset` | 297 | number: 123; tuple(number,number): 174 | `-0.2`; `-10,0`; `-15.0` |
| `Style` | 421 | symbol-or-text: 421 | `Button_16`; `ScrollBarLeft`; `ScrollBarUp` |

## WorldAnchor

DERIVED: 62 elements in 32 files. Runtime semantics UNKNOWN.

Observed Lua methods: `BranchResetAnimation`, `ChangeParent`, `SetHexPosition`, `SetHide`, `SetWorldPosition`, `SetWorldPositionVal`.

| Attribute | Frequency | Observed grammar frequencies | Examples |
|---|---:|---|---|
| `Anchor` | 8 | tuple(anchor-or-enum-letter,anchor-or-enum-letter): 4; tuple(symbol-or-text,symbol-or-text): 4 | `C,C`; `c,c` |
| `DepthAdjust` | 3 | number: 3 | `-25` |
| `ID` | 62 | symbol-or-text: 62 | `Anchor`; `BuyPlotButtonAnchor`; `PlotButtonAnchor` |
| `Offset` | 4 | tuple(number,number): 4 | `0,0` |
| `Scaling` | 7 | boolean-word: 7 | `True` |
