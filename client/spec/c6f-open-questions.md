# C6f implementation questions and acceptance limits

IMPLEMENTER under decision 14a. Inputs are the public contracts/vectors,
allowed client code, core header/README and open VP headers/Lua bindings.
No private analysis, original executable, Firaxis binary or compiled game
shader was inspected. Native conformance remains **NOT VERIFIED until A6**.

1. **A6-C6E-BASE / inherited CAMERA.** The comparison camera remains
   `C6c-declared-C6b-camera-v1`, pan (14669,16448), zoom 1, phaseU 0, HD,
   normal overlay, grid off, 3834x2120 RGBA8 UNORM, one sample. This is a
   declared stimulus, not restoration of the owner's native camera. Native
   clear attachment, palette sampling, overlap, sample coverage and resolve
   remain unmeasured. Grid uses terrain inset and unchanged other geometry.

2. **A6-C6E-FOG.** Cold-load hidden terrain/features are unavailable. The
   client declares a (.10,.10,.12) background for those cells and counts it
   independently of full-hex hidden masks. This is not remembered terrain.
   Only active-team remembered owner/improvement/route use debug=false.
   Unexplored stays opaque, including with fog display off. Core, cache
   and Lua-event integers have not been equated. Hidden cities and units
   remain absent. A6 must supply native cache restoration and conversion.

3. **A6-C6E-GEOMETRY.** River A/B/C dependencies are all qualified or the
   junction is omitted. The supplied cache rectangle is the declared full
   canonical snapshot; an unavailable in-map neighbor is never absent.
   Borders use remembered player owners and runtime PlayerColor, with minor
   A/B reversal and RGBA8 truncation. Numeric vectors and own GPU readback
   cannot establish native frontier, seam, extended-corner or atlas coverage.

4. **A6-C6E-CITIES.** Fixed visible city bases are drawable. The supplied
   text-metric label/health/hit geometry is implemented, but no native font,
   style, localized formatter or restored native/EUI switch is qualified.
   Actual native labels stay omitted; no guessed label or duplicate EUI
   banner is substituted. Supply metrics, text, switch and hit ownership.

5. **A6-C6E-UNITS / UNITS-09/10.** Real descriptors are limited to visible
   stationary awake units, one per combat/noncombat category, without
   air/garrison/embark or culture/era art ambiguity. Same-category stacks
   have no invented representative order. Slot, backdrop, stack marker,
   tint, supplied highlight and health consumers are bounded computations;
   native event history, animation and other representatives remain open.
   Explicit client selection does not qualify a native pulse timeline.

6. **A6-C6E-ROUTES.** Roads/rail remain omitted: remembered route identity
   and color precedence do not supply a mesh, join, cap or bridge provider.
   No neighbor-polyline approximation is presented as native geometry.

7. **A6-C6E-PICK / inherited C5.** The geometric inverse uses the rendering
   camera, six float32 candidates and strict first ties. Native message
   quantization and full WorldView precedence remain unmeasured. Unknown
   input ownership, modifiers, ambiguous stacks and unsupported commands
   must refuse action without discarding a valid geometric hit. Only the
   merged CL4 selection bridge and existing bounded CL3 routes are used.

Feature/wonder variants, WorldAnchors, minimap pixels, path/range/yield
rendering and the second view-event producer retain their earlier requests.
Known C4d HUD failures are not repaired or reclassified by this map pass.
