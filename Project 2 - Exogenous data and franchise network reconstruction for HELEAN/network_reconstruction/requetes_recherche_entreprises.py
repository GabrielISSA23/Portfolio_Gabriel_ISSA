import requests
import time
from typing import List, Tuple

from definition import Etablissement

"""
Script qui accède à l'API Recherche d'Entreprise de l'INSEE.
Cet API est derrière le site Annuaire des Entreprise de l'INSEE (accessible en ligne via https://annuaire-entreprises.data.gouv.fr/)
L'API permet de faire des recherches d'entreprises par nom, et renvoie des informations sur les établissements correspondants.
"""

def requete_re_nom(nom: str) -> List[dict]:
    """
    Lance une requête à l'API Recherche d'entreprises.
    - ENTREE : nom (str) 
    - SORTIE : liste d'établissements (liste de dict)

    La fonction lance d'abord une première requête qui nous renvoie la première page des résultats, ainsi que le nombre de pages total.
    On lance ensuite autant de requêtes supplémentaires qu'il y a de pages pour obtenir tous les résultats.
    """

    base_url = "https://recherche-entreprises.api.gouv.fr/search"
    params = {
        "q": nom,
        "limite_matching_etablissements": 100, # nombre d'établissements max par entreprise.
        "per_page": 25,
    }

    all_results = []

    page = 1
    while True:
        params["page"] = page
        response = requests.get(base_url, params=params)

        if response.status_code == 200:
            data = response.json()
            all_results.extend(data['results'])
            if page >= data['total_pages']:
                break
            page += 1
        elif response.status_code == 429:
            print("[API Recherche Entreprises] Quota atteint, attente...")
            time.sleep(1.5)
        else:
            print(f"Erreur {response.status_code}: {response.text}")
            return None

    return all_results

def parser_resultas(results: List[dict]) -> Tuple[List[Etablissement], List[str]]:
    """
    Filtre les résultats de la requête à l'API Recherche d'entreprises.

    ENTREE : liste d'établissements (sortie de la fonction requete_re_nom)
    SORTIE : - liste d'établissements actifs (liste d'Etablissement)
             - liste des SIRENs pour lesquels on n'a pas trouvé tous les établissements correspondants (liste de str)
    """
    etablissements = []
    sirens = []

    for entreprise in results:      
        if entreprise['nombre_etablissements'] != len(entreprise['matching_etablissements']):
            sirens.append((entreprise['nom_complet'], entreprise['siren']))
        else:
            for etablissement in entreprise['matching_etablissements']:
                
                # dès le départ, on enlève les entrepreneurs individuels
                if not entreprise['complements']['est_entrepreneur_individuel']:
                    # on récupère le nom de l'établissement
                    if etablissement['liste_enseignes'] is not None:
                        nom = etablissement['liste_enseignes'][0]
                    elif etablissement['nom_commercial'] is not None:
                        nom = etablissement['nom_commercial']
                    else:
                        nom = None

                    # création de l'objet Etablissement
                    etbl = Etablissement(
                        nom=nom,
                        nom_unite_legale=entreprise['nom_complet'],
                        ouvert=etablissement['etat_administratif'] == 'A',
                        adresse=etablissement['adresse'],
                        siren=etablissement['siret'][:9],
                        siret=etablissement['siret'],
                        naf=etablissement['activite_principale']
                    )

                    etablissements.append(etbl)
    
    return etablissements, sirens
