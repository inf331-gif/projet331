from pydantic import BaseModel, Field

class PatientInput(BaseModel):
    age: int = Field(..., ge=0, le=120)
    sexe: str = Field(..., pattern="^(M|F|m|f)$")
    saison: str = Field("pluie", pattern="^(pluie|seche)$")
    temperature: float = Field(..., ge=35.0, le=45.0)
    
    fever: int = Field(0, ge=0, le=1)
    chills: int = Field(0, ge=0, le=1)
    headache: int = Field(0, ge=0, le=1)
    vomiting: int = Field(0, ge=0, le=1)
    fatigue: int = Field(0, ge=0, le=1)
    nausea: int = Field(0, ge=0, le=1)
    diarrhea: int = Field(0, ge=0, le=1)
    muscle_pain: int = Field(0, ge=0, le=1)
    abdominal_pain: int = Field(0, ge=0, le=1)

class PredictionOutput(BaseModel):
    probability: float
    classe_predite: int
    label: str
    recommandation: str

class RetrainResponse(BaseModel):
    status: str
    message: str