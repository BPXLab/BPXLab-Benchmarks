/* SPDX-License-Identifier: MIT
   Independently authored synthetic FMI integration fixture.
   Its arbitrary formula is not a battery parameterization or predictive model. */
#include "fmi2Functions.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef struct { double current, charge, time; } Toy;
#define T(c) ((Toy*)(c))
fmi2String fmi2GetTypesPlatform(void){return fmi2TypesPlatform;}
fmi2String fmi2GetVersion(void){return fmi2Version;}
fmi2Component fmi2Instantiate(fmi2String name,fmi2Type type,fmi2String guid,fmi2String resource,const fmi2CallbackFunctions* cb,fmi2Boolean visible,fmi2Boolean logging){
    if (type != fmi2CoSimulation || !guid || strcmp(guid,"{b1ae33a4-9a15-432c-85d0-20f4a30693fc}")) return NULL;
    return calloc(1,sizeof(Toy));
}
void fmi2FreeInstance(fmi2Component c){free(c);}
fmi2Status fmi2SetDebugLogging(fmi2Component c,fmi2Boolean on,size_t n,const fmi2String cat[]){return c?fmi2OK:fmi2Error;}
fmi2Status fmi2SetupExperiment(fmi2Component c,fmi2Boolean td,fmi2Real tol,fmi2Real start,fmi2Boolean sd,fmi2Real stop){
    if(!c||!isfinite(start))return fmi2Error;T(c)->time=start;return fmi2OK;
}
fmi2Status fmi2EnterInitializationMode(fmi2Component c){return c?fmi2OK:fmi2Error;}
fmi2Status fmi2ExitInitializationMode(fmi2Component c){return c?fmi2OK:fmi2Error;}
fmi2Status fmi2Terminate(fmi2Component c){return c?fmi2OK:fmi2Error;}
fmi2Status fmi2Reset(fmi2Component c){if(!c)return fmi2Error;memset(c,0,sizeof(Toy));return fmi2OK;}
fmi2Status fmi2GetReal(fmi2Component c,const fmi2ValueReference vr[],size_t n,fmi2Real v[]){
    if(!c)return fmi2Error;
    for(size_t i=0;i<n;i++){
       if(vr[i]==0)v[i]=T(c)->current;
       else if(vr[i]==1)v[i]=4.0-0.02*T(c)->current-0.0002*T(c)->charge;
       else return fmi2Error;
    }
    return fmi2OK;
}
fmi2Status fmi2SetReal(fmi2Component c,const fmi2ValueReference vr[],size_t n,const fmi2Real v[]){
    if(!c)return fmi2Error;
    for(size_t i=0;i<n;i++)if(vr[i]!=0||!isfinite(v[i]))return fmi2Error;
    for(size_t i=0;i<n;i++)T(c)->current=v[i];
    return fmi2OK;
}
#define NO_GET(name,type) fmi2Status name(fmi2Component c,const fmi2ValueReference vr[],size_t n,type v[]){return n?fmi2Error:fmi2OK;}
#define NO_SET(name,type) fmi2Status name(fmi2Component c,const fmi2ValueReference vr[],size_t n,const type v[]){return n?fmi2Error:fmi2OK;}
NO_GET(fmi2GetInteger,fmi2Integer) NO_GET(fmi2GetBoolean,fmi2Boolean) NO_GET(fmi2GetString,fmi2String)
NO_SET(fmi2SetInteger,fmi2Integer) NO_SET(fmi2SetBoolean,fmi2Boolean) NO_SET(fmi2SetString,fmi2String)
fmi2Status fmi2DoStep(fmi2Component c,fmi2Real time,fmi2Real dt,fmi2Boolean noSet){
    if(!c||!isfinite(time)||!isfinite(dt)||dt<=0||fabs(time-T(c)->time)>1e-7)return fmi2Error;
    double q=T(c)->charge+T(c)->current*dt;
    if(!isfinite(q)||!isfinite(time+dt))return fmi2Error;
    T(c)->charge=q;T(c)->time=time+dt;return fmi2OK;
}
fmi2Status fmi2GetFMUstate(fmi2Component c,fmi2FMUstate* state){
    if(!c||!state)return fmi2Error;
    if(!*state)*state=malloc(sizeof(Toy));if(!*state)return fmi2Error;
    memcpy(*state,c,sizeof(Toy));return fmi2OK;
}
fmi2Status fmi2SetFMUstate(fmi2Component c,fmi2FMUstate state){if(!c||!state)return fmi2Error;memcpy(c,state,sizeof(Toy));return fmi2OK;}
fmi2Status fmi2FreeFMUstate(fmi2Component c,fmi2FMUstate* state){if(!state)return fmi2Error;free(*state);*state=NULL;return fmi2OK;}
fmi2Status fmi2GetDirectionalDerivative(fmi2Component c,const fmi2ValueReference unknown[],size_t nu,const fmi2ValueReference known[],size_t nk,const fmi2Real dv[],fmi2Real out[]){
    if(!c)return fmi2Error;
    for(size_t i=0;i<nk;i++)if(known[i]!=0)return fmi2Error;
    for(size_t j=0;j<nu;j++){if(unknown[j]!=1)return fmi2Error;out[j]=0;for(size_t i=0;i<nk;i++)out[j]-=0.02*dv[i];}
    return fmi2OK;
}
fmi2Status fmi2SerializedFMUstateSize(fmi2Component c,fmi2FMUstate state,size_t* n){return fmi2Error;}
fmi2Status fmi2SerializeFMUstate(fmi2Component c,fmi2FMUstate state,fmi2Byte b[],size_t n){return fmi2Error;}
fmi2Status fmi2DeSerializeFMUstate(fmi2Component c,const fmi2Byte b[],size_t n,fmi2FMUstate* state){return fmi2Error;}
fmi2Status fmi2SetRealInputDerivatives(fmi2Component c,const fmi2ValueReference vr[],size_t n,const fmi2Integer order[],const fmi2Real v[]){return fmi2Error;}
fmi2Status fmi2GetRealOutputDerivatives(fmi2Component c,const fmi2ValueReference vr[],size_t n,const fmi2Integer order[],fmi2Real v[]){return fmi2Error;}
fmi2Status fmi2CancelStep(fmi2Component c){return fmi2Error;}
fmi2Status fmi2GetStatus(fmi2Component c,const fmi2StatusKind k,fmi2Status* v){return fmi2Error;}
fmi2Status fmi2GetRealStatus(fmi2Component c,const fmi2StatusKind k,fmi2Real* v){if(c&&k==fmi2LastSuccessfulTime){*v=T(c)->time;return fmi2OK;}return fmi2Error;}
fmi2Status fmi2GetIntegerStatus(fmi2Component c,const fmi2StatusKind k,fmi2Integer* v){return fmi2Error;}
fmi2Status fmi2GetBooleanStatus(fmi2Component c,const fmi2StatusKind k,fmi2Boolean* v){return fmi2Error;}
fmi2Status fmi2GetStringStatus(fmi2Component c,const fmi2StatusKind k,fmi2String* v){return fmi2Error;}
