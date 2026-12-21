import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools.bpx_validate import inspect_document,load_json,validate

ROOT=Path(__file__).resolve().parents[1]

class LocalValidation(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads((ROOT/"fixtures/synthetic-bpx.json").read_text())

    def test_official_parser_valid_fixture(self):
        with patch("socket.socket.connect",side_effect=AssertionError("No network permitted")):
            report,code=validate(self.doc)
        self.assertEqual(code,0)
        self.assertEqual(report["schema_status"],"parser_valid")
        self.assertIn("separate model evaluation",report["compatibility"])

    def test_public_declarations_and_generic_advisories(self):
        neg=self.doc["Parameterisation"]["Negative electrode"]
        one=copy.deepcopy(neg)
        one["Diffusivity [m2.s-1]"]="1e-14*(1+x)"
        one["OCP hysteresis decay constant"]=0.01
        neg["Particle"]={"example a":one,"example b":copy.deepcopy(one)}
        neg["Porosity"]=1.2
        neg["Thickness"]=-1
        del neg["Thickness [m]"]
        self.doc["Parameterisation"]["User-defined"]={"example":{}}
        self.doc["Header"]["Title"]="Nonpublic title not copied into output"
        r=inspect_document(self.doc)
        self.assertTrue(any("multiple particle" in item for item in r["declarations"]))
        self.assertTrue(any("functional or tabulated" in item for item in r["declarations"]))
        self.assertTrue(any("hysteresis" in item for item in r["declarations"]))
        self.assertTrue(any("User-defined" in item for item in r["declarations"]))
        self.assertTrue(any("Outside [0, 1]" in item for item in r["advisories"]))
        self.assertTrue(any("unit-qualified" in item for item in r["advisories"]))
        self.assertNotIn("Nonpublic title",str(r))
        self.assertNotIn("example a",str(r))

    def test_invalid_parser(self):
        del self.doc["Parameterisation"]["Cell"]["Nominal cell capacity [A.h]"]
        r,code=validate(self.doc)
        self.assertEqual(code,1);self.assertEqual(r["schema_status"],"invalid")

    def test_new_version_fails_closed(self):
        for v in ("1.2","1.1.99","2.0"):
            self.doc["Header"]["BPX"]=v
            r,code=validate(self.doc)
            self.assertEqual(code,2)
            self.assertEqual(r["schema_status"],"version_not_verified_with_installed_parser")

    def test_caller_supplied_schema_structural_only(self):
        # Minimal synthetic schema exercises the external-schema mode, not BPX 1.2 conformance.
        self.doc["Header"]["BPX"]="1.2"
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"schema.json"
            p.write_text(json.dumps({"type":"object","required":["Header","Parameterisation"]}))
            r,code=validate(self.doc,p,"1.2")
            self.assertEqual(code,0);self.assertEqual(r["schema_status"],"structural_schema_valid")
            self.assertEqual(validate(self.doc,p,"1.1")[1],2)
            p.write_text(json.dumps({"$ref":"https://example.invalid/schema.json"}))
            with patch("socket.socket.connect",side_effect=AssertionError("No network permitted")):
                r,code=validate(self.doc,p,"1.2")
            self.assertEqual(code,2);self.assertEqual(r["schema_status"],"external_schema_reference_refused")

    def test_strict_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.json"
            for body in ('{"Header":{},"Header":{}}','{"bad":NaN}'):
                p.write_text(body)
                with self.assertRaises(ValueError):load_json(p)
