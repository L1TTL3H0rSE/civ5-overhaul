# Proposed upstream fix: initialize and rebuild tile-yield trait flags

CvPlayerTraits::Reset never initializes m_bHasYieldFromTileCultureBomb, m_bHasYieldFromTileEarn or m_bHasYieldFromTilePurchase. InitPlayerTraits only assigns true for positive yield data. The legacy Austria save contains byte 116 for the first flag at decompressed offset 3019471. AMD64 stack/PDB evidence identifies CvPlayerTraits::Serialize, member offset 1856; all preceding game/map/team block boundaries match x86.

`host/vp_trait_yield_flags.patch` initializes all three caches in Reset. The three legacy wire bytes retain their positions and are consumed as unsigned bytes, avoiding undefined bool representations. At the end of Read, flags are rebuilt from the saved terrain yield arrays and the general earn/purchase yield arrays using the same >0 condition as InitPlayerTraits. No yields are changed; the derived cache now matches its inputs. Saving emits canonical bytes.

Native regression covers noncanonical cached bytes, exact consumption, empty/zero/negative/positive yield arrays, and a positive value at the last cell. Integrated gameplay/fixture results and all differences are recorded in `stand/evidence/r2-x64-play.json`. No x86 engine was launched; this is a local upstream proposal, not a submitted PR.
