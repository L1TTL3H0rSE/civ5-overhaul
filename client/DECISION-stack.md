# C3 stack decision — 10 October 2026

Choose **C++ / Win32 / D3D11, AMD64**, using the existing host toolchain.
Criterion: an offline build with no downloads, and a future shared process with
the x64 gamecore. This decision adds no framework or package dependency.

Measured on this machine: clang-cl 19.1.7 and lld-link; SDK 7.0's `d3d11.h`,
`dxgi.h`, x64 `d3d11.lib`/`dxgi.lib`; VC9 headers/import libraries in SDK
`Microsoft Visual Studio 9.0/Vc7`; installed AMD64 VC90 CRT 9.0.30729.9635.
`python client/build.py` compiles and links the independent executable offline.
The `--probe` process creates a hardware feature-level 11.0 device, swap chain,
and **3840×2160 physical client area**, records a **1920×1080 logical screen**
at scale 2, renders a colored rectangle, and reads the backbuffer into a PNG.
The probe's exact output and build commands/hashes are in ignored
`client/out/probe.json` and `client/out/build.json`; final hashes are recorded
in C3 evidence after the spike is complete.

SDK 7.0 lacks `d3dcompiler.h` and a compiler import library. The implementation
uses the SDK's compatible D3D10 blob/include declarations and resolves
`D3DCompile` from **the absolute System32 d3dcompiler_47.dll path**. It compiles
our short shader source at runtime. No game shader bytecode or binary is read.
LLVM's newer unwind termination hook forwards to the VC9 `std::terminate`.
Win32's default maximum tracking size had to be raised to preserve the required
client pixels on the current desktop; no game/window settings were changed.

The brief records that the offline Rust runtime has console/pipe windows-sys
features and no graphics crates. No Rust graphics build was attempted: C++
already meets both criteria and reuses the host ABI/toolchain directly. Later
Lua hosting uses the existing **our-host** Lua 5.1 DLL, not a Firaxis library.

This proves stack feasibility, not visual equivalence. Asset selection, native
blend/sampler details and reference pixels retain the C2 measurement gates.
The implementer has read only public contracts/catalogs, allowed project code
and toolchain inputs; no analyst artifacts or Firaxis executables/libraries.
