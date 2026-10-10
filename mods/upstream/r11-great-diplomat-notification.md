# Supply the Great Diplomat resting-point notification argument

When a Great Diplomat completes its mission, `CvUnit::trade()` raises the minor's
resting point by `iRestingPointChange`. The owner's installed localization row
`TXT_KEY_NOTIFICATION_GREAT_DIPLOMAT` displays this as `{4_Num}`, but the call
passes only the unit name, influence and city-state name. The real owner T149
continuation reaches this with a Venetian Great Diplomat in Genoa and influence115;
the strict x64 localization adapter refuses the absent fourth argument.

Append the existing `iRestingPointChange` to that one notification. This changes
the notification text only: no mission eligibility, influence, resting-point
calculation, AI, RNG or save fields change. The adapter's missing-argument refusal
remains strict. This is a category3 legacy defect, not an accepted divergence.

Apply `host/vp_great_diplomat_notification.patch` after the existing 15 x64 patches
(after the 9 applicable patches for an x86 source apply check). Native validation
and exact before/after trace are recorded in `stand/evidence/r11-owner-game.json`.
Original-client/x86 execution is NOT RUN. This is local PR text; nothing is sent.
