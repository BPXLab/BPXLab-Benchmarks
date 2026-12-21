"""Independent series-connected FMI instances driven by one prescribed current."""
import argparse
from contextlib import ExitStack
import csv
from pathlib import Path
from fmi_client import Cell,selected_fmu,validate_steps

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fmu",type=Path)
    p.add_argument("--input",default="current")
    p.add_argument("--output",default="voltage")
    p.add_argument("--cells",type=int,default=16)
    p.add_argument("--steps",type=int,default=100)
    p.add_argument("--dt",type=float,default=0.1)
    p.add_argument("--current",type=float,default=1.0)
    p.add_argument("--csv",type=Path)
    a=p.parse_args()
    validate_steps(a.steps,a.dt,a.current)
    if not 1<=a.cells<=128:raise ValueError("Choose 1–128 series instances")
    with selected_fmu(a.fmu) as path, ExitStack() as stack:
        cells=[stack.enter_context(Cell(path,a.input,a.output)) for _ in range(a.cells)]
        values=[c.voltage() for c in cells]
        records=[(0.0,sum(values),min(values),max(values))]
        for i in range(a.steps):
            values=[c.step(i*a.dt,a.dt,a.current) for c in cells]
            records.append(((i+1)*a.dt,sum(values),min(values),max(values)))
        if a.csv:
            with a.csv.open("w",newline="") as f:
                writer=csv.writer(f);writer.writerow(["time_s","series_voltage_v","min_cell_voltage_v","max_cell_voltage_v"]);writer.writerows(records)
        print("Model:", "independent toy fixture (not BPX Compiler)" if a.fmu is None else "user-supplied FMU")
        print(f"{a.cells} series instances; {a.steps} steps; final series voltage {records[-1][1]:.9g} V")
if __name__=="__main__":main()
