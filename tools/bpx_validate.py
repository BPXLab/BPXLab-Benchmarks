"""Local, non-uploading BPX JSON review. Not a compiler or physics validator."""
import argparse
from importlib.metadata import version, PackageNotFoundError
import json
import math
from pathlib import Path
import re
import sys
import warnings

MAX_BYTES=16*1024*1024
ELECTRODES=("Negative electrode","Positive electrode")
HYSTERESIS=("OCP (delithiation) [V]","OCP (lithiation) [V]","OCP hysteresis decay constant")
POSITIVE_FIELDS=("Nominal cell capacity [A.h]","Reference temperature [K]","Thickness [m]",
                 "Particle radius [m]","Maximum concentration [mol.m-3]","Electrode area [m2]",
                 "Diffusivity [m2.s-1]","Conductivity [S.m-1]","Surface area per unit volume [m-1]")
FRACTIONS=("Porosity","Transport efficiency","Minimum stoichiometry","Maximum stoichiometry","Cation transference number")

def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result: raise ValueError("Duplicate JSON key")
        result[key]=value
    return result

def load_json(path):
    if path.stat().st_size>MAX_BYTES: raise ValueError("File exceeds local review size limit")
    def bad_constant(_):
        raise ValueError("Non-finite JSON number")
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique,parse_constant=bad_constant)

def obj(value): return value if isinstance(value,dict) else {}

def numeric(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)): return None
    return value if math.isfinite(value) else None

def nonscalar(value):
    if isinstance(value,dict): return True
    if isinstance(value,str):
        try: return not math.isfinite(float(value))
        except ValueError: return True
    return False

def walk_objects(value):
    if isinstance(value,dict):
        yield value
        for child in value.values(): yield from walk_objects(child)
    elif isinstance(value,list):
        for child in value: yield from walk_objects(child)

def inspect_document(document):
    """Classify public declarations, not inferred physics or admission rules."""
    header=obj(document.get("Header"))
    parameters=obj(document.get("Parameterisation"))
    model=str(header.get("Model",""))
    safe_model=model if model in ("DFN","SPM","SPMe","Partial","3D-DFN","DFN-3D") else "other/unspecified"
    ver=header.get("BPX")
    ver=ver if isinstance(ver,str) and re.fullmatch(r'\d+\.\d+(?:\.\d+)?',ver) else "unspecified"
    shapes=set()
    notes=set()
    for label in ELECTRODES:
        electrode=obj(parameters.get(label))
        if not electrode:
            notes.add(f"{label}: no electrode object")
            continue
        particles=obj(electrode.get("Particle"))
        phases=[obj(p) for p in particles.values()] if particles else [electrode]
        if len(phases)>1: shapes.add(f"{label}: multiple particle phases declared")
        for phase in phases:
            if nonscalar(phase.get("Diffusivity [m2.s-1]")):
                shapes.add(f"{label}: functional or tabulated solid diffusivity declared")
            if any(k in phase and phase[k] is not None for k in HYSTERESIS):
                shapes.add(f"{label}: hysteresis parameters declared")
    if safe_model=="DFN": shapes.add("DFN declared (dimensional scope requires review)")
    for node in walk_objects(document):
        for key in POSITIVE_FIELDS:
            if key in node:
                n=numeric(node[key])
                if n is not None and n<=0: notes.add(f"Nonpositive value: {key}")
            plain=key.split(" [")[0]
            if plain in node and key not in node:
                notes.add(f"Check unit-qualified BPX field: {key}")
        for key in FRACTIONS:
            n=numeric(node.get(key))
            if n is not None and not 0<=n<=1: notes.add(f"Outside [0, 1]: {key}")
        for lower,upper in [("Minimum stoichiometry","Maximum stoichiometry"),
                            ("Lower voltage cut-off [V]","Upper voltage cut-off [V]")]:
            a,b=numeric(node.get(lower)),numeric(node.get(upper))
            if a is not None and b is not None and a>=b:
                notes.add(f"Check ordering: {lower} / {upper}")
        for key in node:
            # Report categories only, not free-text names, values or model content.
            lowered=key.lower()
            if any(word in lowered for word in ("degradation","sei growth","lithium plating","concentrated solution","3d-dfn","3d dfn")):
                shapes.add("Additional physics or extension fields declared; manual review required")
        if node.get("User-defined"):
            shapes.add("User-defined extension declared; manual review required")
    if "3d" in model.lower():
        shapes.add("3D model declaration; manual review required")
    if not parameters: notes.add("Parameterisation object missing or empty")
    return {"declared_bpx_version":ver,"declared_model":safe_model,"declarations":sorted(shapes),
            "advisories":sorted(notes)}

