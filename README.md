# BPXLab Benchmarks

**Battery physics, compiled.** BPXLab is an independent commercial battery-model compilation toolchain. This companion repository contains benchmark evidence, reproducible analysis utilities and standard FMI integration examples. It is not the compiler or a downloadable simulation engine.

[BPXLab](https://bpxlab.io/) · [Benchmark explorer](https://bpxlab.io/benchmarks/) · [Workbench](https://bpxlab.io/evaluate/) · [Request a model evaluation](https://bpxlab.io/model-evaluation/)

## Benchmark results

| 15 model inputs | 30 matched comparisons | 50.2–87.8% coordinate reduction |
| :--- | :--- | :--- |

| Timing basis | Paired acceleration vs. equally compiled full DFN | Comparisons |
| :--- | :--- | ---: |
| Execution only | 2.41–82.60× | 26 |
| Initialization-inclusive | 5.10–9.14× | 4 |

![Matched DFN execution acceleration, grouped by timing basis](assets/performance-comparison.svg)

All values are workload-specific. Physical fidelity is compared with native DFN simulation, not with laboratory observations; results are not a guarantee for other inputs. The [methodology](benchmarks/README.md) explains the two baselines, actual test durations, and distinct runtime statistics.

### Independent timing comparison: SPMe and DFN

15 inputs × two profiles × five implementations = **150 measurements**. Median repeated runtime ratios (comparator ÷ BPX Compiler):

| Comparator | Long dynamic | WLTP |
| :--- | ---: | ---: |
| Native SPMe | 0.59× | 17.41× (10 matched) |
| Native DFN | 5.13× | 69.09× |
| Native DFN (AOT) | 4.82× | 60.98× |
| Compiled full DFN | 24.28× | 23.83× |

BPX completed all 30 tested intervals; five SPMe WLTP simulations ended early and are excluded from matched-duration timing ratios. Across 25 matched SPMe comparisons, BPX had 7.0× lower median voltage RMSE and 12.1× lower median minimum-electrolyte peak error against native DFN. Native SPMe was faster on 10 of 15 long dynamic profiles. These results are distinct from the paired acceleration chart above and are numerical agreement, not measured-cell validation.

[Explore the interactive comparison](https://bpxlab.io/benchmarks/#competitive) · [Download all 30 profiles](benchmarks/single-cell-model-comparisons.json) · [11 recorded coupled-pack scenarios](benchmarks/pack-model-comparisons.csv)

## Run something locally

Python 3.11–3.12 recommended. Analysis scripts use the standard library; the optional interface examples use the pinned dependency versions. For the default toy FMI fixture, use Linux x86-64 and a C compiler.

```sh
python examples/analyze_benchmarks.py
python examples/compare_voltage.py fixtures/synthetic-voltage.csv

python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/bpx_validate.py fixtures/synthetic-bpx.json
python examples/run_fmu.py --check-fmi
python examples/pack_cosimulation.py --cells 16
```

The last two commands build and run an **independent synthetic test fixture** from the source in this repository. It is not a BPXLab-generated model, and its output is not battery-validation evidence. The example verifies data exchange, instance handling, rollback and a directional derivative where advertised.

The [local BPX review tool](docs/bpx-validation.md) checks schema and public model declarations without uploading files. Schema validity is not compilation compatibility.

## Inspect the evidence

- [Model catalog](benchmarks/model-catalog.json): the same comparison snapshot used by the website.
- [Performance CSV](benchmarks/performance.csv): analysis-ready rows with separate timing and fidelity durations, reference identifiers and error metrics.
- [Five-way single-cell comparisons](benchmarks/single-cell-model-comparisons.json): 150 measurements with setup, first and repeated timing, duration support and errors.
- [Coupled-pack comparisons](benchmarks/pack-model-comparisons.csv): 55 results across 11 scenarios, including verification where required.
- [Parameter-source attribution](benchmarks/sources.json): links to the original sources; parameter files are not included.
- [Recorded mission concentration comparison](benchmarks/mission-electrolyte.csv): downsampled aggregate curves for a 1,000-cell repeated-module demonstration, not single-cell benchmark traces.
- [Benchmark methodology and data dictionary](benchmarks/README.md).

Inspect the mission comparison directly:

```sh
python examples/compare_voltage.py benchmarks/mission-electrolyte.csv \
  --reference full_dfn_min_electrolyte_mol_m3 \
  --candidate compiler_initial_min_electrolyte_mol_m3 \
  --scale 1 --unit mol/m3
```

Each reported error is for the selected samples. For an optional plot, install matplotlib and append `--plot mission.png`.

## Integrate with your own environment

- [FMI 2.0 Co-Simulation guide](docs/fmi-integration.md)
- [Supported benchmark physics and scope](docs/supported-models.md)
- [Private model evaluation](docs/evaluation.md)

Production compilation and BPXLab-generated executables are available through reviewed evaluations, not this repository. Use only trusted FMUs and the interface specified in their accompanying documentation.

BPXLab is independent of, and not affiliated with, the Faraday Institution or the official [BPX standard](https://bpxstandard.com/). FMI is a Modelica Association Project. References to external projects identify standards and model sources, not endorsements.

Code examples and the synthetic fixture have a separate [code license](LICENSE). See [data terms](DATA_TERMS.md) for the benchmark materials and source-specific terms.
