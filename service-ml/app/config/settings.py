from pathlib import Path
import os


# HYPERPARAMETRE
LEARNING_RATE = float(os.getenv("LEARNING_RATE", 0.001))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", 32))
NOMBRE_EPOQUE = int(os.getenv("NOMBRE_EPOQUE", 100))
TAILLE_IMAGE = int(os.getenv("TAILLE_IMAGE", 64))
EARLY_STOPPING = int(os.getenv("EARLY_STOPPING", 10))


# CHEMINS IMPORTANTS
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = Path(os.getenv("RAW_DIR", BASE_DIR/"data"/"raw"))
PROCESSED_DIR = Path(os.getenv("PROCESSED_DIR", BASE_DIR/"data"/"processed"))
EXPORT_DIR = Path(os.getenv("EXPORT_DIR", BASE_DIR/"data"/"exports"))

IMAGES_TRAIN = Path(os.getenv("IMAGES_TRAIN", BASE_DIR/"data"/"images"/"train"))
IMAGES_VALIDATION = Path(os.getenv("IMAGES_VALIDATION", BASE_DIR/"data"/"images"/"validation"))
IMAGES_TEST = Path(os.getenv("IMAGES_TEST", BASE_DIR/"data"/"images"/"test"))

MAPPING_FILE = Path(os.getenv("MAPPINF_FILE", BASE_DIR/"config"/"mapping.json"))


TRAIN_SPLIT = float(os.getenv("TRAIN_SPLIT", 0.7))
VALIDATION_SPLIT = float(os.getenv("VALIDATION_SPLIT", 0.15))
TEST_SPLIT = float(os.getenv("TEST_SPLIT", 0.15))



DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'data' / 'raw' / 'ocr_results.db'}")
RAW_TABLE_NAME = os.getenv("RAW_TABLE_NAME", "Consultations")
