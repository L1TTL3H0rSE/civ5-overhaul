# C6-PICK3D — C6h normal 3D hover

Computational family; ANALYST 14a. This is the normal main-view hover producer,
not C6-PICK's strategic artwork test and not the editor's terrain raycaster.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-PICK3D-01 | BINARY | UI-C6H-PICK-PLANE; independent camera-drag plane | For supplied normalized cursor (nx,ny), unproject (nx,ny,0) and (nx,ny,1) through the supplied V/P, with identity world and no viewport remapping at this call. Intersect their line with Z=60*sz=12. Use t=(12-Az)/(Bz-Az) and hit=A+t*(B-A); the inspected path does not test a terrain mesh. This is an infinite-line operation, not a contracted positive-t ray rejection. Require distinct endpoint Z. |
| C6-PICK3D-02 | BINARY | UI-C6H-PICK-PLANE; UI-C6H-BASIS | Convert hit XY to raster ((ox+X)/sx,(oy+Y)/sy), supply raster z=0,w=1 and apply the forward matrix that enforces q+r+s=0. Cube rounding and inverse orientation then give grid x=q+floor(r/2),y=r. Height of the hit does not enter this XY-to-plot stage. Raw out-of-map coordinates survive this producer. |
| C6-PICK3D-03 | BINARY | UI-C6H-PICK-ROUND | Round each finite cube component with halves away from zero. If rounded sum is nonzero, let residual be input-rounded when sum>0, otherwise rounded-input. Pick the smallest residual, with tie priority q then r then s, and replace that rounded component by minus the other two. This is not the SV nearest-artwork-centre tie rule. |
| C6-PICK3D-04 | BINARY | UI-C6H-PICK-STORE; C4-WORLDHUD-03 | Enabled normal-view updates compare oriented cube against prior cube. On change, inverse-orient/convert grid, narrow to signed16, store the pair before posting SerialEventMouseOverHex. Unchanged cube causes no new hover event; disabled updates retain previous state. This producer performs no core-map X wrap or Y rejection. UI.GetMouseOverHex reads the stored pair, not a fresh terrain query. |
| C6-PICK3D-05 | CORPUS | selected CP InGame.lua:142,169,202,262,289; selected PlotHelpManager.lua; C5 INPUT/COMMAND separation | Lua obtains a plot through Map.GetPlot(UI.GetMouseOverHex()) and branches on that result. Core lookup, reveal/visibility, command target and legality remain downstream. A geometrically chosen hover plot does not authorize a move, select a unit or bypass nil-plot checks. Preserve the existing C6 strategic and C5 command contracts. |
| C6-PICK3D-06 | UNKNOWN | MEASURE-C6H-PICK; MEASURE-C4L-WORLD-3D | Capture actual window-to-normalized cursor conversion, parallel/degenerate cases and tie/seam/outside-Y hover delivery in a single owner frame. Native behavior for singular matrices, nonfinite inputs and a parallel line is not replaced with an invented fallback. |

Integer/tie/store results are exact for bounded finite supplied inputs. World
inverse comparisons use the C6h 0.003 tolerance. Ray examples are deliberately
supplied matrices/endpoints; none records a native owner cursor capture.
