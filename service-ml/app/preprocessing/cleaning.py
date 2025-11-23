import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split

from app.config import settings
from pathlib import Path

PROCESSED_DIR = Path(settings.PROCESSED_DIR)
FILE_NAME = "patients_client.csv"

TRAIN_SPLIT = settings.TRAIN_SPLIT
TEST_SPLIT = settings.TEST_SPLIT
VALIDATION_SPLIT = settings.VALIDATION_SPLIT


champ_numerique = [
    "age",
    "temperature",
    "mois"
]

cols_binaire = [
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


def inspection_dataset(df: pd.DataFrame):
    taille = len(df)
    nb_cols = len(df.columns)

    description = df.describe().transpose()

    # Nombre de valeurs manquantes par colonne
    val_manq = df.isnull().sum().rename("valeurs_manquantes")

    description = (pd.concat([description, val_manq], axis=1)).to_dict(orient='index')

    return {
        "taille_df": taille,
        "nombre_colonnes": nb_cols,
        "description_par_colonne": description
    }


def nettoyage(df: pd.DataFrame):
    df = df.copy()

    # date_consultation -> datetime.date
    if "date_consultation" in df.columns:
        df["date_consultation"] = pd.to_datetime(
            df["date_consultation"],
            errors='coerce',
            dayfirst=True
        )
        df["date_consultation"] = df["date_consultation"].dt.date

    # age -> Int64 nullable
    if "age" in df.columns:
        df["age"] = pd.to_numeric(df["age"], errors="coerce").astype("Int64")

    # temperature -> float
    if "temperature" in df.columns:
        df["temperature"] = pd.to_numeric(df["temperature"], errors="coerce")

    # mois -> Int64 nullable
    if "mois" in df.columns:
        df["mois"] = pd.to_numeric(df["mois"], errors="coerce").astype("Int64")

    return df


def traitement_valeur_manquante(df: pd.DataFrame):
    df = df.copy()

    if "malaria_test" in df.columns:
        df = df.dropna(subset=['malaria_test'])
    else:
        print("La colonne 'malaria_test' n'existe pas dans le dataset")

    # temperature : indicateur + remplissage par la moyenne si possible
    if "temperature" in df.columns:
        df['has_temperature'] = df['temperature'].notna().astype(int)
        temp_mean = df['temperature'].mean()
        if pd.notna(temp_mean):
            df['temperature'] = df['temperature'].fillna(temp_mean)


    for col in champ_numerique:
        if col not in df.columns:
            continue
        if col == 'temperature':
            continue
        if df[col].isna().any():
            col_mean = df[col].mean()
            if pd.notna(col_mean):
                df[col] = df[col].fillna(col_mean)

    return df


def detection_traitement_outliers(df: pd.DataFrame):
    df = df.copy()

    df['outlier'] = 0
    
    numerics = df.select_dtypes(include=[np.number])

    for col in champ_numerique:
        if col not in numerics.columns:
            continue

        Q1 = numerics[col].quantile(0.25)
        Q3 = numerics[col].quantile(0.75)
        IIQ = Q3 - Q1

        if pd.isna(IIQ) or IIQ == 0:
            continue

        borneInf = Q1 - 1.5 * IIQ
        borneSup = Q3 + 1.5 * IIQ

        df[col] = np.where(df[col] < borneInf, borneInf, df[col])
        df[col] = np.where(df[col] > borneSup, borneSup, df[col])
    

    return df


def one_hot_encoding(df: pd.DataFrame):
    df = df.copy()

    # encodage du sexe
    if "sexe" in df.columns:
        df.loc[df["sexe"] == "F", "sexe"] = 0
        df.loc[df["sexe"] == "M", "sexe"] = 1
        df["sexe"] = pd.to_numeric(df["sexe"], errors="coerce").astype("Int64")

    # encodage de la saison
    if "saison" in df.columns:
        df.loc[df["saison"] == "seche", "saison"] = 0
        df.loc[df["saison"] == "pluie", "saison"] = 1
        df["saison"] = pd.to_numeric(df["saison"], errors="coerce").astype("Int64")

    # garantir que les colonnes binaires existent et sont en 0/1
    for col in cols_binaire:
        if col in df.columns:
            df[col] = df[col].map({True: 1, False: 0}).fillna(df[col])
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    return df


def scaling_numerique(df: pd.DataFrame):
    
    numeriques_existantes = [
        c for c in champ_numerique 
        if c in df.columns
    ]
    
    
    if not numeriques_existantes:
        return df
    
    
    df_result = df.copy()

    for col in numeriques_existantes:
        try:
            
            minimum = df_result[col].min()
            maximum = df_result[col].max()
            
            if maximum == minimum:
                df_result[col] = 0.0
            else:
                df_result.loc[:, col] = (df_result.loc[:, col] - minimum) / (maximum - minimum)
                
        except KeyError as e:
            print(f"Erreur: La colonne '{col}' n'a pas été trouvée dans les statistiques: {e}")
            continue

    return df_result


def split_df(df: pd.DataFrame):
    
    cols_to_drop = ["id", "date_consultation", "symptomes","diagnostic","traitement", "observations", "age_range","malaria_test"]
    
    drop_final = [c for c in cols_to_drop if c in df.columns]
     
    X = df.drop(columns=drop_final)
    y = df["malaria_test"]

    # train_test_split retourne (X_train, X_test, y_train, y_test)
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y,
        test_size=TEST_SPLIT,
        random_state=42,
        stratify=y
    )

    X_train, X_validation, y_train, y_validation = train_test_split(
        X_train_val, y_train_val,
        test_size=VALIDATION_SPLIT,
        random_state=42,
        stratify=y_train_val
    )

    return X_train, X_test, X_validation, y_train, y_test, y_validation


def cleaning_process(df: pd.DataFrame):
    # inspection
    info = inspection_dataset(df)
    print(f"[info] taille={info['taille_df']}, colonnes={info['nombre_colonnes']}")

    # nettoyage
    df = nettoyage(df)
    print("[debug] après nettoyage:", df.shape)

    # traitement valeurs manquantes
    df = traitement_valeur_manquante(df)
    print("[debug] après traitement valeurs manquantes:", df.shape)

    # outliers
    df = detection_traitement_outliers(df)
    print("[debug] après outliers:", df.shape)

    # encodages
    df = one_hot_encoding(df)
    print("[debug] après one_hot:", df.shape)

    # scaling
    df = scaling_numerique(df)
    print("[debug] après scaling:", df.shape)

    # split si target présente, sinon renvoyer df transformé
    if "malaria_test" in df.columns:
        return split_df(df)

    return df


if __name__ == "__main__":
    df = pd.read_csv(PROCESSED_DIR / FILE_NAME)
    print(cleaning_process(df))
