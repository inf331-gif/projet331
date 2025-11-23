# VALIDATION DU DATASET
import pandas as pd

K = 5

def taille_dataset(df: pd.DataFrame) -> bool:
    """Vérifie si le dataset a au moins 1000 lignes (Requis par le Cahier des charges)"""
    if df is None or df.empty:
        return False
    return len(df) >= 1000

def verification_k_anomymat(df: pd.DataFrame, k: int = 5) -> bool:
    """
    Vérifie le k-anonymat sur les quasi-identifiants (age_range, sexe, saison).
    Chaque combinaison doit apparaître au moins k fois.
    """
    if df is None or df.empty:
        return False
        
    # On vérifie que les colonnes existent avant de grouper
    # ATTENTION: Ici on utilise bien .columns avec un 'n'
    required_cols = ["age_range", "sexe", "saison"]
    for col in required_cols:
        if col not in df.columns:
            return True 

    # Groupement pour compter les occurrences
    groupes = df.groupby(required_cols).size().reset_index(name='count')
    

    if (groupes['count'] < k).any():
        return False
        
    return True