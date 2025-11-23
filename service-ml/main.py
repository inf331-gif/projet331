import torch
import torch.nn.functional as F
from fastapi import FastAPI, HTTPException, BackgroundTasks
from contextlib import asynccontextmanager
from pathlib import Path
import logging
import threading

# --- Imports de tes modules locaux ---
from app.config import settings
from app.config.settings import Base, engine 
from app.models.cnn_model import Model_CNN
from app.models.schemas import PatientInput, PredictionOutput, RetrainResponse
from app.services.etat import ml_models, DEVICE
from app.services.service import preprocess_input_to_tensor, pipeline_orchestrator


# Config
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
MODEL_PATH = Path("models/best_model.pt")



# --- LIFESPAN (Démarrage / Arrêt) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    
    # 1. DB
    try:
        logger.info("Init DB...")
        Base.metadata.create_all(bind=engine)
    except Exception as e:
        logger.error(f"Erreur DB: {e}")

    
    # 2. Chargement Modèle
    logger.info(f"Chargement modèle depuis {MODEL_PATH}...")
    model = Model_CNN().to(DEVICE)
    model_charge = False
    
    if MODEL_PATH.exists():
        
        try:
            
            checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
            
            if isinstance(checkpoint, dict) and "models_stae_dict" in checkpoint:
                model.load_state_dict(checkpoint["models_stae_dict"])
            
            elif isinstance(checkpoint, dict) and "state_dict" in checkpoint:
                 model.load_state_dict(checkpoint["state_dict"])
            
            else:
                try: model.load_state_dict(checkpoint)
                except: pass
            
            model.eval()
            ml_models["cnn"] = model
            model_charge = True
            logger.info("Modèle chargé.")
        
        except Exception as e:
            logger.error(f"Erreur modèle: {e}")
    
    if not model_charge:
        logger.warning("Aucun modele n'a ete trouve")
        thread = threading.Thread(target=pipeline_orchestrator, args=(ml_models,))
        thread.start()
    
    yield
    
    ml_models.clear()




# --- APP ---
app = FastAPI(
    title="ML Microservice",
    description="API de prédiction Paludisme",
    version="1.0.0",
    lifespan=lifespan
)





# --- ROUTES ---

@app.get("/", tags=["Status"])
def root():
    return {
        "status": "online", 
        "model_loaded": "cnn" in ml_models,
        "device": str(DEVICE)
    }


@app.post("/predict", response_model=PredictionOutput, tags=["Prediction"])
async def predict(data: PatientInput):
    
    if "cnn" not in ml_models:
        raise HTTPException(503, "Modèle non disponible.")
    
    try:
        tensor_input = preprocess_input_to_tensor(data)

        model = ml_models["cnn"]
        with torch.no_grad():
            output = model(tensor_input)
            probs = F.softmax(output, dim=1)
            
        proba_pos = float(probs[0][1])
        classe = 1 if proba_pos >= 0.5 else 0
        
        rec = "Surveillance."
        if proba_pos > 0.5: rec = "Faire test TDR."
        if proba_pos > 0.8: rec = "URGENCE : Forte suspicion."

        return {
            "probability": round(proba_pos, 4),
            "classe_predite": classe,
            "label": "Positif" if classe == 1 else "Négatif",
            "recommandation": rec
        }
        
    except Exception as e:
        
        logger.error(f"Erreur predict: {e}")
        raise HTTPException(500, str(e))



@app.post("/retrain", response_model=RetrainResponse, tags=["ML Ops"])
async def trigger_retraining(background_tasks: BackgroundTasks):
    
    background_tasks.add_task(pipeline_orchestrator, ml_models)
    return {"status": "Accepted", "message": "Ré-entraînement lancé."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)