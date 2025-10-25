# CETTE ROUTE PERMET L'EXPORTATION DES DONNEES DE LA BD SOUS FORMAT : PDF, JSON, CSV

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
import os
from app.core.database import SessionLocal
from app.models.ocr_model import Consultation
from app.services.export_service import ExportService

router = APIRouter()

@router.get("/export/{format}")
def exporter_consultations(format: str):
    db = SessionLocal()
    consultations = db.query(Consultation).all()
    db.close()

    if not consultations:
        raise HTTPException(status_code=404, detail="Aucune consultation trouvée")

    service = ExportService()
    output_path = service.export(consultations, format)

    if not os.path.exists(output_path):
        raise HTTPException(status_code=500, detail="Erreur lors de la génération du fichier")

    return FileResponse(output_path, filename=os.path.basename(output_path), media_type="application/octet-stream")
