import csv
import json
from fpdf import FPDF
from datetime import datetime
import os

class ExportService:

	def export(self, consultation, format:str):
		os.makedirs("exports", exist_ok=True)

		if format.lower() == "csv":
			return self._export_csv(consultation)
		elif format.lower() == "json":
			return self._export_json(consultation)
		elif format.lower() == "pdf":
			return self._export_pdf(consultation)
		else:
			raise ValueError("Format non supporte")
		

	def _export_csv(self, consultation):
		filename = f"exports/consultations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
		with open(filename, "w", newline="", encoding="utf-8") as f:
			writer = csv.writer(f)
			writer.writerow([
				"Nome", "Age", "Sexe", "Date", "Diagnostic", "Traitement"
			])

			for c in consultation:
				writer.writerow([
					c.nom_patient, c.age, c.sexe, c.date_consultation, c.diagnostic, c.traitement
				])

		return filename


	def _export_json(self, consultation):
		filename = f"exports/consultations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

		data = [c.__dict__ for c in consultation]

		for d in data:
			d.pop("_sa_instance_state", None) #supprimer l'attribut SQLAlchemy
		
		with open(filename, "w", encoding="utf-8") as f:
			json.dump(data, f, indent=4, ensure_ascii=False)
		
		return filename
	
	def _export_pdf(self, consultation):
		
		filename = f"exports/consultations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
		pdf = FPDF()
		pdf.add_page()
		pdf.set_font("Arial", size=12)
		pdf.cell(200, 10, txt="Liste des consultations", ln=True, align="C")
		
		for c in consultation:
			pdf.multi_cell(0, 10, txt=f"Nom: {c.nom_patient}\nÂge: {c.age}\nSexe: {c.sexe}\nDate: {c.date_consultation}\nDiagnostic: {c.diagnostic}\nTraitement: {c.traitement}\n---")

		pdf.output(filename)
		return filename