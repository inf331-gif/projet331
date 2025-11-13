from pathlib import Path
import json
import re
import unicodedata
from typing import Dict, List, Optional, Tuple, Any


DEFAULT_PATH = Path(__file__).resolve().parent/"mapping.json"

def _normalisation_texte(s: Optional[str]) ->str:
    if not s:
        return ""
    if not isinstance(s, str):
        s = str(s)
        
    s = s.strip().lower()
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    
    return s


def _ensure_list(v):
    if v is None:
        return []
    if isinstance(v, list):
        return v
    return [v]


def charger_mapping(path:Optional[Path] = None) -> Dict[str, Any]:
    p = Path(path) if path else DEFAULT_PATH
    
    if p.exists():
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            return raw
        except Exception as e:
            raise RuntimeError(f"Impossible de parse le mapping JSON {p} : {e}")
        
    
    default = {
		"basic_fields": {},
		"symptoms_mapping": {},
		"regex_rules": {},
		"defaults": {},
		"metadata": {"version":"v0.0", "notes":"default empty mapping"}
	}
    
    return default


def validation_mapping(mapping: Dict[str, Any]) -> Tuple[bool, List[str]]:
    
    errors: List[str] = []
    if not isinstance(mapping, dict):
        errors.append("Mapping doit etre un dictionnaire")
        return False, errors
    
    for key in ("basic_fields", "symptoms_mapping", "regex_rules", "defaults", "metadata"):
        if key not in mapping:
            errors.append(f"Cle manquante dans le mapping: {key}")
            
            
            
    if "basic_fields" in mapping and not isinstance(mapping["basic_fields"], dict):
        errors.append("basic_fiels doit etre un dictionnaire")
        
    if "symptoms_mapping" in mapping and not isinstance(mapping["symptoms_mapping"], dict):
        errors.append("Syptoms doit etre un dictionnaire")
        
    if "regex_rules" in mapping and not isinstance(mapping["regex_rules"], dict):
        errors.append("Regex rules doit etre un dictionnaire")
        
    if "metadata" in mapping and not isinstance(mapping["metadata"], dict):
        errors.append("metadata rules doit etre un dictionnaire")
        
    return (len(errors) == 0), errors


def get_field_mapping(mapping: Dict[str, Any], ocr_field_name: str) -> Optional[str]:

    if not ocr_field_name:
        return None
    
    basic = mapping.get("basic_fields", {})
    
    ocr_norm = _normalisation_texte(ocr_field_name)

    for k, v in basic.items():
        if _normalisation_texte(k) == ocr_norm:
            return v  
        
    for k, v in basic.items():
        if _normalisation_texte(k) in ocr_norm or ocr_norm in _normalisation_texte(k):
            return v
    return None

def get_symptome_mapping(mapping: Dict[str, Any]) -> Dict [str, List[str]]:
    return mapping.get("symptoms_mapping", {})


def get_mapping_version(mapping:Dict[str, Any]) -> str:
    meta = mapping.get("metadata",{})
    return meta.get("version", "v0.0")




def find_matching_symptoms(mapping: Dict[str, Any], text: Optional[str]) -> List[str]:

    if not text:
        return []
    text_norm = _normalisation_texte(text)

    symptoms_map = get_symptome_mapping(mapping)
    found: List[str] = []
    for target_col, variants in symptoms_map.items():
        variants_list = _ensure_list(variants)
        for v in variants_list:
            v_norm = _normalisation_texte(v)
            
            if v_norm and v_norm in text_norm:
                found.append(target_col)
                break  

    return list(dict.fromkeys(found))


def extract_with_regex(mapping: Dict[str, Any], field_name: str, text: Optional[str]) -> Optional[str]:

    if not text:
        return None
    rules = mapping.get("regex_rules", {}).get(field_name, [])
    rules_list = _ensure_list(rules)
    for pat in rules_list:
        try:
            rx = re.compile(pat, flags=re.IGNORECASE)
        except re.error:
            continue
        m = rx.search(text)
        if m:
            if m.groups():
                return m.group(1)
            return m.group(0)
    return None



def recharger_mapping(path: Optional[Path] = None) -> Dict[str, Any]:
    """
    Recharge le mapping depuis le fichier et le retourne (applique validation).
    """
    mapping = charger_mapping(path)
    valid, errors = validation_mapping(mapping)
    if not valid:
        raise ValueError(f"Mapping invalide : {errors}")
    return mapping



   