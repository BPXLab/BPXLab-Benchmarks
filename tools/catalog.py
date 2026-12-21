"""Read the published comparison snapshot and produce deterministic derived views."""
import csv
import hashlib
import html
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks"
METRICS = {
    "voltageRmseMv":"voltage_rmse_mv", "voltagePeakMv":"voltage_peak_mv",
    "surfacePct":"surface_error_pct", "electrolytePeak":"electrolyte_min_error_mol_m3",
    "heatPct":"relative_peak_heat_error_pct", "temperaturePeakK":"peak_temperature_difference_k",
    "inventoryAh":"lithium_inventory_drift_ah", "cutoffGapS":"cutoff_time_difference_s",
}

def load():
    return json.loads((DATA / "model-catalog.json").read_text())["models"]

def rows():
    sources = json.loads((DATA / "sources.json").read_text())
    for m in load():
        for p in m["profiles"]:
            yield {
                "model_id": m["id"], "model": m["label"], "physics": m["physics"],
                "source": sources[m["id"]]["name"], "source_url": sources[m["id"]]["url"],
                "full_coordinates": m["full"], "compact_coordinates": m["compact"],
                "reduction_pct": round(100*(1-m["compact"]/m["full"]), 6),
                "profile": p["id"], "requested_duration_s": p["requestedDuration"],
                "matched_timing_duration_s": p["duration"], "fidelity_duration_s": p["fidelityDuration"],
                "timing_basis": p["timingBasis"], "paired_speedup": p["speedup"],
                "full_median_s": p["fullS"], "compiler_median_s": p["compactS"],
                "full_initialization_ms": p.get("initFullMs", ""),
                "compiler_initialization_ms": p.get("initCompactMs", ""),
                **{label: p["errors"][key] for key, label in METRICS.items()},
            }

def csv_text():
    records = list(rows())
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return out.getvalue()

def svg_text():
    models=load()
    width=1000
    # Two distinct timing groups; never place incomparable observations on a shared ranking.
    groups=[("execution","Execution only"),("total","Initialization-inclusive")]
    selected=[(heading, [m for m in models if m["profiles"][0]["timingBasis"]==basis]) for basis,heading in groups]
    height=95+sum(56+41*len(ms) for _,ms in selected)+42
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">BPXLab benchmarked cell models</title><desc id="desc">Paired acceleration compared with equally compiled full DFN, grouped by timing basis. Two workload bars per model.</desc>',
        '<rect width="100%" height="100%" rx="14" fill="#ffffff"/>',
        '<g font-family="system-ui,Arial,sans-serif" fill="#122238">',
        '<text x="28" y="38" font-size="25" font-weight="650">Matched DFN acceleration</text>',
        '<text x="28" y="63" font-size="13" fill="#54657a">Median paired runtime ratios; actual operating durations are listed in performance.csv</text>',
        '<rect x="736" y="25" width="12" height="12" fill="#1760d8"/><text x="755" y="36" font-size="13">Dynamic</text>',
        '<rect x="842" y="25" width="12" height="12" fill="#7096bf"/><text x="861" y="36" font-size="13">WLTP</text>']
    y=100
    for heading,ms in selected:
        max_value=max(p["speedup"] for m in ms for p in m["profiles"])
        step=10 if max_value>20 else 2
        axis=step*(int(max_value/step)+1)
        parts.append(f'<text x="28" y="{y}" font-size="17" font-weight="650">{heading}</text>')
        parts.append(f'<text x="770" y="{y}" text-anchor="end" font-size="12" fill="#54657a">Scale: 0–{axis}×</text>')
        y+=26
        for m in ms:
            parts.append(f'<text x="28" y="{y+11}" font-size="13">{html.escape(m["label"])}</text>')
            for i,p in enumerate(m["profiles"]):
                val=p["speedup"]; w=530*val/axis; yy=y-3+i*15
                color="#1760d8" if p["id"]=="dynamic" else "#7096bf"
                parts.append(f'<rect x="212" y="{yy}" width="{w:.1f}" height="11" rx="3" fill="{color}"/>')
                parts.append(f'<text x="{224+w:.1f}" y="{yy+10}" font-size="11">{val:.2f}×</text>')
            y+=41
        y+=30
    parts.extend([f'<text x="28" y="{height-23}" font-size="12" fill="#54657a">Numerical comparisons; not measured-cell performance or a universal speed guarantee.</text>', '</g></svg>'])
    return "\n".join(parts)+"\n"

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check derived files have not drifted")
    args=parser.parse_args()
    outputs={DATA/"performance.csv":csv_text(),ROOT/"assets"/"performance-comparison.svg":svg_text()}
    for path,content in outputs.items():
        if args.check:
            if path.read_text()!=content: raise SystemExit(f"Regenerate {path.name} with python tools/catalog.py")
        else: path.write_text(content)
    print(f"{len(load())} model inputs, {len(list(rows()))} paired comparisons")
    print("Catalog SHA-256:", hashlib.sha256((DATA/"model-catalog.json").read_bytes()).hexdigest())

if __name__=="__main__":
    main()
