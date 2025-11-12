from pydantic import BaseModel, Field, field_validator
from datetime import datetime, date
import re




class OCRConsultation(BaseModel):


	#Modele pour representer le registre medical 

	date_consultation: date = Field(..., description="Date de la consultation")
	nom_patient : str = Field(..., description="Nom complet du patient")
	age : int = Field(..., description="Age du patient")
	sexe : str = Field(..., description="Sexe du patient(M/F)")
	adresse : str = Field(..., description="Adresse du patient")
	symptomes: str = Field(..., description="Liste des symptomes du patient")
	diagnostic: str = Field(..., description="Diagnostic du medecin")
	traitement: str = Field(..., description="Traitement prescrit")
	observations: str = Field(..., description="Observations complementaires")


	# Validation des champs du formulaire

	@field_validator("date_consultation")
	def validation_date(cls, v):
		if isinstance(v, date):
			return v
		if isinstance(v, str):
			match = re.match(r"\d{2}/\d{2}/\d{4}", v)
			if match:
				return datetime.strptime(v, "%d/%m/%Y").date()
		raise ValueError("date_consultation invalid")

	
	@field_validator("age")
	def validation_age(cls, v):
		if v is not ... and (v<0 or v>150):
			raise ValueError("Age invalide: doit etre entre 0 et 150")
		return v
	
	@field_validator("sexe")
	def normaliser_sexe(cls, v):
		if v:
			v = v.strip().upper()
			if v not in ["HOMME", "FEMME", "M", "F"]:
				raise ValueError("Sexe invalide (valeurs possibles: M, F)")
		return v



