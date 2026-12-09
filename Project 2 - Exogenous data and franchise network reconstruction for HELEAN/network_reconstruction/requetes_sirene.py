import requests
from typing import List
import random
import time
from pyproj import Transformer

from definition import Etablissement

"""
Script qui accède à l'API Sirene de l'INSEE.
Cet API peut être parcouru en ligne via https://sirene.fr
L'API permet de faire des recherches d'établissements par SIREN.
"""

transformer = Transformer.from_crs("EPSG:2154", "EPSG:4326")

# 3 clés sont nécessaires pour augmenter le quota d'appels à l'API (qui est assez bas de base)
# on peut les créer facilement sur le site de l'INSEE
api_keys = ["14afdb69-f361-4681-afdb-69f361a681cb",
            "703c9b09-c207-45ad-bc9b-09c20785ad7b",
            "d9bd9651-04bc-4c65-bd96-5104bcbc6585"]
quota_per_key = 30 # appels par minute, par clé. on peut rajouter des clés pour augmenter le quota
total_quota = len(api_keys) * quota_per_key

def get_headers():
    headers = {
        'X-INSEE-Api-Key-Integration': random.choice(api_keys)
    }
    return headers

def _get_sirets_from_siren(siren: str):
    """
    Fonction qui rnevoie la liste des établissements correspondant à un SIREN.

    ENTREE : siren (str)
    SORTIE : données de l'API (dict)
    """
    url = f"https://api.insee.fr/api-sirene/3.11/siret?q=siren:{siren}&nombre=1000"
    
    essais = 0
    while essais < 3:
        try:
            response = requests.get(url, headers=get_headers())
            if response.status_code == 200:
                data = response.json()
                return data
            elif response.status_code == 429:
                # code 429 "too many requests"
                # cf codes page 7 de INSEE%20Documentation%20API%20Sirene%20Services-V3.9.pdf
                attente = 60
                print(f"[API Sirene] Quota atteint, attente de {attente:.0f}s avant de réessayer...")
                time.sleep(attente)
                essais += 1
            else:
                print(f"Erreur : {response.status_code}")
                return None
        except Exception as e:
            print("Erreur de connexion, relancement...")
            time.sleep(2)
            essais += 1
    return None

def _get_etablissement_from_result(result: dict) -> Etablissement:
    """
    Fonction qui transforme un résultat de l'API en objet Etablissement.

    ENTREE : résultat de l'API (dict)
    SORTIE : établissement (Etablissement)
    """  

    etbl = Etablissement()
    etbl.nom = result['periodesEtablissement'][0]['enseigne1Etablissement']
    etbl.ouvert = result['periodesEtablissement'][0]['etatAdministratifEtablissement'] == 'A'
    etbl.siren = result['siren']
    etbl.siret = result['siret']

    # reconstruction de l'adresse à partir des champs de l'API
    adresse = result['adresseEtablissement']
    etbl.adresse = " ".join([str(val) for val in [
        adresse.get('numeroVoieEtablissement'),
        adresse.get('typeVoieEtablissement'),
        adresse.get('libelleVoieEtablissement'),
        adresse.get('codePostalEtablissement'),
        adresse.get('libelleCommuneEtablissement')
    ] if val])

    lambert_x = adresse['coordonneeLambertAbscisseEtablissement']
    lambert_y = adresse['coordonneeLambertOrdonneeEtablissement']
    if lambert_x and lambert_y:
        try:
            # conversion des coordonnées Lambert 93 en latitude et longitude
            latitude, longitude = transformer.transform(lambert_x, lambert_y)
            etbl.coords = {'lat': latitude, 'long': longitude}
        except Exception:
            pass
    # NAF = code d'activité principale
    etbl.naf =  result['periodesEtablissement'][0]['activitePrincipaleEtablissement']

    return etbl

def get_etablissements_from_siren(siren: str) -> List[Etablissement]:
    """
    Fonction qui renvoie la liste des établissements correspondant à un SIREN.
    Cette fonction utilise les fonctions _get_sirets_from_siren et _get_etablissement_from_result.
    C'est un point d'entrée pour les autres scripts.

    ENTREE : siren (str)
    SORTIE : liste d'établissements (liste d'Etablissement)
    """
    results = _get_sirets_from_siren(siren)

    if results is None:
        return []
    
    etablissements = []
    for result in results['etablissements']:
        etbl = _get_etablissement_from_result(result)
        if etbl:
            etablissements.append(etbl)
    return etablissements
