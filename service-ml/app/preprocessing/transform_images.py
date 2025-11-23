import pandas as pd
import numpy as np
import shutil
from pathlib import Path
import cv2

from app.config import settings

TAILLE_IMAGE = settings.TAILLE_IMAGE

def traduire_niveau_gris(df: pd.DataFrame) -> np.ndarray:
    
    df_numerique = df.select_dtypes(include=np.number)
    
    if df_numerique.empty:
        return np.array([])

    try:
        # 1. On remplace les NaN par 0
        df_clean = df_numerique.fillna(0)
        
        # 2. Conversion explicite vers un tableau NumPy float32 standard
        gris_float = df_clean.to_numpy(dtype=np.float32)
        
    except Exception as e:
        print(f"Erreur lors de la conversion NumPy : {e}")
        return np.array([])
    
    # Normalisation (clip entre 0 et 1) et passage en entiers 0-255
    gris_uint8_array = np.round(gris_float.clip(0, 1) * 255).astype(np.uint8)
    
    return gris_uint8_array

def transformation_image(gris_array: np.ndarray, taille_cible: int) -> np.ndarray:
    """Transforme le vecteur 1D en image carrée RGB."""
    
    # Sécurité : Si le tableau est vide
    if gris_array.size == 0:
        return np.zeros((taille_cible, taille_cible, 3), dtype=np.uint8)

    # Calculer la taille cible et aplatir
    taille_pixels_cible = taille_cible * taille_cible 
    vecteur_plat = gris_array.flatten() 
    
    # Gestion de la longueur (Padding ou Truncating)
    if vecteur_plat.size < taille_pixels_cible:
        padding_needed = taille_pixels_cible - vecteur_plat.size
        vecteur_final = np.pad(vecteur_plat, (0, padding_needed), 'constant', constant_values=0)
    elif vecteur_plat.size > taille_pixels_cible:
        vecteur_final = vecteur_plat[:taille_pixels_cible]
    else:
        vecteur_final = vecteur_plat
        
    # Redimensionnement en matrice N x N
    image_2D = vecteur_final.reshape((taille_cible, taille_cible))
    
    # Redimensionnement en matrice N x N x 3 (Image RGB en niveaux de gris)
    image_finale = np.dstack([image_2D, image_2D, image_2D])
    
    return image_finale

def sauvergarde_images(image: np.ndarray, filepath: Path):
    """Sauvegarde l'image sur le disque."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(filepath), image)
    
def generer_sauvergarde_image(df_x: pd.DataFrame, df_y: pd.Series, repertoire: Path, taille_cible: int):

    if repertoire.exists():
        try:
            shutil.rmtree(repertoire)
        except Exception as e:
            print(f"Warning: Impossible de nettoyer {repertoire}: {e}")
            
    repertoire.mkdir(parents=True, exist_ok=True)

    print(f"--- Génération vers {repertoire.name} ({len(df_x)} images) ---")
    
    count_success = 0
    count_errors = 0
    
    for idx in df_x.index:
        try:
            # 1. Extraction Features 
            row_x = df_x.loc[[idx]]
            
            # 2. Extraction Label 
            if idx not in df_y.index:
                continue
            val_y = df_y.loc[idx]
            
            # 3. Traitement
            gris = traduire_niveau_gris(row_x)
            

            if gris.size == 0:
                count_errors += 1
                continue
                
            image_rgb = transformation_image(gris, taille_cible)
            

            image_uint8 = np.clip(image_rgb, 0, 255).astype(np.uint8)
            
            filename = f"image_{idx}_{int(val_y)}.png"
            filepath = repertoire / filename
            
            sauvergarde_images(image_uint8, filepath)
            count_success += 1
            
        except KeyError:
            continue
        except Exception as e:
            # On affiche la première erreur pour debug, on compte les autres silencieusement
            if count_errors == 0:
                print(f"Erreur image {idx}: {e}")
            count_errors += 1

    print(f"--- Terminé : {count_success} images générées. (Erreurs/Ignorées: {count_errors}) ---")

if __name__ == "__main__":
    pass