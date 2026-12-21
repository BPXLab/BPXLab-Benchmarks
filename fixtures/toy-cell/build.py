"""Generate an independent, Linux x86_64-only toy FMU in a local directory."""
from pathlib import Path
import argparse
import platform
import subprocess
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent

def build(output):
    import fmpy
    if platform.system()!="Linux" or platform.machine()!="x86_64":
        raise RuntimeError("The toy fixture builder requires Linux x86_64 and a C compiler")
    headers=Path(fmpy.__file__).parent/"c-code"
    if not (headers/"fmi2Functions.h").is_file():
        raise RuntimeError("FMPy FMI headers not found")
    output=Path(output).resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        library=Path(tmp)/"ToyCell.so"
        subprocess.run(["cc","-std=c99","-O2","-fPIC","-shared","-I",str(headers),str(HERE/"toy_cell.c"),"-o",str(library),"-lm"],check=True)
        with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(HERE/"modelDescription.xml","modelDescription.xml")
            archive.write(library,"binaries/linux64/ToyCell.so")
    return output

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=Path("build/ToyCell.fmu"))
    print(build(p.parse_args().output))
