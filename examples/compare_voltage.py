"""Compare paired columns on recorded time knots, with no model or network access."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics
import sys

def compare(path, time, reference, candidate, scale=1.0):
    t=[]; ref=[]; pred=[]
    with path.open(newline="",encoding="utf-8") as file:
        reader=csv.DictReader(file)
        if not reader.fieldnames or not {time,reference,candidate}.issubset(reader.fieldnames):
            raise ValueError("CSV must contain the selected paired columns")
        for row in reader:
            triple=[float(row[k]) for k in (time,reference,candidate)]
            if not all(map(math.isfinite,triple)): raise ValueError("Non-finite trace value")
            if t and triple[0]<=t[-1]: raise ValueError("Time samples must be strictly increasing")
            t.append(triple[0]);ref.append(triple[1]);pred.append(triple[2])
    if len(t)<2: raise ValueError("At least two paired samples are required")
    if not math.isfinite(scale) or scale<=0: raise ValueError("Scale must be positive and finite")
    errors=[(p-r)*scale for p,r in zip(pred,ref)]
    stats={"paired_samples":len(t),"start_s":t[0],"end_s":t[-1],
           "sample_rmse":math.sqrt(statistics.fmean(x*x for x in errors)),
           "sample_peak_absolute_error":max(map(abs,errors)),
           "sample_mean_error":statistics.fmean(errors)}
    return stats,(t,ref,pred)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("--time",default="time_s")
    parser.add_argument("--reference",default="reference_voltage_v")
    parser.add_argument("--candidate",default="candidate_voltage_v")
    parser.add_argument("--scale",type=float,default=1000,help="Use 1000 for V to mV; 1 for unchanged units")
    parser.add_argument("--unit",default="mV")
    parser.add_argument("--plot",type=Path,help="Optional PNG (requires matplotlib)")
    args=parser.parse_args()
    try:
        stats,(t,ref,pred)=compare(args.csv,args.time,args.reference,args.candidate,args.scale)
        stats["error_unit"]=args.unit
        if args.plot:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig,ax=plt.subplots(figsize=(9,4))
            ax.plot(t,ref,label=args.reference);ax.plot(t,pred,"--",label=args.candidate)
            ax.set_xlabel("Time (s)");ax.set_ylabel("Recorded value (input units)")
            ax.legend();fig.tight_layout();fig.savefig(args.plot,dpi=150);plt.close(fig)
        print(json.dumps(stats,indent=2))
    except (OSError,ValueError,KeyError,ImportError) as exc:
        print(f"Comparison not completed: {type(exc).__name__}",file=sys.stderr)
        return 1
    return 0
if __name__=="__main__": sys.exit(main())
