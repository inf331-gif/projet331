from fastapi import APIRouter, HTTPException, Depends, Body
from sqlalchemy.orm import Session
from pydantic import ValidationError
from app.core.database import SessionLocal
from app.schemas.model_ocr import OCRConsultation
from app.services.storage_service import sauvergarde_consultation

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/manuel")
async def sauvegarder_manuelle(
    consultation: dict = Body(...),
    db: Session = Depends(get_db)
):
    try:
        consultation_obj = OCRConsultation(**consultation)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail={"validation_errors": e.errors()})

    nouvelle_consultation = sauvergarde_consultation(db, consultation_obj)
    return {
        "message": "Consultation enregistrée avec succès",
        "consultation": nouvelle_consultation
    }
