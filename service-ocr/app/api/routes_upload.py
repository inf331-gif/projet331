from fastapi import APIRouter, UploadFile, File, HTTPException
import os
from uuid import uuid4
from app.core.preprocessing import PretraitementImage
from app.core.data_extraction import Donnees
import traceback
import logging
import easyocr
from app.core.preprocessing import PretraitementImage
from app.core.data_extraction import Donnees
from app.core.database import SessionLocal


logger = logging.getLogger("uvicorn.error")
router = APIRouter()

UPLOAD_DIR = 'uploads'
os.makedirs(UPLOAD_DIR, exist_ok=True)

EXTENSIONS_PERMISES = [".jpg", ".png", ".pdf"]
MAX_SIZE_MB = 10

reader = easyocr.Reader(['fr', 'en'], gpu=False)
Pretraitement = PretraitementImage()
DonneesOCR = Donnees()

@router.post("/upload")
async def upload_and_extract(file: UploadFile = File(...)):
    # Vérification extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in EXTENSIONS_PERMISES:
        raise HTTPException(status_code=400, detail="Format de fichier non supporté")
    
    # Vérification taille
    contenu = await file.read()
    taille_mb = len(contenu)/(1024*1024)
    if taille_mb > MAX_SIZE_MB:
        raise HTTPException(status_code=400, detail="Fichier trop volumineux")
    
    # Nom unique + sauvegarde temporaire
    filename_safe = f"{uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, filename_safe)
    with open(file_path, "wb") as f:
        f.write(contenu)
    
    try:
        # Prétraitement
        processed_path = Pretraitement.pretraitement(filename_safe)

        # OCR
        ocr_results = reader.readtext(processed_path, detail=1)
        if not ocr_results:
            raise HTTPException(status_code=400, detail="Aucun texte détecté")
        
        # Extraction structurée pour frontend (édition)
        frontend_data = DonneesOCR.structure_data_for_frontend(ocr_results)
        frontend_data.update({
            "filename": filename_safe,
            "original_filename": file.filename,
            "processed_path": processed_path,
            "nb_blocks_ocr": len(ocr_results)
        })

        return frontend_data

    except Exception as exc:
        tb = traceback.format_exc()
        logger.error("Erreur lors de l'OCR :\n%s", tb)
        raise HTTPException(status_code=500, detail={"error": str(exc), "traceback": tb})
