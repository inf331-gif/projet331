# Transformation du texte extrait en champs


import re
from datetime import date
from ..schemas.model_ocr import OCRConsultation


class Donnees:
	
	def __init__(self):
		self.champ_scores = {}

	def extraire_champ(self, text, pattern, champ_name=None, default=None, conf=1.0):

		match = re.search(pattern, text, re.IGNORECASE)

		# Calculer le score de chaque champ
		if champ_name:
			self.champ_scores[champ_name] = round(conf*100, 2)

		return match.group(1).strip() if match else default
	
	def structure_data(self, ocr_text):

		# recuperer le texte ocr
		texte = " ".join([block["texte"] for block in ocr_text])

		data = {
			"date_consultation": self.extraire_champ(texte, r"(\d{2}/\d{2}/\d{4})", "date_consultation"),
            "nom_patient": self.extraire_champ(texte, r"Nom[:\s]+([A-Za-z\s]+)", "nom_patient"),
            "age": self.extraire_champ(texte, r"Age[:\s]+(\d{1,3})", "age"),
            "sexe": self.extraire_champ(texte, r"Sexe[:\s]+(M|F|H|Femme|Homme)", "sexe"),
            "adresse": self.extraire_champ(texte, r"(?:Adresse|Village)[:\s]+([\w\s]+)", "adresse"),
            "symptomes": self.extraire_champ(texte, r"Symptômes[:\s]+(.+?)Diagnostic", "symptomes"),
            "diagnostic": self.extraire_champ(texte, r"Diagnostic[:\s]+(.+?)Traitement", "diagnostic"),
            "traitement": self.extraire_champ(texte, r"Traitement[:\s]+(.+?)Observations", "traitement"),
            "observations": self.extraire_champ(texte, r"Observations[:\s]+(.+)$", "observations"),
        
		}


		# creation du modele pydantic
		consultation = OCRConsultation(**data)
		return consultation
	

	# Calcul du score de confiance du texte extrait
	def score_global(self, ocr_text):
		if not ocr_text:
			return 0
		
		scores = [conf for _, _, conf in ocr_text]
		return round(sum(scores)/len(scores) * 100, 2)

