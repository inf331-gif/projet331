import torch
import numpy as np
import pandas as pd
from pathlib import Path
import logging

from app.config import settings
from app.datasets import generateur
from app.preprocessing import cleaning, transform_images
from app.models import training, versioning
from app.models.schemas import PatientInput
from app.services.etat import DEVICE

logger = logging.getLogger(__name__)

def preprocess_input_to_tensor(data: PatientInput) -> torch.Tensor:
    """
    Simule le pipeline 'Cleaning -> Transform' pour une seule entrée, en mémoire.
    """
    # 1. Conversion en Dict
    d = data.model_dump()
    
    # 2. Encodage Manuel (Doit matcher cleaning.py)
    val_sexe = 1 if d["sexe"].upper() == "M" else 0
    val_saison = 1 if d["saison"].lower() == "pluie" else 0
    
    # Scaling Manuel (Approximation robuste pour l'inférence)
    norm_age = d["age"] / 100.0
    norm_temp = (d["temperature"] - 36.0) / (41.0 - 36.0)
    
    # Création vecteur features ordonné
    features = [
        norm_age,
        val_sexe,
        val_saison,
        norm_temp,
        d["fever"], d["chills"], d["headache"], d["vomiting"], d["fatigue"],
        d["nausea"], d["diarrhea"], d["muscle_pain"], d["abdominal_pain"]
    ]
    
    features_clean = np.clip(features, 0.0, 1.0)
    
    # 3. Transformation en Image
    df_temp = pd.DataFrame([features_clean]) 
    gris = transform_images.traduire_niveau_gris(df_temp)
    img_array = transform_images.transformation_image(gris, settings.TAILLE_IMAGE)
    
    # 4. Conversion Tensor (1, 3, H, W)
    tensor = torch.tensor(img_array, dtype=torch.float32) / 255.0
    tensor = tensor.permute(2, 0, 1).unsqueeze(0)
    
    return tensor.to(DEVICE)



def pipeline_orchestrator(ml_models_dict):

    logger.info("--- DÉBUT PIPELINE RÉ-ENTRAÎNEMENT ---")
    
    try:
        
        # Etape 1: Extraction & Génération CSV
        logger.info("1. Génération du dataset depuis la DB...")
        generateur.generer_dataset(from_db=True, save=True)
        
        # Etape 2: Nettoyage
        logger.info("2. Nettoyage des données...")
        processed_csv = Path(settings.PROCESSED_DIR) / "patients_client.csv"
        if not processed_csv.exists():
             raise FileNotFoundError("Le CSV n'a pas été généré.")
             
        df = pd.read_csv(processed_csv)
        X_train, X_test, X_val, y_train, y_test, y_val = cleaning.cleaning_process(df)
        
        # Etape 3: Transformation en Images
        logger.info("3. Génération des images...")
        transform_images.generer_sauvergarde_image(X_train, y_train, settings.IMAGES_TRAIN, settings.TAILLE_IMAGE)
        transform_images.generer_sauvergarde_image(X_val, y_val, settings.IMAGES_VALIDATION, settings.TAILLE_IMAGE)
        transform_images.generer_sauvergarde_image(X_test, y_test, settings.IMAGES_TEST, settings.TAILLE_IMAGE)
        
        # Etape 4: Entraînement
        logger.info("4. Entraînement du modèle CNN...")
        new_model, metrics = training.entrainement() 
        
        try:
            params = {
                "epochs": settings.NOMBRE_EPOQUE,
                "lr": settings.LEARNING_RATE,
                "batch_size": settings.BATCH_SIZE,
                "image_size": settings.TAILLE_IMAGE
            }
            v_id = versioning.enregistrer_nouvelle_version(metrics = metrics, params = params, dataset_info="Mise a jour automatique OCR")
            logger.info(f"Version {v_id} archive")
        except Exception as e:
            logger.warning(f"Erreur versioning: {e}")
        
        # Etape 5: Hot-Reload
        logger.info("5. Mise à jour du modèle en mémoire...")
        new_model.eval()
        ml_models_dict["cnn"] = new_model
        
        logger.info("--- SUCCÈS PIPELINE RÉ-ENTRAÎNEMENT ---")
        
    except Exception as e:
        logger.error(f"--- ÉCHEC PIPELINE : {str(e)} ---")