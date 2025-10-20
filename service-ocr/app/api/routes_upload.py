# Cette route permet de recevoir un fichier, verifier son extension et sa taille

from fastapi import APIRouter, UploadFile, File, HTTPException
import os

router = APIRouter()

UPLOAD_DIR = 'uploads'
os.makedirs(UPLOAD_DIR, exist_ok=True)

EXTENSIONS_PERMISES = [".jpg", ".png", ".pdf"]
MAX_SIZE_FILE = 10

@router.post("/")
async def upload_file(file: UploadFile = File(...)):
	

	# Verification de l'extension du fichier
	extension = os.path.splitext(file.filename)[1].lower()
	if extension not in EXTENSIONS_PERMISES:
		raise HTTPException(status_code=400, detail="Format du fichier non supporte")
	
	
	# Verification de la taille du fichier
	contenue = await file.read()
	taille_mb = len(contenue) / (1024*1024)
	if taille_mb > MAX_SIZE_FILE:
		raise HTTPException(status_code=400, detail="Fichier trop volumineux")
	
	
	# Sauvegarde temporaire du fichier
	file_path = os.path.join(UPLOAD_DIR, file.filename)
	with open(file_path, "wb") as f:
		f.write(contenue)

	
	return{"filename":file.filename, "path":file_path, "size_MB":round(taille_mb, 2)}
