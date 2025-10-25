from fastapi import FastAPI
from app.api import routes_upload, routes_ocr
from app.core.database import Base, engine
from app.models.ocr_model import Consultation

# Creation automatique de la BD
Base.metadata.create_all(bind=engine)


# Initialisation de l'application
app = FastAPI(
	title="OCR Microservice",
	description = "Service de numerisation et d'extraction de texte depuis des images/PDF",
	version="1.0.0"
)


# Enregistrement des routes
app.include_router(routes_upload.router, prefix="/upload", tags=["Upload"])
app.include_router(routes_ocr.router, prefix="/ocr", tags=["OCR"])


# definition de la route principale
@app.get("/")
def home():
	return{"message": "Microservice OCR est lance"}