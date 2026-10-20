# S2a — S2 preparation without a stack choice

**DONE for steps 1–3 of the [C6i handoff](../spec/3d/c6i-handoff.md) as data and checks.** This is not a renderer:
there is no draw code, no D3D11/Bevy dependency and no S1d decision. Python stdlib plus the already installed NumPy.
No game, engine, native core or renderer is started. Installed game/mod files are only read.

| Step | Result |
|---|---|
| 1. World basis and map identity | C6h Z-up basis, odd-row parity, 166×118, no wrap; seven named anchors with loaded ground Z = `null`; one axis boundary. **111/111 vectors PASS** (c6h-world 66, c6h-pick3d 31, c6i owner_anchor 3 + source_height 11) |
| 2. Player knowledge | From the qualified CL5 T128 viewer-0 observation: **204 visible / 2800 hidden / 16584 unrevealed**, 0 UNKNOWN; 12/12 knowledge vectors PASS |
| 3. Symbols and candidate assets | IDs through the client `modded.db`: 0 ID errors; 5 terrain, 2 feature, 19 resource types; **253 candidates, 3 unresolved**; 31/31 catalog vectors PASS |

All 154 in-scope vectors are recomputed by this code (not a schema check), and fifteen mutated expectations must fail
(`test_s2a.py`). The remaining 172 C6h/C6i vectors belong to later S2 steps and are reported as not in scope, never PASS.

## Run

```powershell
python client/s2/test_s2a.py                                        # 10 tests, < 1 s
python client/s2/s2a.py --evidence stand/evidence/s2a-summary.json  # outputs + evidence
python client/tools/contract_vectors.py --suite c6h ; python client/tools/contract_vectors.py --suite c6i
```

`--install` / `--mods` override the installed-game and MODS paths (used read-only for the EuroGiant header and six
height-piece DDS red ranges). The inputs are copied once to `out/inputs/` and are refused if their SHA-256 differs
from the pin in `s2a.py`:

| Input | Source | SHA-256 |
|---|---|---|
| Viewer observation (v2, player 0, T128, initial) | `E:\civ5-cl9-20261016\host\work\cl5\r4-final-regressions-cl5-canonical\core\obs_initial_p0.json` | `132bc203…` |
| Its run record (PASS, byte-equal to the independent host) | `…\cl5-canonical\run.json` | `8231053f…` |
| Client DB | `E:\civ5-cl11-20261016\client-runtime\client\out\core\modded.db` | `91a08161…` |

`out/` is a junction to `E:\civ5-s2a-20261020\out` (ignored). Outputs are deterministic (two runs give the same hashes):

| File | Content |
|---|---|
| `world-basis.json` | basis (padded grid, raster, origin, extent, bounds, the three matrices), the seven anchors (Z `null`), the installed map header, axis matrices, pick-plane Z and anchor offsets |
| `knowledge-t128-p0.json` | identity (viewer, turn, map, wrap, save SHA, observation path/SHA/generation, producer run and its parity), context qualification, one `U/H/V/?` row per map row, and for every revealed plot the remembered owner/improvement/route plus `current` (visible only) |
| `assets-t128-p0.json` | DB identity, explicit art-continent request (`available: false`), DB vs C6i table differences, per-type tags/pieces/landmark rows/forest slots, the FXSXML closure of every candidate, both TerrainDef tables with every texture request, and the summary |

## Contract choices that a renderer must keep

- **Axes.** Everything stays native (x east, y north, z up, row vectors) up to `world.to_renderer(v, axes)`.
  `native-z-up` is identity and `y-up-rh` maps `(x,y,z) → (x,z,−y)`. Both are proper rotations, so winding and culling
  are unchanged and normals use the same matrix. Pick rays come back through `from_renderer` before `world_to_grid`.
  S1d selects the entry and must not add a second conversion anywhere else.
- **Z.** `grid_to_world` returns `(x, y, None, 1)`. The loaded ground is UNKNOWN until A6-C6I-SURFACE.
  `source_height` is raw-piece arithmetic and is not a plot height. Hover picks the flat Z=12 plane.
- **Knowledge.** Omitted plots count as `unrevealed` only in a qualified context; otherwise they are `UNKNOWN`.
  Hidden plots keep `current: null`, and `remembered_terrain/feature/resource` stay `null`. The resource is the
  team-qualified value only. River presence needs v2 with three booleans; flow is always `null`. No audit, snapshot,
  save census or unrestricted getter is read.
- **Assets.** These are candidates, not a draw list. No winner, variant, piece, forest slot or material row is chosen.
  Duplicate authored landmark rows map one-to-one onto catalog IDs. A DB row outside the C6i catalog keeps
  `catalog_row_id: null`.

## Waiting for S1d and later gates

- S1d: the stack, its entry in `AXES`, camera/viewport (C6-CAMERA3D, 44 vectors not run here) and the loader for the
  candidate files.
- S2 steps 4–9: surface/mesh (A6-C6I-SURFACE/MESH), materials/coast, water, rivers/roads, FOW/features. Their C6i vectors
  stay with those steps.
- Providers: art continent, hidden-plot history, river flow and lake status, and a live context qualification.
  See [s2a-open-questions.md](s2a-open-questions.md) (12 questions).

Evidence: [stand/evidence/s2a-summary.json](../../stand/evidence/s2a-summary.json) (input/output hashes, vector
results, summaries). Role 14a: only `client/spec` contracts/vectors, the observation and the client inputs were read.
No analysis artifacts were used.
