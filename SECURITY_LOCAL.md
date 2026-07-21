# Local security handling

LibreLane orchestrates EDA binaries and processes complex configuration,
Verilog, PDK, Tcl, macro, and artifact inputs. The reference fork and generated
flows are not a sandbox. Use a disposable, least-privileged environment without
production mounts or credentials for untrusted inputs. Review container/Nix
inputs and tool versions before use, pin all external artifacts, and do not
initialize submodules merely to inspect this boundary.

The local AI overlay creates an additional egress boundary. Never send
confidential RTL, layout, timing, DRC, constraints, PDK material, filesystem
paths, or customer identifiers to a model without explicit authorization and a
reviewed provider agreement. Treat model output as untrusted data, never as an
automatic tape-out or sign-off decision.

Upstream vulnerabilities should be reported through the upstream project's
published channels. Erol Akarsu is the recorded local fork custodian and is
responsible for assessing upstream patches against the pinned revision and for
local-overlay issues. If that responsibility is not actively staffed, keep the
fork non-operational or archive it.
