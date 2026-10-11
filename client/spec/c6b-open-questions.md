# C6b implementation questions

The implementer consumed only the public contracts/open core ABI and allowed
source. No native binary or private analyst artifacts were inspected.

1. **Restored P2 camera and terrain primitive.** C6-HEX-02/04 specify lattice
   centers and a transform given pan/zoom. C6-HEX-09/10 explicitly leave the
   loaded pan/zoom, physical bridge and layer topology unresolved. Please
   provide those measurements through A6. A diagnostic camera supplied by a
   caller cannot be called the restored native view. Terrain texture dimensions
   alone do not authorize terrain quads or a hit polygon.
2. **Second strategic event flag.** C6-VIEW-03 preserves two booleans, but
   C6-VIEW-09 leaves the producer of `showCityBanners` unknown. The provider
   accepts an explicit flag stimulus; it does not infer the flag from view mode.
3. **Current versus remembered static map facts.** The ABI exposes real
   team revelation/visibility, remembered owner/improvement/route and
   tech-qualified resource getters. There are no remembered terrain/feature
   getters in this contract. A cold load has no client cache history. Hidden
   dynamic feature/resource/city/unit facts must not be filled from full-world
   events. MEASURE-C6-FOG remains a required observation.
4. **Existing HUD/source blockers.** CL3 does not provide the C4b scratch deal,
   native selection, notification or minimap bridges. CL4/C4c own these;
   C6b must preserve the C4b diagnostics and conditional source alternatives.
5. **CL3 versus C6a DATA profile.** CL3's pinned `modded.db` has 380 strategic
   art rows (Terrain 8, Feature 27, Resource 60, Improvement 53, Unit 232).
   C6a's separate cached DB has 274. The save and CL3 DLL hashes match, but
   this does not qualify identical runtime type/asset selection. Join core
   numeric IDs to its own Type/ArtDefineTag first and qualify those names
   against the C6a candidate envelope. Never index C6a tables with CL3 IDs.
   The T129 snapshot reaches RESOURCE_COFFEE, AMBER, JADE, OLIVE, LAPIS,
   MAIZE and RICE, absent from the C6a Resources bindings. Ten visible cells
   were refused by the art join in the first capture. Please requalify the
   loaded DATA profile before extending the asset envelope or claiming a
   complete active resource layer. Runtime GameInfoTypes also validates the
   numeric-ID-to-Type join; this is distinct from native mount selection.

The 26 command ABI gaps and four engine provider requests remain exactly the
ones in `sv-command-map.json`. Native conformance is NOT VERIFIED until A6;
schema validation, bounded vectors and stable own pixels are separate claims.
