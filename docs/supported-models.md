# Benchmark physics and scope

The [catalog](../benchmarks/model-catalog.json) contains measured computational comparisons for standard DFN, nonlinear solid diffusion, and composite hysteretic DFN model inputs. It records both operating profiles, coordinate counts and numerical fidelity.

Parameter inputs represented include BPX and other published electrochemical parameterizations. The [source list](../benchmarks/sources.json) identifies each lineage. This is evidence for the listed model inputs rather than a promise to accept arbitrary parameter files. BPX 1.2 includes additional model definitions; schema recognition alone does not establish simulator support for 3D physics, concentrated-solution extensions, degradation, or any user-defined physics.

The compiled model and its reference must be assessed against the operating envelope and output requirements for the requested use. If a proposed model is not suitable for the evaluation, it should not be represented as a validated compact model. No comparison on this site establishes battery safety.

For input compatibility, thermal and degradation requirements, model platforms, and deliverable contracts, [request a model evaluation](https://bpxlab.io/model-evaluation/).
