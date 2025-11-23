from pathlib import Path
import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker




# HYPERPARAMETRE
LEARNING_RATE = float(os.getenv("LEARNING_RATE", 0.001))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", 32))
NOMBRE_EPOQUE = int(os.getenv("NOMBRE_EPOQUE", 100))
TAILLE_IMAGE = int(os.getenv("TAILLE_IMAGE", 64))
EARLY_STOPPING = int(os.getenv("EARLY_STOPPING", 10))
CHANNELS = int(os.getenv("CHANNELS", 3))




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




STRATEGIE_VAL_MANQ_NUMERIQUE = "mean"
STRATEGIE_VAL_MANQ_CATEGORIELLE = "mode"
OUTLIER_METHODE = "IQR"
SCALER_TYPE = "min_max"
ONE_HOT_COLUMNS = ["sexe", "saison"]




DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'data' / 'raw' / 'ocr_results.db'}")
RAW_TABLE_NAME = os.getenv("RAW_TABLE_NAME", "Consultations")


connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}

engine = create_engine(
	DATABASE_URL,
	connect_args=connect_args,
	future=True
)


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

