# C4-SPROGRESS — HUD inventory and Meter defaults

ANALYST 14a. Computational family. The scope is the three progress classes
named in C4-PROGRESS-10/11; counts are declarations rather than live instances.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-SPROGRESS-01 | CORPUS | c4s-data.json screen_hud and m2_context_controls; M2 manifests; selected XML | Screen HUD declares ten Bars, five TextureBars and three Meters. The broader selected M2 context XML declares 37/29/8 respectively, across 22 files. Preserve type, attributes, hidden/template status and source path. One BuildMeter declaration can create several instances; counts do not certify visibility. |
| C4-SPROGRESS-02 | BINARY | UI-C4S-METER; UI-C4C-METER | Meter defaults p=q=0, primary white, ShadowAlpha=0.5, HasShadow off. XML Texture is shared by four half images; HasShadow enables shadow, Color supplies primary RGBA, ShadowAlpha supplies shadow alpha. ShadowColor is not read. Enabled shadow RGB copies primary RGB while alpha uses ShadowAlpha independently of primary alpha. |
| C4-SPROGRESS-03 | BINARY | UI-C4S-METER; C4-WIDGETS-13 | At ordinary initialization, h=roundAway(binary32(W/2)). Primary halves and enabled shadow halves have destination/source extent (h,H). Right placement is (h,0); primary right source origin is (h,0); shadow right source origin is (W/2,0). Left origins/placements are zero. Odd-width half rectangles can exceed control width by one. This is not final radial coverage. |
| C4-SPROGRESS-04 | BINARY | UI-C4S-METER; UI-C4C-METER; C4-WIDGETS-14 | Preserve separate absolute p/q radial states. At exactly represented 0,0.25,0.5,0.75,1: request right shadow when enabled, left shadow additionally if q>=0.5, right primary, left primary additionally if p>=0.5, then children. Branch opacity multiplies inherited opacity. A submitted half at p=0 need not emit pixels. |
| C4-SPROGRESS-05 | UNKNOWN | MEASURE-C4S-METER; C4-WIDGETS-15 | Complete radial shader transform, effective sampling, alpha coverage and compositing remain open. Observe ResearchMeter and both EndTurnTimeMeter variants at 0, half, 1 with both p/q and resource/shader identity; include odd width and post-init resize as separate cases. No new Meter raster PASS is supported. |

ResearchMeter and the two MPTurnPanel Meters supply ShadowColor in corpus,
but that attribute does not replace ShadowAlpha on this class. The fresh
static check agrees with C4c. C4s does not silently close C4-WIDGETS-15.
