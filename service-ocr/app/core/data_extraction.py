import re
from datetime import datetime
from ..schemas.model_ocr import OCRConsultation
from pydantic import ValidationError

FIELD_MAP = {
    "date_consultation": ["date", "date de consultation", "consultation date"],
    "nom_patient": ["patient", "nom du patient", "patient name", "name"],
    "age": ["age", "âge"],
    "sexe": ["sexe", "gender", "sex"],
    "adresse": ["adresse", "address", "village"],
    "symptomes": ["symptomes", "symptoms"],
    "diagnostic": ["diagnostic", "diagnosis"],
    "traitement": ["traitement", "treatment"],
    "observations": ["observations", "notes", "remarks"]
}

MULTILINE_FIELDS = ["symptomes", "diagnostic", "traitement", "observations"]

class Donnees:
    def __init__(self):
        self.champ_scores = {}

    def extraire_valeur(self, texte, champ, conf=1.0):
        """Extraction par champ avec gestion des champs multiline"""
        if champ in MULTILINE_FIELDS:
            autres_champs = [f for f in FIELD_MAP.keys() if f != champ]
            stop_keywords = "|".join([kw for f in autres_champs for kw in FIELD_MAP[f]])
            pattern = rf"\b(?:{'|'.join(FIELD_MAP[champ])})[:\s]*(.+?)(?=(?:{stop_keywords})[:\s]|$)"
        else:
            pattern = rf"\b(?:{'|'.join(FIELD_MAP[champ])})[:\s]*(.+?)(?:\n|$)"

        match = re.search(pattern, texte, re.IGNORECASE | re.DOTALL)
        if match:
            valeur = match.group(1).strip()
            self.champ_scores[champ] = round(conf * 100, 2)

            if champ == "sexe":
                valeur = valeur.upper()
                if valeur.startswith("M"):
                    return "M"
                elif valeur.startswith("F"):
                    return "F"
                else:
                    return None
            return valeur
        return None

    def structure_data(self, ocr_results):
        data = {}
        texte_complet = "\n".join([block[1] for block in ocr_results])
        confidences = [block[2] for block in ocr_results if isinstance(block[2], (float,int))]
        conf_moy = (sum(confidences)/len(confidences)) if confidences else 1.0

        for champ in FIELD_MAP.keys():
            valeur = self.extraire_valeur(texte_complet, champ, conf=conf_moy)
            if valeur:
                data[champ] = valeur

        # Normalisation Date
        date_str = data.get("date_consultation")
        parsed_date = None
        if date_str:
            date_str = date_str.strip()
            for fmt in ("%d/%m/%Y","%d-%m-%Y","%d/%m/%y","%d-%m-%y","%Y-%m-%d"):
                try:
                    parsed_date = datetime.strptime(date_str, fmt).date()
                    break
                except ValueError:
                    continue
        data["date_consultation"] = parsed_date

        # Normalisation Age
        age = data.get("age")
        if age:
            match = re.search(r"\d+", str(age))
            data["age"] = int(match.group(0)) if match else None
        else:
            data["age"] = None

        # Champs string
        string_fields = ["nom_patient","sexe","adresse","symptomes","diagnostic","traitement","observations"]
        for f in string_fields:
            if f not in data or data[f] is None:
                data[f] = ""

        # Création du modèle Pydantic
        try:
            consultation = OCRConsultation(**data)
        except ValidationError as e:
            raise ValueError(f"Pydantic validation failed: {e.errors()}")

        return consultation, self.champ_scores

    def score_global(self, ocr_results):
        if not ocr_results:
            return 0.0
        scores = [block[2] for block in ocr_results if len(block) > 2 and isinstance(block[2], (float, int))]
        return round((sum(scores) / len(scores)) * 100, 2) if scores else 0.0

    def structure_data_for_frontend(self, ocr_results):
        """
        Retourne les données pour le frontend sans sauvegarde.
        """
        consultation, champ_scores = self.structure_data(ocr_results)
        fields_dict = consultation.dict()

        # Ajouter les scores pour chaque champ
        for champ in champ_scores.keys():
            fields_dict[champ + "_score"] = champ_scores[champ]

        return {
            "fields": fields_dict,
            "scores": champ_scores,
            "score_global": self.score_global(ocr_results)
        }
