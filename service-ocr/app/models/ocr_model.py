from sqlalchemy import Column, Integer, String, Date
from app.core.database import Base

class Consultation(Base):

	__tablename__ = "Consultations"

	id = Column(Integer, primary_key=True, index=True)
	date_consultation = Column(Date, nullable=False)
	nom_patient = Column(String, nullable=False)
	age = Column(Integer, nullable=False)
	sexe = Column(String, nullable=False)
	adresse = Column(String, nullable=False)
	symptomes = Column(String, nullable=False)
	diagnostic = Column(String, nullable=False)
	traitement = Column(String, nullable=False)
	observations = Column(String, nullable=False)