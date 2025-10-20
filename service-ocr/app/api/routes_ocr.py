from fastapi import APIRouter, UploadFile, File, HTTPException
import os
import easyocr


router = APIRouter()

# support francais et anglais
reader = easyocr.Reader(['fr', 'en'])


@router.get("/{filename}")
def extraire_texte(filename: str):

	# Chargement de l'image depuis le dossier upload
	file_path = os.path.join("uploads", filename)

	# verifier que le fichier existe
	if not os.path.exists(file_path):
		raise HTTPException(status_code=400, detail="Fichier introuvable")
	

	# Executer OCR
	resultats = reader.readtext(file_path, detail=1)

	texte_extrait = []
	for (bbox, text, confidence) in resultats:
		texte_extrait.append({
			"text": text,
			"confidence": round(confidence*100, 2)
		})

	# Retourne le texte detecte avec le score de confiance
	return{
		"filename": filename,
		"nb_blocks": len(texte_extrait),
		"resulats": texte_extrait
	}