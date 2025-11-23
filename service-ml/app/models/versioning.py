import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List

from app.config import settings

REGISTRY_PATH = settings.BASE_DIR / "data" / "model_registry.json"

def generer_id_version():
    return datetime.now().strftime("v%Y%m%d_%H%M%S")

def charger_regitre():
    if not REGISTRY_PATH.exists():
        return []
    
    try:
        content = REGISTRY_PATH.read_text(encoding="utf-8")
        return json.loads(content)
    
    except Exception as e:
        print(f"[Versioning] Erreur : {e}")
        return []
    
def enregistrer_nouvelle_version(metrics: Dict[str, str], params: Dict[str, Any], dataset_info: str="auto_generated"):
    
    version_id = generer_id_version()
    
    nouvelle_entree = {
		"version_id": version_id,
        "timestamp": datetime.now().isoformat(),
        "metrics": metrics,
        "parameters": params,
        "dataset_info": dataset_info,
        "model_path": "models/best_model.pt"
	}
    
    historique = charger_regitre()
    
    historique.append(nouvelle_entree)
    
    try:
        REGISTRY_PATH.write_text(json.dumps(historique, indent=4), encoding="utf-8")
    except Exception as e:
        print(f"[Versioning] Echec sauvegarde registre: {e}")
        
    return version_id

def get_latest_metrics() -> Optional[Dict]:
    historique = charger_regitre()
    if not historique:
        return None
    return historique[-1].get("metrics")