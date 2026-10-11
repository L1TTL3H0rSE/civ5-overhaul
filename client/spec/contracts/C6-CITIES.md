# C6-CITIES — C6e base art, native labels and separate EUI banners

ANALYST under 14a. Sources: [provenance](../c6e-provenance.md).
Geometry uses C6-TERRAIN camera notation. A known city instance is a provider
input, not permission to inspect current hidden cities.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-CITIES-01 | BINARY | UI-C6E-CITY-BASE; UI-C6E-CITY-ART | A qualified non-sentinel city cache key emits the fixed SV_Ancient_Africa_Large_City.dds as a 256x256 ordinary RGBA quad at C-(128,128)+D. The inspected normal base consumer does not vary size/art by population, capital, civilization or era. No city key emits no base. This is strategic base art, not a 3D city layout. |
| C6-CITIES-02 | BINARY | UI-C6E-CITY-LABEL-DRAW; UI-C6E-CITY-LABEL-SHADER | With qualified native text metrics (tw,th), label center is screen(C+D). The backdrop is (tw+6,2*th) screen pixels at center-((tw+6)/2,th); text starts at center-(tw/2,th/2). These dimensions stay constant under map zoom. Backdrop RGB is palette B, alpha=.8. The stored city hit rectangle is the backdrop rectangle. No label collision/avoidance step occurs in this bounded draw consumer; that is not proof of all UI clipping behavior. |
| C6-CITIES-03 | BINARY | UI-C6E-CITY-POLICY; UI-C6E-CITY-TEXT-PROVIDER | The native label provider formats the localized uppercase city name and population through its localization formatter. This path is separate from EUI CityName/CityPopulation controls. The inspected base/label draw path has no capital-dependent art or population-dependent base scale. Exact native text metrics/font/style and the restored native-label versus EUI-banner policy remain rule 06. |
| C6-CITIES-04 | BINARY | UI-C6E-CITY-LABEL-DRAW; UI-C6E-CITY-HEALTH-SHADER | For health<float32(.999), a native city health bar is 75x8 screen pixels, centered horizontally at the label center and directly above the backdrop (top=center.y-th-8). Colors use the same .66/.33 thresholds as unit health. Bar samples with u>health are opaque black; others use the opaque health color. This city bar is horizontal, unlike the unit bar. |
| C6-CITIES-05 | CORPUS | selected EUI CityBannerManager.lua:998-1010,1072-1085,1667-1680; CityBannerManager.xml WorldAnchor | CityBanners are shown when showCityBanners or not strategic; separate strategic strike buttons show only in strategic with showCityBanners=false. The city banner capital marker shows for a capital that is not minor; original-capital marker shows for an original capital that is not currently capital. Population is the city getter's value; name is uppercase. Strike and ordinary banner use separate WorldAnchors. Do not bake these markers into the fixed strategic city DDS or duplicate a visible EUI banner with a native label. |
| C6-CITIES-06 | UNKNOWN | A6-C6E-CITIES | Resolve restored native-label/EUI-banner switching, exact native font/style/metrics/localized formatting, hit ordering against overlapping labels/HUD, and whether additional capital/size indicators arise outside the inspected base/label path. Capture one capital and noncapital with distinct populations at two zooms, with city banners off/on; preserve native and WorldAnchor draws separately, actual rectangles and input owner. Native hidden-city memory/name/population requires A6-C6E-FOG. |

Computational groups: `base`, `label`, `health` (ten each).
Provider groups: `native-text`, `banner` (three each).
Metrics in vectors are declared synthetic provider values, not measurements
of the owner's font. Screen tolerance is 0.00001; state/identity exact.
City base becomes drawable from qualified visible identity. A supplied-metric
native label can be laid out, while claiming the correct font or substituting
current hidden population remains outside this contract.
