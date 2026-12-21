"""FMI 2.0 co-simulation client for an explicit real current/voltage interface."""
from contextlib import contextmanager
from pathlib import Path
import importlib.util
import math
import tempfile
import uuid

ROOT=Path(__file__).resolve().parents[1]

@contextmanager
def selected_fmu(path=None):
    if path is not None:
        yield Path(path).resolve()
        return
    # The only default model is the independent synthetic fixture.
    spec=importlib.util.spec_from_file_location("toy_builder",ROOT/"fixtures"/"toy-cell"/"build.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory() as tmp:
        yield module.build(Path(tmp)/"ToyCell.fmu")

class Cell:
    def __init__(self,path,input_name="current",output_name="voltage"):
        self.path=path;self.input_name=input_name;self.output_name=output_name
        self.temp=None;self.fmu=None;self.instantiated=False;self.initialized=False

    def __enter__(self):
        from fmpy import read_model_description,extract
        from fmpy.fmi2 import FMU2Slave
        d=read_model_description(self.path,validate=True)
        if d.fmiVersion!="2.0" or d.coSimulation is None:
            raise ValueError("A verified FMI 2.0 Co-Simulation FMU is required")
        self.capabilities=d.coSimulation
        variables={v.name:v for v in d.modelVariables}
        current,voltage=variables.get(self.input_name),variables.get(self.output_name)
        if current is None or voltage is None or current.type!="Real" or voltage.type!="Real" or current.causality!="input" or voltage.causality!="output":
            raise ValueError("Choose an existing Real input and Real output in the supplied FMU")
        # Require explicit units where present; user must verify undocumented conventions.
        if current.unit not in (None,"A") or voltage.unit not in (None,"V"):
            raise ValueError("Example expects current in A and voltage in V")
        self.input=current.valueReference;self.output=voltage.valueReference
        self.temp=tempfile.TemporaryDirectory()
        try:
            extract(self.path,unzipdir=self.temp.name)
            self.fmu=FMU2Slave(guid=d.guid,modelIdentifier=d.coSimulation.modelIdentifier,
                unzipDirectory=self.temp.name,instanceName="cell_"+uuid.uuid4().hex)
            self.fmu.instantiate();self.instantiated=True
            self.fmu.setupExperiment(startTime=0.0)
            self.fmu.enterInitializationMode()
            self.fmu.setReal([self.input],[0.0])
            self.fmu.exitInitializationMode();self.initialized=True
            return self
        except Exception:
            self.__exit__(None,None,None)
            raise

    def __exit__(self,*_):
        try:
            if self.initialized:self.fmu.terminate()
        finally:
            try:
                if self.instantiated:self.fmu.freeInstance()
            finally:
                if self.temp:self.temp.cleanup()

    def set_current(self,current):
        if not math.isfinite(current):raise ValueError("Non-finite current")
        self.fmu.setReal([self.input],[current])

    def voltage(self):
        v=self.fmu.getReal([self.output])[0]
        if not math.isfinite(v):raise RuntimeError("Non-finite FMU output")
        return v

    def step(self,time,dt,current):
        self.set_current(current)
        self.fmu.doStep(currentCommunicationPoint=time,communicationStepSize=dt,
                         noSetFMUStatePriorToCurrentPoint=False)
        return self.voltage()

    def check_interfaces(self,current=1.0,dt=0.1):
        """Audit optional contracts from an initialized instance at time zero."""
        result={"rollback":"not advertised","directional_derivative":"not advertised"}
        if not self.capabilities.canGetAndSetFMUstate:
            if self.capabilities.providesDirectionalDerivative:result["directional_derivative"]="not tested (rollback unavailable)"
            return result
        self.set_current(current)
        state=self.fmu.getFMUstate()
        try:
            x=self.step(0.0,dt,current)
            self.fmu.setFMUstate(state)
            y=self.step(0.0,dt,current)
            result["rollback"]={"exact_replay":x==y,"absolute_difference_v":abs(x-y)}
            self.fmu.setFMUstate(state)
            if self.capabilities.providesDirectionalDerivative:
                tangent=self.fmu.getDirectionalDerivative([self.output],[self.input],[1.0])[0]
                # Compare derivatives at the same held state, not derivatives through time integration.
                eps=1e-5
                self.set_current(current+eps);plus=self.voltage()
                self.fmu.setFMUstate(state)
                self.set_current(current-eps);minus=self.voltage()
                numerical=(plus-minus)/(2*eps)
                if not all(map(math.isfinite,(tangent,numerical))):raise RuntimeError("Non-finite derivative")
                result["directional_derivative"]={"reported_v_per_a":tangent,"finite_difference_v_per_a":numerical,"absolute_difference":abs(tangent-numerical)}
        finally:
            self.fmu.setFMUstate(state);self.fmu.freeFMUstate(state)
        return result

def validate_steps(steps,dt,current):
    if not 1<=steps<=100000 or not math.isfinite(dt) or dt<=0 or not math.isfinite(current):
        raise ValueError("Use positive finite step size, finite current, and 1–100000 steps")
