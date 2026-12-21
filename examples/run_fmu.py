"""Run the independent toy FMI 2.0 example or a trusted, compatible FMU."""
import argparse
import csv
import json
from pathlib import Path
from fmi_client import Cell, selected_fmu, validate_steps

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fmu",type=Path)
    p.add_argument("--input",default="current")
    p.add_argument("--output",default="voltage")
    p.add_argument("--steps",type=int,default=100)
    p.add_argument("--dt",type=float,default=0.1)
    p.add_argument("--current",type=float,default=1.0)
    p.add_argument("--csv",type=Path)
    p.add_argument("--check-fmi",action="store_true")
    a=p.parse_args()
    validate_steps(a.steps,a.dt,a.current)
    with selected_fmu(a.fmu) as path, Cell(path,a.input,a.output) as cell:
        print("Model:", "independent toy fixture (not BPX Compiler)" if a.fmu is None else "user-supplied FMU")
        if a.check_fmi:print(json.dumps(cell.check_interfaces(a.current,a.dt),indent=2))
        records=[(0.0,cell.voltage())]
        for i in range(a.steps):
            records.append(((i+1)*a.dt, cell.step(i*a.dt,a.dt,a.current)))
        if a.csv:
            with a.csv.open("w",newline="") as f:
                writer=csv.writer(f);writer.writerow(["time_s","voltage_v"]);writer.writerows(records)
        print(f"{a.steps} steps; final voltage {records[-1][1]:.9g} V")
if __name__=="__main__":main()
