import csv
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from examples.compare_voltage import compare
from examples.fmi_client import Cell,selected_fmu

ROOT=Path(__file__).resolve().parents[1]

class ReferenceExamples(unittest.TestCase):
    def test_trace_comparison(self):
        stats,_=compare(ROOT/"fixtures/synthetic-voltage.csv","time_s","reference_voltage_v","candidate_voltage_v",1000)
        self.assertEqual(stats["paired_samples"],4)
        self.assertAlmostEqual(stats["sample_rmse"],0.15,places=9)
        self.assertAlmostEqual(stats["sample_peak_absolute_error"],0.2,places=9)

    def test_trace_invalid_order_or_nonfinite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.csv"
            for body in ("0,1,1\n0,1,1\n","0,1,1\n1,2,nan\n"):
                p.write_text("t,a,b\n"+body)
                with self.assertRaises(ValueError):compare(p,"t","a","b")

    def test_toy_fmi_optional_contracts(self):
        with selected_fmu() as path,Cell(path) as cell:
            report=cell.check_interfaces()
            self.assertTrue(report["rollback"]["exact_replay"])
            self.assertEqual(report["rollback"]["absolute_difference_v"],0.0)
            self.assertLess(report["directional_derivative"]["absolute_difference"],1e-8)
            for i in range(100):v=cell.step(i*0.1,0.1,1)
            self.assertAlmostEqual(v,3.978,places=11)

    def test_instances_independent(self):
        with selected_fmu() as path,Cell(path) as one,Cell(path) as two:
            v1=one.step(0,1,2);v2=two.step(0,1,1)
            self.assertAlmostEqual(v1,3.9596,places=11)
            self.assertAlmostEqual(v2,3.9798,places=11)

    def test_cli_series_example(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"pack.csv"
            subprocess.run([sys.executable,str(ROOT/"examples/pack_cosimulation.py"),"--cells","16","--steps","100","--csv",str(out)],check=True,capture_output=True)
            with out.open() as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),101)
            self.assertAlmostEqual(float(rows[-1]["series_voltage_v"]),63.648,places=10)
