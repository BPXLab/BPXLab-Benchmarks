# Local BPX document review

The [BPX standard](https://bpxstandard.com/) defines a common representation for battery model parameterizations. BPXLab is an independent commercial toolchain.

```sh
python -m pip install -r requirements.txt
python tools/bpx_validate.py path/to/cell.json
```

The utility reads JSON locally, does not send a network request or upload a file, and does not echo parameter values or arbitrary input field names. It checks duplicate keys, size and JSON syntax, then delegates known BPX 1.1 documents to the official `bpx` parser. It summarizes public declarations of the model type, multiple particle phases, functional/tabular solid diffusivity, hysteresis, user-defined or additional physics. It also flags selected unit-qualified fields, nonpositive dimensional quantities, fractional fields outside [0,1], and reversed bounds. These are generic data hygiene checks, not numerical feasibility or model admission rules.

BPX 1.2 introduces additional model capabilities. The pinned official parser (`bpx==1.1.1`) is used only for BPX 1.1, 1.1.0 and 1.1.1 documents. For 1.2, obtain the official version-matched self-contained JSON schema from the [BPX project](https://github.com/FaradayInstitution/BPX) or its official download distribution, and provide the local file explicitly:

```sh
python tools/bpx_validate.py path/to/cell.json \
  --schema path/to/official-bpx-1.2.schema.json --schema-version 1.2
```

This mode checks the caller-supplied schema structurally and does not imply additional parser semantic checks. External schema references are rejected; no schema is downloaded by the tool. Always verify the schema's origin and version yourself. Without a version-matched schema, the tool reports declarations and returns an unverified status rather than silently treating 1.2 as 1.1. The utility does not validate physics, evaluate functions independently, or execute parameter scripts.

| Exit code | Meaning |
| --- | --- |
| 0 | Known parser accepted, or caller-supplied schema structurally accepted |
| 1 | Invalid input or schema validation failure |
| 2 | Validation unavailable or version not verified |

Reports always say that compatibility requires a separate evaluation. A valid document can still be incompatible with a particular simulator or requested operating condition. Never submit confidential parameters to a public issue. [Request a model evaluation](https://bpxlab.io/model-evaluation/) for an appropriate private review.
