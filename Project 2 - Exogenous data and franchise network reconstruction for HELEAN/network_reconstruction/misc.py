import math
import difflib
import unicodedata
from collections import Counter

def noms_pc(etbls):
    """
    Retourne un objet Counter des noms des établissements de la requête
    """

    noms = [etbl.nom for etbl in etbls] # liste des noms des etablissements de la requête
    nom_counter = Counter(noms) # on transforme la liste en objet Counter
    return nom_counter

def adresses_identiques(adr1: str, adr2: str):
    """
    Compare deux adresses et retourne True si elles sont identiques, False sinon
    """

    adr1 = adr1.lower()
    adr2 = adr2.lower()
    similarity = difflib.SequenceMatcher(None, adr1, adr2).ratio()
    if similarity > 0.8:
        return True
    return False

def haversine_distance(coord1, coord2):
    """
    Calcule la distance en mètres entre deux coordonnées géographiques
    """

    # rayon de la Terre en mètres
    R = 6371000  
    lat1, lon1 = math.radians(coord1['lat']), math.radians(coord1['lon'])
    lat2, lon2 = math.radians(coord2['lat']), math.radians(coord2['lon'])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c  # distance en mètres

def nettoyer_chaine(chaine):
    """
    Nettoie une chaîne de caractères pour faciliter la comparaison
    """
    chaine = chaine.lower()
    chaine = unicodedata.normalize('NFKD', chaine).encode('ASCII', 'ignore').decode('utf-8')
    chaine = chaine.replace("'", "")
    chaine = chaine.replace("-", "")
    chaine = chaine.replace(" ", "")
    return chaine
