# C2-SCROLL — menu scroll composites

This is the finite, positive-size menu geometry contract. Coordinates are
logical; C2-SCALE projects them afterwards. A hidden context still constructs
and calculates its scroll controls. It does not receive simulated user input.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-SCROLL-01 | CORPUS | `game-ui:Styles.xml:488-494,1197-1234`; `game-ui:FrontEnd/LoadTutorial.lua:182-207`; `game-dlc:UI_4K/Fonts/OptionsMenu.xml:146-161` | ScrollBar, Shuttle, UpButton and DownButton describe embedded scroll chrome; ScrollPanelData is the PullDown's embedded viewport definition. LoadTutorial explicitly recalculates its scroll panel after creating rows. The four ScrollAnim declarations belong to advisor-option icons, not extra scrolling viewports. |
| C2-SCROLL-02 | BINARY | UI-SCROLL-XML | ScrollPanel defaults to horizontal, normalized scroll value 0 and AutoScrollBar=true. XML accepts Vertical, AutoScrollBar, HideScrollBar and FullClip booleans in addition to common geometry. UpButton and DownButton each construct a Button from that section's attributes; ScrollBar constructs a Slider; its Shuttle is the slider's embedded grid. All have the panel as parent/owner, but are distinct from the ordinary content-child list. An omitted chrome section does not create an invented visible button. |
| C2-SCROLL-03 | BINARY | UI-SCROLL-INITIALIZE | Initialize the declared chrome, attach native up/down/slider-to-panel behavior, initialize content, calculate internal size and reprocess anchors. These steps do not fire a Lua selection/click handler. Style and common anchor rules apply to the chrome. Its outside anchor must not enlarge the measured scroll content. |
| C2-SCROLL-04 | BINARY | UI-SCROLL-EXTENT | CalculateInternalSize starts each content extent at the viewport extent, then takes the maximum of that and each visible inside child's common layout extent (size plus absolute local offset). Hidden children and children anchored outside in either axis do not contribute. For vertical scrolling, internal width stays viewport width and internal height is that maximum; horizontal scrolling uses the corresponding width maximum and viewport height. Thus small/empty content does not produce a negative overflow. The method returns zero values. |
| C2-SCROLL-05 | BINARY | UI-SCROLL-VALUE | Let V be the viewport extent on the scrolling axis and C its calculated content extent, with C≥V>0. SetScrollValue(v) stores a value clamped to [0,1] and applies content translation floor((V−C)×value) on that axis, keeping the other axis unchanged. GetScrollValue returns one Lua number. The setter returns zero values and synchronizes an existing scrollbar's normalized value. Ordinary in-range programmatic values do not invoke a Lua scroll callback. Out-of-range diagnostic/input behavior remains rule 11. |
| C2-SCROLL-06 | BINARY | UI-SCROLL-CHROME | With AutoScrollBar=true, calculating nonoverflowing content suppresses the three chrome controls; overflow makes them available. With AutoScrollBar=false, calculation instead disables the declared chrome when C=V and enables it when C>V; it does not hide it merely for lack of overflow. Preserve an explicit HideScrollBar setting on this non-auto path. Disabled and hidden are different states. |
| C2-SCROLL-07 | BINARY | UI-SCROLL-TRACK | Resizing a panel with a scrollbar sets its track length to viewport extent minus the declared up/down button extents on the scrolling axis (absent buttons contribute zero). The scrollbar's perpendicular dimension and anchors remain style/common-layout inputs. For valid positive track length L, CalculateInternalSize sets shuttle extent along that axis to L×V/C, then recomputes slider travel and position using C2-EDIT-09. There is no fixed 18-pixel minimum shuttle in this examined calculation. |
| C2-SCROLL-08 | DATA | `game-ui:Styles.xml`, VertSlider/ScrollBarUp/ScrollBarDown and GenericPullDown.ScrollPanelData | GenericPullDown requests a vertical auto scrollbar, an outside-right VertSlider and outside-right top/bottom buttons. VertSlider's initial track/shuttle width is 18. For an isolated 100-high viewport with 18-high up/down buttons and 200-high content, the track length is 64, ratio 0.5 and shuttle height 32; at value 0.5, content translation is −50 and, with gutter 0, shuttle offset is 16. These are rule calculations with supplied geometry, not observed owner pixels. |
| C2-SCROLL-09 | BINARY | UI-SCROLL-ANIM-XML | ScrollAnim is a specialized animation control with image/texture and mask inputs, not an alias for ScrollPanel. It retains common Size/Anchor/Offset/Hidden geometry and animation attributes. Construction does not create a scroll bar, shuttle or up/down buttons. Hidden ancestors suppress its update/draw traversal under C2-TIME; initialization does not make its advisor panel visible. |
| C2-SCROLL-10 | DATA | `game-dlc:UI_4K/Fonts/OptionsMenu.xml:146,151,156,161`, ScrollAnim Size/Speed/Pause/Texture/MaskTexture fields | The four declarations use Size=32,32, Speed=0.2, Pause=0.5, Texture=AdvisorShine.dds and AdvisorMaskScience/Foreign/Economic/Military.dds respectively. Their logical rectangles remain 32×32 before scale projection. Geometry acceptance does not assert their animated pixels or phase. |
| C2-SCROLL-11 | UNKNOWN | MEASURE-C2B-SCROLL | Wheel/drag/repeat timing and callback payloads, clipping with FullClip/outside descendants, zero/negative/oversized geometry, explicit HideScrollBar interactions on the auto path, and ScrollAnim texture motion/phase/blending remain unresolved. Later use real LoadTutorial/GenericPullDown/Options controls in authorized probes; record child rectangles, hidden/disabled flags, internal size, scroll/slider values and callback order at empty, fitting and overflowing content, then after separate wheel/drag actions. Capture ScrollAnim at known update times only when its panel is shown. |

The geometry vectors are bounded arithmetic expectations. They do not claim
that the original client was run, or that interactive scrolling and animated
advisor pixels have been validated.


## C4e addendum

C4-CONTROL-15 closes declared ScrollBar/UpButton/DownButton ID export, including Civilopedia ScrollBar and LeftScrollBar. These are existing chrome controls, not clones or content children. This does not alter scrolling, clipping or duplicate-ID limits.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.


## C4q addendum

[C4q Scroll](c4q-scroll.md) narrows the zero-geometry part of rule 11: stored ratio zero at zero/zero, automatic chrome hidden, finite normalized-value clamp and positive-size recovery. Zero wheel/arrow step arithmetic and nonfinite inputs remain open. NotificationPanel retains its source offset-18 branch.
