# C4b open questions

No unsupported runtime call was reached: execution stopped at the task's
mandatory Lua DLL identity gate before the first build or core load.

The build's default R10 Lua DLL and CL2 Lua DLL have different hashes.
The import-library hashes agree. The next action is a deployment decision:
explicitly use the private copied CL2 Lua library/DLL for the client and
repeat the identity check and M1 regression. No binary analysis is needed
to resolve this input mismatch.

All C4a measurement questions remain open. CL2's public ABI currently lacks
core-to-client event callback transport; no delivery or notification outcome
has been measured by C4b. No additional analyst rule is inferred here.
