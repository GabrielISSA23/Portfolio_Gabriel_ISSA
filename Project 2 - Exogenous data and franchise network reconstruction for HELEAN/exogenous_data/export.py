from main import get_data
from settings import headersINSEE

import csv
import requests
from pyproj import Transformer, Proj

def write_data_to_csv(file, info):
    """
    Écrit les données dans un fichier CSV.

    Args:
        file (str): Nom du fichier CSV.
        info (list): Liste des données à écrire dans le fichier CSV.
    """
    header = ["siret", "ca", "iris", "prix_immobilier", "surface_pieton", "surface_voiture", "gares_pieton", "gares_voiture", "revenu_median", "revenu_Q1", "revenu_Q3", "population", "âge", "CSP"]
    with open(file,'w', newline="") as file:
        csvwriter = csv.writer(file)
        csvwriter.writerow(header)
        csvwriter.writerows(info)


def get_siret_ca_from_csv(file):
    """
    Récupère les SIRET et chiffres d'affaires d'un fichier CSV.

    Args:
        file (str): Nom du fichier CSV.
    """
    ca = []
    siret = []
    with open(file, 'r') as csvfile:
        csv_reader = csv.reader(csvfile)
        for row in csv_reader:
            ca.append(row[1])
            siret.append(row[0])
    return siret,ca


# Conversion Lambert93 -> WGS84 utilisée par l'API INSEE
transformer = Transformer.from_crs("epsg:2154", "epsg:4326")
lambert93 = Proj('epsg:2154')  # Lambert 93
wgs84 = Proj('epsg:4326')  # GPS coordinate system, WGS84
def convert_lambert93_to_wgs84(x, y):
    """
    Convertit les coordonnées Lambert93 en coordonnées WGS84.

    Args:
        x (float): Abscisse Lambert93.
        y (float): Ordonnée Lambert93.
    """
    lon, lat  = transformer.transform(x,y)
    return lat, lon

def get_coos_from_siret(siret):
    """
    Récupère les coordonnées géographiques d'un établissement à partir de son SIRET en utilisant l'API INSEE.

    Args:
        siret (str): Le numéro SIRET de l'établissement.

    Returns:
        tuple: Latitude et longitude en format WGS84, ou None si les coordonnées ne peuvent être obtenues.
    """
    try:
        call = requests.get(
            'https://api.insee.fr/entreprises/sirene/siret/' + str(siret) +
            "?champs=libelleCommuneEtablissement%2C%20codeCommuneEtablissement%2C%20denominationUniteLegale%2C%20coordonneeLambertAbscisseEtablissement%2C%20coordonneeLambertOrdonneeEtablissement&masquerValeursNulles=true",
            headers=headersINSEE
        )
        
        # On essaie de récupérer les coordonnées Lambert
        Lambertx = float(call.json()["etablissement"]["adresseEtablissement"]["coordonneeLambertAbscisseEtablissement"])
        Lamberty = float(call.json()["etablissement"]["adresseEtablissement"]["coordonneeLambertOrdonneeEtablissement"])
        
        # Conversion Lambert93 -> WGS84
        lat, lon = convert_lambert93_to_wgs84(Lambertx, Lamberty)
        
        return lat, lon
    
    except (KeyError, TypeError, ValueError):
        # En cas de problème de récupération des données ou conversion
        return None

# Traitement principal
siret, ca = get_siret_ca_from_csv("data/jeu_test.csv")
info = []

for i in range(1, len(siret)):
    print(siret[i])
    L1 = [siret[i], ca[i]]
    
    # Récupération des coordonnées avec gestion des erreurs
    coords = get_coos_from_siret(siret[i])
    
    if coords is not None:
        lat, lon = coords
        L2 = get_data([lat, lon])
        info.append(L1 + L2)
    else:
        # Si les coordonnées sont indisponibles, on passe à la prochaine itération
        print(f"Coordonnées non disponibles pour le SIRET : {siret[i]}")
        continue

write_data_to_csv("result.csv", info)
