# Pretraitement de l'image

import cv2
import numpy as np
from PIL import Image
import os


class PretraitementImage:

	def __init__(self, upload_dir="uploads", processed_dir="processed"):
		self.upload_dir = upload_dir
		self.processed_dir = processed_dir
		os.makedirs(self.processed_dir, exist_ok=True)

	
	# Charger l'image depuis le dossier upload
	def charger_image(self, filename:str):

		path = os.path.join(self.upload_dir, filename)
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

			angles = [lignes[0][1] for ligne in lignes]
			angle_median = np.median(angles)
			angle_deg = np.degrees(angle_median) -90
			(h, w) = image.shape[:2]
			M = cv2.getRotationMatrix2D(( w // 2, h // 2), angle_deg, 1.0)
			image = cv2.warpAffine(image, M, (w,h))

		return image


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
		return cv2.adaptiveTreshold(
			gris, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
		)
	

	# Redimensionner
	def resize(self, image, width=1000):
		h, w = image.shape[:2]
		ratio = width/w
		return cv2.resize(image, (width, int(h * ratio)))
	

	# Processus complet de pretraitement
	def pretraitement(self, filename:str):

		image = self.charger_image(filename)
		image = self.correct_rotation(image)
		image = self.contraste(image)
		image = self.reduire_bruit(image)
		image = self.Binariser(image)
		image = self.resize(image)

		output_path = os.path.join(self.processed_dir, f"processed_{filename}")
		cv2.imwrite(output_path, image)
		return output_path