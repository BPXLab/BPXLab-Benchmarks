# Benchmark dataset

The catalog contains 15 model inputs, each with a long dynamic and WLTP operating profile. It is the comparison snapshot used by BPXLab's website. For each input, the compiled compact model and equally compiled full-resolution DFN model use the same parameter lineage. This is numerical evidence of model-compilation performance, not a physical-cell validation dataset.

## Methods and units

| CSV field | Meaning |
| --- | --- |
| model_id, model, physics, source, source_url | Model label, physics class and parameter-source attribution |
| full_coordinates, compact_coordinates | Number of model coordinates in the compared full and compact models |
| reduction_pct | 100 × (1 − compact/full) |
| profile | Long dynamic or WLTP workload |
| requested_duration_s | Nominal workload duration |
| matched_timing_duration_s | Actual common timed interval |
| fidelity_duration_s | Actual interval of the fidelity comparison |
| timing_basis | execution = execution only; total = initialization-inclusive |
| paired_speedup | Median paired runtime ratio, full / compact |
| full_median_s, compiler_median_s | Median absolute runtimes, in seconds |
| full_initialization_ms, compiler_initialization_ms | Median initialization times, when included in total timing; blank otherwise |
| voltage_rmse_mv, voltage_peak_mv | RMS and peak terminal voltage differences vs. native DFN |
| surface_error_pct | Relative surface concentration error |
| electrolyte_min_error_mol_m3 | Error in minimum electrolyte concentration |
| relative_peak_heat_error_pct | Relative peak heat error |
| peak_temperature_difference_k | Peak temperature difference |
| lithium_inventory_drift_ah | Lithium inventory drift |
| cutoff_time_difference_s | Cutoff time difference |

The reported paired speedup and the ratio of the two reported medians need not agree numerically. Ecker 2015 and P45B use initialization-inclusive measurements; the other model inputs use execution-only timings. A requested workload can terminate early at its operating cutoff; use the actual matched duration and fidelity duration for interpretation.

Runtime compares the compiled compact model with an equally compiled full-resolution DFN model on the same server. Error metrics use native DFN as the numerical reference. Timing and fidelity are workload- and implementation-specific; they do not imply universal performance, physical safety, or real-cell accuracy. Exact operating conditions and source attribution are linked through the website's model explorer.

The catalog JSON is authoritative; the CSV and SVG are deterministic views. Run `python tools/catalog.py --check` to detect drift. The [analysis example](../examples/analyze_benchmarks.py) separates timing groups.

## Additional trajectory: recorded mission

`mission-electrolyte.csv` contains 69 recorded time samples from the existing BPXLab flight demonstration, with the minimum electrolyte concentration in the initial compact simulation and full DFN comparison. The demonstration uses 200 identical five-cell modules driven by a recorded 970.234-second flight-current history; no heat transfer is assumed between modules. The aggregate sample set preserves endpoints, regularly spaced knots, the first crossing of the study threshold and minimum values. It omits cell-specific histories and the mission current input.

This is a downsampled application comparison, **not** one of the 30 single-cell catalog comparisons. Sample-based RMSE from the file is not equivalent to full-resolution time-weighted metrics. The concentration threshold is a study condition, not a safety limit. See the [recorded demonstration](https://bpxlab.io/showcase/#mission).

No parameter files, full trajectory archives or executable battery models are included. See [data terms](../DATA_TERMS.md).

## Recorded alternative-model pack comparisons

`pack-model-comparisons.csv` contains 55 model results across 11 recorded coupled-pack scenarios, comparing Composite SPMe, a two-RC equivalent circuit model, Full DFN and BPX Compiler before and after verification where needed. These scenario-level metrics are separate from the 30 single-cell timing comparisons. A blank concentration for the ECM means the quantity is not resolved: it is not a zero or a successful assessment. Study decisions use the recorded numerical operating limits, not validated physical safety limits. The times are for the specific implementations and scenarios shown, not a ranking of all implementations of each model family.

Explore these comparisons at [BPXLab Evidence](https://bpxlab.io/benchmarks/#alternative-models).

## Source-matched single-cell comparison with SPMe and native DFN

`single-cell-model-comparisons.json` contains the complete 15-input, two-profile comparison matrix. Each row includes five implementation outcomes: `BPX` (BPX Compiler), `DFN` (native PyBaMM DFN), `DFN_AOT` (native DFN with optional IDAKLU ahead-of-time compilation), `SPMe` (native single-particle model with electrolyte), and `full` (equally compiled full-resolution DFN). All use the same parameter lineage, initial charge, temperature and current histories. Native solver tolerances are relative 2e-7 and absolute 2e-9; SPMe uses its own default discretization and retains source-declared options. The two Hebenbrock WLTP tests use the matched prefixes shown in the catalog.

| Field | Meaning |
| --- | --- |
| id, profile, duration, requestedDuration | Catalog identifier, workload and actual tested / nominal seconds |
| version | PyBaMM version |
| status, reason | Measured or unavailable, with the reason for unavailable rows |
| states | Coordinates reported by each implementation; bookkeeping coordinates can differ |
| buildS | Native model processing/discretization wall time; precompiled models are already built |
| firstS | First run elapsed time, including native solver setup and AOT where enabled |
| repeatS, hotS | Two repeated elapsed runs and their median |
| endS, sharedS, matched | Actual end, shared comparison duration, and whether the requested test interval was completed against native DFN |
| voltageRmseMv, voltagePeakMv | Voltage RMS and peak errors on a shared one-second observation grid |
| electrolytePeak, minElectrolyte | Peak difference in minimum electrolyte concentration vs. native DFN, and observed minimum, mol/m³ |
| repeatVoltagePeakMv | Maximum observed voltage difference between repeats |

Native elapsed times include voltage and minimum-electrolyte extraction; the compiled elapsed times include initialization and complete output trace. Offline binary generation and archive staging are outside runtime. The four base implementations of each profile were pinned to one physical CPU core. AOT controls used the corresponding base worker’s socket except for two Prada controls on the other physical socket of the same CPU model. Shared-host activity was not excluded. A first-run comparison excludes native build time; build-plus-first includes it. Timing ratios must be computed only where both compared implementations have matched complete support. A shorter simulation or an unavailable implementation is not a timing win. The voltage comparison is numerical fidelity to native DFN, not physical-cell accuracy. These timings are distinct from the original paired catalog and the recorded coupled-pack comparisons.

Explore the [single-cell comparison](https://bpxlab.io/benchmarks/#competitive).
