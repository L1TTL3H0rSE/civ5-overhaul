# C3f implementer questions

14a implementer observations only. Contracts, vectors, the frozen 399-candidate
manifest and reference inputs remain unchanged. Reference pixels are measurement
data, never values used to choose implementation behavior.

## C3f-01 — actual source and Common-art registration

C2-LOAD-25/26 establishes BaseGame plus the selected UI set. The own profile
declares Expansion2 / PC and retains BaseGame/Common and Expansion2/Common
skins, with the existing priority/submount/import rules. Descriptor Common/Paks
is kept separate from the UI roots (LOAD-25/27). Its ordering remains a declared
profile assumption, not a new claim about native Common-art mount rank.

MEASURE-C2E-SOURCES remains required: capture the actual post-activation selected
set, eligible roots, Common FPK registration/override flags, stylesheet registry,
XML/Lua and texture/index winners. This task does not authorize that capture.

## C3f-02 — native output pipeline

C2-TEXTURE-13/14 and C2-SCALE-12/13 permit independent reference arithmetic.
They do not determine native BC1 decode precision, shader selection, blend,
sampler, target/sRGB conversion or final rounding. MEASURE-C2E-PIPELINE and
MEASURE-C2E-BC1 remain open. Do not change those stages toward the reference PNG.

After all 169 C2e vectors pass, the own stable P2 frame still measures max103,
RGB RMSE3.312340521442434 and 261563 pixels >2/255. The six separator regions
retain max7; the background-left region retains max3 at two pixels; logo
retains max103. All seven menu-label diagnostic offsets are zero. Which
actually bound native source/pipeline stages explain the residuals remains
unanswered; these measurements do not authorize choosing a decoder, blend or
gamma variant by its error. The independent BC1 reference helper is not used
by runtime decodeDds, and step 4/5/6 frames have the same SHA256.

## C3f-03 — provider frontier belongs to C2f

The two GAMECORE-exposure float32 color failures and the seven C3e incomplete
contexts retain their existing questions in c3e-open-questions.md. C3f does not
change provider behavior or their expected results/tolerance. Source-set changes
are measured through the real context ledger and must not be hidden as success.
