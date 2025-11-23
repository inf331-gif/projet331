import torch
from typing import Dict, Any


DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

ml_models: Dict[str, Any] = {}