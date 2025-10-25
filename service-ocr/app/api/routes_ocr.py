from fastapi import APIRouter, HTTPException, Depends
import os
import easyocr
from app.core.preprocessing import PretraitementImage
from app.core.data_extraction import Donnees
from app.core.database import SessionLocal
from app.services.storage_service import sauvergarde_consultation
from app.schemas.model_ocr import OCRConsultation
from sqlalchemy.orm import Session
from app.core.database import SessionLocal



router = APIRouter()


# Initialisation EasyOCR pour français et anglais
reader = easyocr.Reader(['fr', 'en'])
Pretraitement = PretraitementImage()
DonneesOCR = Donnees()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



@router.post("/extraire_structure/{filename}")
def extraire_structure(filename: str, db: Session = Depends(get_db)):
    
	# Verification du fichier
    file_path = os.path.join("uploads", filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=400, detail="Fichier introuvable")

    # Pretraitement de l'image
    processed_path = Pretraitement.pretraitement(filename)

    # Extraction OCR
    ocr_results = reader.readtext(processed_path, detail=1)

    if not ocr_results:
        raise HTTPException(status_code=400, detail="Aucun texte detecte")

    # Structuration des donnees + scores par champ
    consultation, champ_scores = DonneesOCR.structure_data(ocr_results)

    # Calcul du score global
    score_global = DonneesOCR.score_global(ocr_results)

    # Sauvegarde en BD
    nouvelle_consultation = sauvergarde_consultation(db, consultation)

    # Retour de la reponse
    return {
        "filename": filename,
        "processed_path": processed_path,
        "Donnees_structure": nouvelle_consultation,
        "champ_scores": champ_scores,
        "score_global": score_global,
        "nb_blocks_ocr": len(ocr_results)
    }


# Recuperer les donnees entrees manuellement par un utilisateur
@router.post("/manuel")
async def entre_manuelle(consultation:OCRConsultation, db:Session = Depends(get_db)):
    nouvelle_consultation = sauvergarde_consultation(db, consultation)
    return{
        "message" : "Consultation enregistre"
    }

