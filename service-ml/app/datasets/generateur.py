from pathlib import Path
import json
from typing import Optional, Tuple, List
from datetime import datetime, timedelta
import random

import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text

from app.config import settings, mapping as mp
from app.datasets import validation


DATABASE_URL = settings.DATABASE_URL
RAW_TABLE_NAME = settings.RAW_TABLE_NAME
PROCESSED_DIR = Path(settings.PROCESSED_DIR)
MAPPING_FILE = Path(settings.MAPPING_FILE) if settings.MAPPING_FILE else None

OUTPUT_FILENAME = "patients_client.csv"
OUT_PATH = PROCESSED_DIR / OUTPUT_FILENAME
METADATA_FILENAME = "metadata.json"
METADATA_PATH = PROCESSED_DIR / METADATA_FILENAME


# Engine / chargement table
def get_engine(database_url: str = None):
    db_url = database_url or DATABASE_URL
    connect_args = {"check_same_thread": False} if "sqlite" in db_url else {}
    return create_engine(db_url, connect_args=connect_args)


def charger_table_bd(engine, table_name: str) -> pd.DataFrame:
    try:
        with engine.connect() as conn:
            check = text("SELECT name FROM sqlite_master WHERE type='table' AND name=:table")
            result = conn.execute(check, {"table": table_name}).fetchone()
            
            if result:
                return pd.read_sql(text(f"SELECT * FROM {table_name}"), conn)
            else:
                print(f"[generator] Table '{table_name}' introuvable dans la BD.")
                return pd.DataFrame()
    except Exception as e:
        print(f"[generator] Erreur lecture de la table {table_name} : {e}")
        return pd.DataFrame()
    
    
def generer_donnees_simulees(n: int = 1200) -> pd.DataFrame:
    """
    Génère un dataset fictif réaliste si la BD est vide.
    Respecte la structure attendue par l'OCR.
    """
    print(f"[generator] ⚠️ BD vide ou inaccessible. Génération de {n} données simulées...")
    
    data = []
    start_date = datetime.now() - timedelta(days=365)
    
    for i in range(n):
        # Simulation Age
        age = random.randint(1, 80)
        
        # Simulation Sexe
        sexe = random.choice(["M", "F"])
        
        # Simulation Date
        rand_days = random.randint(0, 365)
        date_consult = (start_date + timedelta(days=rand_days)).strftime("%d/%m/%Y")
        
        # Simulation Symptômes (Corrélation simple)
        temp = round(random.uniform(36.0, 41.5), 1)
        has_fever = 1 if temp > 38.0 else 0
        
        symptomes_txt = []
        if has_fever: symptomes_txt.append("fièvre")
        if random.random() > 0.6: symptomes_txt.append("maux de tête")
        if random.random() > 0.7: symptomes_txt.append("frissons")
        if random.random() > 0.8: symptomes_txt.append("vomissements")
        if random.random() > 0.5: symptomes_txt.append("fatigue")
        
        # Logique Diagnostic (Target)
        # Si T > 38.5 et Maux de tête -> Forte chance de Palu
        is_malaria = False
        if temp > 38.5 and ("maux de tête" in symptomes_txt or "frissons" in symptomes_txt):
            is_malaria = True if random.random() > 0.2 else False # 80% chance
        elif random.random() > 0.9:
            is_malaria = True # Cas aléatoire
            
        diag = "Paludisme simple" if is_malaria else "R.A.S"
        traitement = "Coartem" if is_malaria else "Paracétamol"
        
        row = {
            "id": f"sim_{i}",
            "age": age,
            "sexe": sexe,
            "temperature": temp,
            "date_consultation": date_consult,
            "symptomes": ", ".join(symptomes_txt),
            "diagnostic": diag,
            "traitement": traitement,
            "observations": "Patient simulé"
        }
        data.append(row)
        
    return pd.DataFrame(data)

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


