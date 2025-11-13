from pathlib import Path
import json
from typing import Optional, Tuple

import pandas as pd
from sqlalchemy import create_engine, text


from app.config import settings, mapping as mp

# Config depuis settings
DATABASE_URL = settings.DATABASE_URL
RAW_TABLE_NAME = settings.RAW_TABLE_NAME
PROCESSED_DIR = Path(settings.PROCESSED_DIR)
MAPPING_FILE = Path(settings.MAPPING_FILE) if settings.MAPPING_FILE else None

OUTPUT_FILENAME = "patients_client.csv"
OUT_PATH = PROCESSED_DIR / OUTPUT_FILENAME



# Engine / chargement table
def get_engine(database_url: str = None):
    db_url = database_url or DATABASE_URL
    connect_args = {"check_same_thread": False} if "sqlite" in db_url else {}
    return create_engine(db_url, connect_args=connect_args)


def charger_table_bd(engine, table_name: str) -> pd.DataFrame:
    try:
        with engine.connect() as conn:
            df = pd.read_sql(text(f"SELECT * FROM {table_name}"), conn)
    except Exception as e:
        print(f"[generator] Erreur lecture de la table {table_name} : {e}")
        df = pd.DataFrame()
    return df



# Mapping au cas ou recharger_mapping ne marche
def charger_mapping() -> dict:
    if MAPPING_FILE and Path(MAPPING_FILE).exists():
        try:
            return json.loads(Path(MAPPING_FILE).read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[generator] Impossible de charger le mapping {MAPPING_FILE} : {e}")
    return {}



# Transformations
def normalisation_colonnes(df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    
    df = df.copy()
    if mapping:
        rename_map = {}
        for col in df.columns:
            try:
                target = mp.get_field_mapping(mapping, col)
                    
                if target:
                    norm_target = str(target).strip().lower().replace(" ", "_")
                    rename_map[col] = norm_target
            except Exception:
                continue

        if rename_map:
            df = df.rename(columns=rename_map)
            
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    return df


def anonimisation_df(df: pd.DataFrame, mapping:dict) -> pd.DataFrame:

    df = df.copy()

    # Supprimer colonnes sensibles
    for col in ["name", "nom", "telephone", "phone", "cni", "adresse_exacte", "email"]:
        if col in df.columns:
            df = df.drop(columns=[col], errors="ignore")

    if "id" in df.columns:
        df["id"] = df["id"].astype(str).apply(lambda s: f"rid_{abs(hash(s)) % (10**8)}")

    # age -> age_range
    if "age" in df.columns:
        
        def to_age_range(v):
            try:
                a = int(float(v))
            except Exception:
                return "unknown"
            
            if a <= 5:
                return "0-5"
            if a <= 15:
                return "6-15"
            if a <= 30:
                return "16-30"
            if a <= 50:
                return "31-50"
            if a <= 70:
                return "51-70"
            return "70+"
        
    if "age" in df.colomns:
        df["age_range"] = df["age"].apply(to_age_range)
    else:
        df["age_range"] = ["unknown"] * len(df)
    


    # date_consultation -> mois, saison
    date_col = None
    if "date_consultation" in df.columns:
        date_col = "date_consultation"
    elif "date" in df.columns:
        date_col = "date"

   
    def extraire_mois_saison(v):
        try:
            dt = pd.to_datetime(v, dayfirst=True, errors="coerce")
            if pd.isna(dt):
                return None, None
            mois = int(dt.month)
            saison = "seche" if mois in [11, 12, 1, 2, 3, 4] else "pluie"
            return mois, saison
        except Exception:
            return None, None

    
    mois = []
    saisons = []
    if date_col:
        for v in df[date_col]:
            m, s = extraire_mois_saison(v)
            mois.append(m)
            saisons.append(s)
    else:
        # col absent -> listes vides
        mois = [None] * len(df)
        saisons = [None] * len(df)

    df["mois"] = mois
    df["saison"] = saisons



	# symptomes -> fever(0/1), .....
    symptome_source = None
    
    if "symptomes" in df.columns:
        symptome_source = "symptomes"
    elif "observations" in df.columns:
        symptome_source = "observations"

    # initialiser colonnes symptomatiques à 0
    symptom_cols = [
        "fever", 
        "chills", 
        "headache", 
        "vomiting", 
        "fatigue", 
        "nausea", 
        "diarrhea", 
        "muscle_pain", 
        "abdominal_pain"
    ]
    
    for sc in symptom_cols:
        df[sc] = 0

    if symptome_source:
        # parcourir lignes et activer colonnes si mots-clés trouvés
        for idx in df.index:
            txt_symp = str(df.at[idx, symptome_source]) if pd.notna(df.at[idx, symptome_source]) else ""
            txt_obs = str(df.at[idx, "observations"]) if "observtions" in df.columns and pd.notna(df.at[idx, "observations"]) else ""
            
            texte = f"{txt_symp} {txt_obs}".strip()
            
            try:
                found = mp.find_matching_symptoms(mapping, texte)
            except Exception:
                found= []
                
            for sc in symptom_cols:
                df.at[idx, sc] = 1 if sc in found else 0
                
    return df



# Sauvegarde

def sauvergarde(df: pd.DataFrame, path: Optional[Path] = None) -> str:
    out = Path(path) if path else OUT_PATH
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, encoding="utf-8")
    return str(out)



# Fonction principale

def generer_dataset(from_db: bool = True,
                    database_url: Optional[str] = None,
                    raw_table: Optional[str] = None,
                    save: bool = True
                    ) -> Tuple[pd.DataFrame, str]:

    db_url = database_url or DATABASE_URL
    table = raw_table or RAW_TABLE_NAME

    # Charger les données brutes
    engine = get_engine(db_url)
    if from_db:
        df_raw = charger_table_bd(engine, table)
    else:
        raw_dir = Path(settings.RAW_DIR)
        dfs = []
        for f in raw_dir.glob("*.json"):
            try:
                dfs.append(pd.read_json(f, encoding="utf-8", convert_dates=False))
            except Exception as e:
                print(f"[generator] impossible lire {f} : {e}")
        df_raw = pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

    if df_raw.empty:
        print("[generator] Aucune donnée brute trouvée.")
        return pd.DataFrame(), ""

    try :
        mapping = mp.recharger_mapping(MAPPING_FILE)
    except Exception:
        print(f"[generator] Erreur chargement mapping")
        mapping = charger_mapping()
        
    try:
        version = mp.get_mapping_version(mapping)
    except Exception:
        version = "v0.0"

    # Normaliser colonnes
    df = normalisation_colonnes(df_raw, mapping)

    # Anonymisation et enrichissements
    df = anonimisation_df(df, mapping)


    # Sauvegarde
    path_saved = ""
    if save:
        path_saved = sauvergarde(df, path=OUT_PATH)

    return df, path_saved


# Usage en script
if __name__ == "__main__":
    df_out, path = generer_dataset(from_db=False)
    print(f"[generator] dataset généré : {path} ({len(df_out)} lignes)")
