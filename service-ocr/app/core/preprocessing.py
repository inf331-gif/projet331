# Pretraitement de l'image

import cv2
import numpy as np
from PIL import Image
import os
from pdf2image import convert_from_path
import tempfile


class PretraitementImage:

	def __init__(self, upload_dir="uploads", processed_dir="processed"):
		self.upload_dir = upload_dir
		self.processed_dir = processed_dir
		os.makedirs(self.processed_dir, exist_ok=True)
  
  
	def _pdf_to_image(self, pdf_path):
		pages = convert_from_path(pdf_path, dpi=300)
		if not pages:
			raise FileNotFoundError(f"Impossible de convertir le pdf {pdf_path} en image")
		
		tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
		pages[0].save(tmp.name, 'PNG')
		return tmp.name

	
	# Charger l'image depuis le dossier upload
	def charger_image(self, filename:str):

		path = os.path.join(self.upload_dir, filename)
		if not os.path.exists(path):
			raise FileNotFoundError(f"Impossible de trouver le fichier {path}")

		ext = os.path.splitext(filename)[1].lower()
		if ext == ".pdf":
			image_path = self._pdf_to_image(path)
			image = cv2.imread(image_path)
			if image is None:
				raise FileNotFoundError(f"Impossible de charger l'image convertie depuis {image_path}")
			return image
		else:
			image = cv2.imread(path)
			if image is None:
				raise FileNotFoundError(f"Impossible de charger l'image {filename}")
			return image
	
	# Corrige la rotation en detectant l'angle principal du texte
	def correct_rotation(self, image):

		gris = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
		bords = cv2.Canny(gris, 50, 150)
		lignes = cv2.HoughLines(bords, 1, np.pi / 180, 200)

		if lignes is not None:

			angles = [ligne[0][1] for ligne in lignes]
			angle_median = np.median(angles)
			angle_deg = np.degrees(angle_median) -90
			(h, w) = image.shape[:2]
			M = cv2.getRotationMatrix2D(( w // 2, h // 2), angle_deg, 1.0)
			image = cv2.warpAffine(image, M, (w,h))

		return image

	# Resize (avant binarisation pour garder résolution correcte)
	def resize(self, image, width=1000):
		h, w = image.shape[:2]
		if w == 0:
			return image
		ratio = width / w
		return cv2.resize(image, (width, int(h * ratio)), interpolation=cv2.INTER_AREA)



	# Augmente le contraste de l'image
	def contraste(self, image):

		lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
		l, a, b = cv2.split(lab)
		l = cv2.equalizeHist(l)
		lab = cv2.merge((l,a,b))

		return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
	
	# Reduire le bruit
	def reduire_bruit(self, image):
		return cv2.bilateralFilter(image, 9, 75, 75)
	
	# Convertir en noir et blanc
	def Binariser(self, image):
		gris = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
		return cv2.adaptiveThreshold(
			gris, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
		)
	

	

	# Processus complet de pretraitement
	def pretraitement(self, filename:str):

		image = self.charger_image(filename)
		image = self.resize(image, width=1600)
		image = self.correct_rotation(image)
		image = self.contraste(image)
		image = self.reduire_bruit(image)
		bin_img = self.Binariser(image)
  
		os.makedirs(self.processed_dir, exist_ok=True)
  
		base = os.path.basename(filename)
		name_no_ext = os.path.splitext(base)[0]
		output_path = os.path.join(self.processed_dir, f"processed_{name_no_ext}.png")


		if bin_img is None:
			raise ValueError("L'image binarisée est vide (None).")

		if bin_img.dtype != np.uint8:

			arr = np.clip(bin_img, 0, 255).astype(np.uint8)
		else:
			arr = bin_img

		if arr.ndim == 2:
			pass
		elif arr.ndim == 3 and arr.shape[2] == 1:
			arr = arr.reshape(arr.shape[0], arr.shape[1])
		elif arr.ndim == 3 and arr.shape[2] == 3:
			pass
		else:
			arr = cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)

		try:
			print("DEBUG - writing to:", output_path, "dtype:", arr.dtype, "shape:", arr.shape)

			ok = cv2.imwrite(output_path, arr)
			if not ok:
				raise IOError("cv2.imwrite a retourné False")
		except Exception as e:
			try:
				pil_img = Image.fromarray(arr)
				pil_img.save(output_path, format="PNG")
			except Exception as e2:
				raise IOError(f"Impossible d'enregistrer l'image (cv2 erreur: {e}, PIL erreur: {e2})")

		return output_path