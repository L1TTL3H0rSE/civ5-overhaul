# Keep unrevealed city ZOC out of player path previews

The ordinary native city ZOC check calls isEnemyCity before checking plot
visibility. On paired loaded owner copies, an unrevealed enemy city changes a
visible adjacent path's remaining movement from60 to0, exposing hidden state.

Apply this patch after vp_player_path_preview.patch. Use the existing native
SELECTIVE_ZOC pathfinder mode and exclude every nonvisible plot from its ZOC
sources. Visible ZOC is retained; ordinary mission execution still uses flags0.
The corrected preview returns60 in both controls through host and core.

The laboratory changes only copied gameplay databases to set
CORE_DELAYED_VISIBILITY=0, allowing the hidden-city variable to be controlled
without advancing a turn. It is not an organic event or a global fog proof.
Final host metadata reports1048834; tests and binary identities are listed in
stand/evidence/r12-owner-game.json. Baseline11/17 patch order is unchanged;
opt-in R12 totals12/20. This is local PR text; nothing was submitted upstream.
