# S1b C++ / D3D11

Isolated implementation of `client/spec/3d` profile S1-3D-v1.
S1a profile commit: `c6afea28ee8a86a26c857d3f87449d87f7fbbf91`.
Launch/main commit: `ce74fdd3809e373035731e5686d719703670c3b2`.

Work in progress; vectors and scene acceptance NOT RUN. Timing campaign belongs
to the separate paired S1d task. No stack decision follows from this task.

The target compiles `client/src/common.cpp` and `assets.cpp` read-only for the
existing JSON/XML/SHA, FPK and DDS facilities. No production M1 source is edited.
All generated files, logs and asset-derived outputs stay in ignored `out/`.
Build/run gates require 6144 MiB free commit and record 60-second waits.

Role 14a: only contracts, vectors, permitted client source and own loaders.
No analyst artifacts, Firaxis executable/library inspection, third-party Granny
reader source, game/engine launch, Computer Use, downloads, push or merge.