def anonimisation_df(df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    df = df.copy()

    # Supprimer colonnes sensibles
    for col in ["name", "nom", "telephone", "phone", "cni", "adresse_exacte", "email"]:
        if col in df.columns:
            df = df.drop(columns=[col], errors="ignore")

    if "id" in df.columns:
        df["id"] = df["id"].astype(str).apply(lambda s: f"rid_{abs(hash(s)) % (10**8)}")

    # age -> age_range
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

    if "age" in df.columns:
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

    if date_col:
        mois = []
        saisons = []
        for v in df[date_col]:
            m, s = extraire_mois_saison(v)
            mois.append(m)
            saisons.append(s)
    else:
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
        "abdominal_pain",
    ]

    for sc in symptom_cols:
        if sc not in df.columns:
            df[sc] = 0

    if symptome_source:
        for idx in df.index:
            txt_symp = str(df.at[idx, symptome_source]) if pd.notna(df.at[idx, symptome_source]) else ""
            txt_obs = str(df.at[idx, "observations"]) if "observations" in df.columns and pd.notna(df.at[idx, "observations"]) else ""
            texte = f"{txt_symp} {txt_obs}".strip()

            try:
                found = mp.find_matching_symptoms(mapping, texte)
            except Exception:
                found = []

            for sc in symptom_cols:
                df.at[idx, sc] = 1 if sc in found else 0

            # extraction temperature par regex mapping
            try:
                temp_val = mp.extract_with_regex(mapping, "temperature", texte)
                df.at[idx, "temperature"] = float(temp_val) if temp_val else df.at[idx, "temperature"] if "temperature" in df.columns else None
            except Exception:
                df.at[idx, "temperature"] = df.at[idx, "temperature"] if "temperature" in df.columns else None

    if "malaria_test" not in df.columns:
        
        def infer_malaria_test_row(r) -> int:
            
            search_fields = []
            for c in ("diagnostic", "symptomes", "observations", "traitement"):
                
                if c in r and pd.notna(r[c]):
                    search_fields.append(str(r[c]))
            txt = " ".join(search_fields).lower()
            # mots indicateurs de paludisme / test positif
            
            positive_indicators = ["palud", "paludisme", "posit", "positif", "positive", "+", "pf", "p.falciparum", "malaria", "coartem", "artesunate"]
            
            for kw in positive_indicators:
                if kw in txt:
                    return 1
                
            return 0

        df["malaria_test"] = df.apply(infer_malaria_test_row, axis=1)

    return df


# Sauvegarde
def sauvergarde(df: pd.DataFrame, path: Optional[Path] = None) -> str:
    out = Path(path) if path else OUT_PATH
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, encoding="utf-8")
    return str(out)


def sauvegarde_metadata(df: pd.DataFrame, mapping_version: str, path: Optional[Path] = None) -> str:
    out = Path(path) if path else METADATA_PATH
    out.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "mapping_version": mapping_version,
        "nb_ligne": len(df),
        "generated_at": datetime.now().isoformat(),
    }
    out.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return str(out)


# Fonction principale
def generer_dataset(from_db: bool = True,
                    database_url: Optional[str] = None,
                    raw_table: Optional[str] = None,
                    save: bool = True
                    ) -> Tuple[pd.DataFrame, str]:

    db_url = database_url or DATABASE_URL
    table = raw_table or RAW_TABLE_NAME

    # Charger les donnees brutes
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
        df_raw = generer_donnees_simulees(n=1200)

    try:
        mapping = mp.recharger_mapping(MAPPING_FILE)
    except Exception:
        print(f"[generator] Erreur chargement mapping, fallback simple")
        mapping = charger_mapping()

    try:
        version = mp.get_mapping_version(mapping)
    except Exception:
        version = "v0.0"

    # Normaliser colonnes
    df = normalisation_colonnes(df_raw, mapping)

    # Anonymisation 
    df = anonimisation_df(df, mapping)

    # validations
    if not validation.taille_dataset(df):
        print("La taille du dataset n'est pas suffisante, il faut plus de donnees")
    if not validation.verification_k_anomymat(df):
        print("La k-anonymisation n'est pas respectee, le dataset est invalide")
        return pd.DataFrame(), ""

    # Sauvegarde
    path_saved = ""
    if save:
        path_saved = sauvergarde(df, path=OUT_PATH)
        sauvegarde_metadata(df, mapping_version=version, path=METADATA_PATH)

    return df, path_saved


# Usage en script
if __name__ == "__main__":
    df_out, path = generer_dataset(from_db=False)
    print(f"[generator] dataset généré : {path} ({len(df_out)} lignes)")
