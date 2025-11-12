from sqlalchemy.orm import Session
from app.schemas.model_ocr import OCRConsultation
from app.models.ocr_model import Consultation


def sauvergarde_consultation(db: Session, consultation: OCRConsultation):
	consultation = Consultation(
        date_consultation=consultation.date_consultation,
        nom_patient=consultation.nom_patient,
        age=consultation.age,
        sexe=consultation.sexe,
        adresse=consultation.adresse,
        symptomes=consultation.symptomes,
        diagnostic=consultation.diagnostic,
        traitement=consultation.traitement,
        observations=consultation.observations,
    )
	db.add(consultation)
	db.commit()
	db.refresh(consultation)
	return consultation