import csv
import json
from pathlib import Path
import unittest
from tools import catalog

class CatalogTests(unittest.TestCase):
    def test_all_models_and_profiles(self):
        models=catalog.load()
        self.assertEqual(len(models),15)
        self.assertEqual(len({m["id"] for m in models}),15)
        for m in models:
            self.assertEqual({p["id"] for p in m["profiles"]},{"dynamic","wltp"})
            self.assertTrue(0<m["compact"]<m["full"])
            for p in m["profiles"]:
                self.assertGreater(p["fullS"],p["compactS"])
                self.assertGreater(p["speedup"],1)
                self.assertLessEqual(p["duration"],p["requestedDuration"])
                self.assertLessEqual(p["fidelityDuration"],p["requestedDuration"])
                self.assertEqual(set(p["errors"]),set(catalog.METRICS))
                self.assertEqual("initFullMs" in p,p["timingBasis"]=="total")
                self.assertEqual("initCompactMs" in p,p["timingBasis"]=="total")

    def test_derived_files_exact(self):
        self.assertEqual((catalog.DATA/"performance.csv").read_text(),catalog.csv_text())
        self.assertEqual((catalog.ROOT/"assets"/"performance-comparison.svg").read_text(),catalog.svg_text())
        with (catalog.DATA/"performance.csv").open(newline="") as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),30)
        self.assertEqual(sum(r["timing_basis"]=="total" for r in rows),4)
        self.assertEqual(sum(r["timing_basis"]=="execution" for r in rows),26)

    def test_sources_cover_catalog(self):
        source=json.loads((catalog.DATA/"sources.json").read_text())
        self.assertEqual(set(source),{m["id"] for m in catalog.load()})
        for s in source.values():
            self.assertEqual(set(s),{"name","url","input"})
            self.assertTrue(s["url"].startswith("https://"))

    def test_mission_scope(self):
        with (catalog.DATA/"mission-electrolyte.csv").open() as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),69)
        self.assertEqual(set(rows[0]),{"time_s","compiler_initial_min_electrolyte_mol_m3","full_dfn_min_electrolyte_mol_m3"})
        t=[float(r["time_s"]) for r in rows]
        self.assertEqual(t[0],0)
        self.assertEqual(t[-1],970.234)
        self.assertTrue(all(a<b for a,b in zip(t,t[1:])))
        for key in ("compiler_initial_min_electrolyte_mol_m3","full_dfn_min_electrolyte_mol_m3"):
            self.assertEqual(next(float(r["time_s"]) for r in rows if float(r[key])<500),7)

    def test_pack_comparisons(self):
        with (catalog.DATA/"pack-model-comparisons.csv").open(newline="") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),55)
        names={"BPX Compiler (with verification where needed)","BPX Compiler (initial simulation)","Composite SPMe","Full DFN","2RC ECM"}
        cases={r["case"] for r in rows}
        self.assertEqual(len(cases),11)
        for case in cases:
            group=[r for r in rows if r["case"]==case]
            self.assertEqual({r["model"] for r in group},names)
            self.assertEqual(len(group),5)
            self.assertTrue(all(float(r["execution_time_s"])>0 for r in group))
            for r in group:
                if r["model"]=="2RC ECM":
                    self.assertEqual(r["minimum_electrolyte_mol_m3"],"")
                    self.assertEqual(r["study_decision"],"Voltage only · not assessed")
                else:
                    self.assertGreater(float(r["minimum_electrolyte_mol_m3"]),0)


    def test_single_cell_comparisons(self):
        q=json.loads((catalog.DATA/"single-cell-model-comparisons.json").read_text())
        rows=q["rows"]
        self.assertEqual(len(rows),30)
        self.assertEqual({(r["id"],r["profile"]) for r in rows},{(m["id"],p["id"]) for m in catalog.load() for p in m["profiles"]})
        for r in rows:
            self.assertEqual(set(r["results"]),{"BPX","DFN","DFN_AOT","SPMe","full"})
            for v in r["results"].values():
                if v["status"]=="measured":
                    self.assertAlmostEqual(v["hotS"],sum(v["repeatS"])/2,places=7)
                    self.assertGreater(v["firstS"],0)
                    if v["matched"]:
                        self.assertEqual(v["endS"],r["duration"])
                        self.assertEqual(v["sharedS"],r["duration"])
                        self.assertGreaterEqual(v["voltageRmseMv"],0)
                else:
                    self.assertEqual(v["status"],"unavailable")
                    self.assertTrue(v["reason"])
                    self.assertNotIn("hotS",v)
