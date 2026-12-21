"""Summarize the checked comparison catalog, grouping different timing bases."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.catalog import rows

def main():
    records=list(rows())
    for basis in ("execution","total"):
        subset=[r for r in records if r["timing_basis"]==basis]
        print(f"\n{basis}: {len(subset)} matched comparisons")
        print(f"  Paired acceleration: {min(r['paired_speedup'] for r in subset):.2f}–{max(r['paired_speedup'] for r in subset):.2f}x")
        print(f"  Coordinate reduction: {min(r['reduction_pct'] for r in subset):.1f}–{max(r['reduction_pct'] for r in subset):.1f}%")
        print(f"  Native DFN voltage RMSE: {min(r['voltage_rmse_mv'] for r in subset):.3f}–{max(r['voltage_rmse_mv'] for r in subset):.3f} mV")
    print("\nRecorded workloads only. Runtime against equally compiled full DFN; fidelity against native DFN.")
if __name__=="__main__": main()