def validate(document,schema_path=None,schema_version=None):
    report=inspect_document(document)
    declared=report["declared_bpx_version"]
    family=".".join(declared.split(".")[:2])
    try: parser_version=version("bpx")
    except PackageNotFoundError: parser_version=None
    report["installed_bpx_parser"]=parser_version
    report["schema_status"]="not_verified"
    report["schema_errors"]=0
    report["compatibility"]="Requires separate model evaluation; no compilation or physics validation performed."
    if declared=="unspecified":
        report["schema_status"]="invalid_header"
        return report,1
    if schema_path is not None:
        # Caller-supplied official schema; only self-contained local references are allowed.
        import jsonschema
        schema=load_json(schema_path)
        if not isinstance(schema,dict) or schema_version!=family:
            report["schema_status"]="schema_version_mismatch"
            return report,2
        for node in walk_objects(schema):
            for key in ("$ref","$dynamicRef","$recursiveRef"):
                if key in node and (not isinstance(node[key],str) or not node[key].startswith("#")):
                    report["schema_status"]="external_schema_reference_refused"
                    return report,2
        from referencing import Registry
        validator=jsonschema.validators.validator_for(schema)
        validator.check_schema(schema)
        errors=list(validator(schema,registry=Registry()).iter_errors(document))
        report["schema_errors"]=len(errors)
        report["schema_status"]="invalid" if errors else "structural_schema_valid"
        return report,1 if errors else 0
    if declared not in ("1.1","1.1.0","1.1.1") or parser_version!="1.1.1":
        report["schema_status"]="version_not_verified_with_installed_parser"
        report["advisories"].append("Use the official version-matched schema with --schema and --schema-version.")
        return report,2
    try:
        import bpx
        from pydantic import ValidationError
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # Use the already parsed document; do not execute user code or convert legacy input.
            bpx.parse_bpx_obj(document,convert_legacy=False)
        report["schema_status"]="parser_valid"
        return report,0
    except ValidationError as exc:
        report["schema_errors"]=exc.error_count()
        report["schema_status"]="invalid"
        return report,1
    except Exception:
        report["schema_status"]="parser_could_not_validate"
        return report,2

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",type=Path)
    parser.add_argument("--schema",type=Path,help="Optional locally saved official, self-contained JSON schema")
    parser.add_argument("--schema-version",choices=["1.1","1.2"],help="Version of the supplied schema")
    args=parser.parse_args()
    if bool(args.schema)!=bool(args.schema_version):
        parser.error("--schema and --schema-version must be used together")
    try:
        doc=load_json(args.file)
        if not isinstance(doc,dict): raise ValueError("Expected JSON object")
        report,code=validate(doc,args.schema,args.schema_version)
    except (ValueError,OSError,RecursionError):
        report={"schema_status":"unreadable_or_invalid_json","compatibility":"Not evaluated"}
        code=1
    except Exception:
        report={"schema_status":"validation_unavailable","compatibility":"Not evaluated"}
        code=2
    print(json.dumps(report,indent=2))
    return code

if __name__=="__main__": sys.exit(main())
