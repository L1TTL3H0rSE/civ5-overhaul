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
   MAIZE and RICE, absent from the C6a Resources bindings. C6b now explicitly
   uses CL3's frozen DATA (`modded.db` SHA256 `91a08161...`) for these joins
   and validates numeric IDs against runtime GameInfoTypes. Additional DDS
   candidates come only from the declared eligible mounts through the own
   VFS/DDS loaders; differing candidate hashes are refused. Their identities
   are recorded in `sv-draw-ownership.json`, without changing C6a's envelope
   or vector expectations. Raw mip count zero retains the base level under
   the inherited C1 DDS contract. **Open:** which DATA/mount profile will
   A6's native T129 capture actually use? This local CL3 qualification does
   not establish native profile equivalence.
6. **Actual selection/click bridge.** The three bounded intents accept an
   explicit active-player/unit/turn identity and the exact current legal
   request. CL4 still needs to expose the authoritative C4 head selection;
   C6-INPUT-09 still needs the full strategic click/pick behavior. The
   isolated move experiment is not evidence that a native mouse gesture
   chooses that unit/command. City-label rectangle arithmetic cannot fill
   the missing hex hit geometry or selection provider.

The 26 command ABI gaps and four engine provider requests remain exactly the
ones in `sv-command-map.json`. Native conformance is NOT VERIFIED until A6;
schema validation, bounded vectors and stable own pixels are separate claims.
