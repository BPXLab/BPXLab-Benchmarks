# FMI 2.0 Co-Simulation integration examples

The Python examples use [FMPy](https://github.com/CATIA-Systems/FMPy), an independent FMI importer. This repository demonstrates an FMI 2.0 Co-Simulation interface, not universal compatibility with every FMI version or platform.

## Run the fixture

```sh
python -m pip install -r requirements.txt
python examples/run_fmu.py --check-fmi --csv toy.csv
python examples/pack_cosimulation.py --cells 16 --csv toy-pack.csv
```

The default FMU is built on demand by a C compiler from `fixtures/toy-cell`. It is a deliberately simple synthetic signal model with arbitrary constants, no physical cell parameters and no predictive value. It tests importer lifecycle, Real-variable exchange, independent instances and optional interfaces. Output files are local. A standalone build requires Linux x86-64, Python and a C compiler.

## Use a reviewed partner FMU

Only use binaries from a trusted supplier. FMI binaries execute native code on the host; this example is not a sandbox. Follow the accompanying model's operating requirements and integration guide.

```sh
python examples/run_fmu.py --fmu path/to/approved.fmu \
  --input current --output voltage --steps 100 --dt 0.1 --current 1 \
  --check-fmi --csv run.csv
```

Set actual variable names from the model description; the example expects a Real input in A and Real output in V, and requires valid initialization with zero current. Verify units, sign conventions, operating bounds and communication step with the delivered model documentation. Other parameters, outputs, initialization and errors may require additional handling.

The optional check tests rollback if advertised and compares a current-to-voltage directional derivative with a central difference at the same initialized state, when both interfaces are advertised. It reports differences; this is a diagnostic, not a general acceptance criterion. The series example sends the same prescribed current to independent instances and sums voltages; it does not implement parallel-current redistribution or thermal coupling.

Verified model examples and production platform availability depend on the evaluation deliverable. [Request a private model evaluation](https://bpxlab.io/model-evaluation/) to discuss FMI target, signals, initialization, and timing.
