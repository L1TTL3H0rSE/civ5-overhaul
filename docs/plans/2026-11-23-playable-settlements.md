# Visible settlements in playable 3D

Status: `active`. On `058971a` the map uses one small pyramid at each visible city. On the accepted Rome frame the original banner covers most of that marker.

Replace the marker with recognizable houses on the real tile surface. The artwork belongs to the client. Use current visibility and the existing city fact, and keep the original banner, selection, unit markers, fog and camera. A visible forest on a city tile should remain distinguishable.

The renderer owner implements the geometry in the shared Play3D mesh. The coordinator supplies a public coastal and hillside scene, bundles it with the preview and prepares the handoff. Iterate in the preview at playable zoom. Check the Rome scene and a wooded hillside city, terrain grounding, fog and picking. Independent review covers the visible result and shared renderer consumers.

For game acceptance, inspect the untouched starting frame with the original Rome banner and verify that the town is visible around it. Check the existing real city-selection path once on the consolidated candidate. Use the previously accepted forest build for ordinary play until this integration is verified.

The preview at `e850393` draws four buildings with pitched roofs per visible city. Their walls meet the terrain triangles at all four corners. The wooded hillside keeps a tree at the edge of the settlement. Both Roman and synthetic scenes retain their previous ground picking. The Rome scene contains four visible cities. In the second iteration the taller building moved to the near right and the houses turned to expose their side walls. Against the recorded Rome interface, the predicted number of distinguishable town pixels in the same crop rose from 2,082 to 3,191. This comparison uses the previous game HUD over preview geometry. The actual candidate frame is still required.

The independently reviewed preview is in `E:/civ5-overnight-20261123/settlements-preview/app`. Open the settlements shortcut for the public sample or the Rome shortcut for the locally exported T130 scene. The review covers the source, five captured views and unchanged ground picking. See `E:/civ5-overnight-20261123/settlements-game22/qualification/independent-source-review.json`.
