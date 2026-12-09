from requetes_recherche_entreprises import requete_re_nom, parser_resultas
from requetes_sirene import get_etablissements_from_siren
from misc import nettoyer_chaine, noms_pc
from definition import Etablissement

from typing import List
from collections import Counter

def collecte_donnees(nom: str) -> List[Etablissement]:
    # 1ere requête sur l'API Recherche d'Entreprises (RE)
    results = requete_re_nom(nom)
    etablissements, sirens = parser_resultas(results)

    """
    etablissements : liste d'établissements qui ont été récupérés par la recherche

    sirens : liste d'entreprises aussi récupérée par la recherche, [(nom entreprise 1, siren), ...]
            ces entreprises sont séparées du reste car, via la RE, on n'a pas pu retrouver tous leurs établissements.
            on va donc utiliser une autre API, Sirene, pour le faire.
            tous les établissements de ces entreprises vont alors être ajoutés à etablissements.
    """

    # 2eme requête sur l'API Sirene, lancée sur les entreprises pour lesquelles on n'a pas trouvé tous les établissements
    # on pourra economiser des requetes en discardant les entreprises dont aucun nom n'est valide
    for (nom_unite_legale, siren) in sirens:
        """ requete API Sirene (assez longue car quotas faibles) """
        etbls = get_etablissements_from_siren(siren) 
        for etbl in etbls:
            etbl.nom_unite_legale = nom_unite_legale
        etablissements.extend(etbls)
    
    return etablissements

def filtrage(nom, etablissements: List[Etablissement], score_min: float, nb_target: int = None) -> List[Etablissement]:
    """
    nom: nom du réseau à reconstituer
    etablissements: liste d'établissements à filtrer
    score_min: score minimum pour qu'un établissement soit retenu (0: aucun filtre, 1: filtre très strict)
    """
    # règle 1 : on vire les etablissements sans NAF
    etablissements_b = [etbl for etbl in etablissements if etbl.naf]
    # règle 2 : on vire les établissements avec des NAF en 70.XX ou 82.XX (sièges sociaux)
    etablissements_b = [etbl for etbl in etablissements_b if not (etbl.naf.startswith('70') or etbl.naf.startswith('82'))]

    # ici, on calcule naf_pc (NAF le plus commun) parmi les établissements ayant le bon nom
    nafs = [etbl.naf for etbl in etablissements_b if etbl.nom and nettoyer_chaine(nom) in nettoyer_chaine(etbl.nom)]
    nafs_counter = Counter(nafs)
    naf_pc = nafs_counter.most_common()[0][0]

    """
    filtrage principal, on applique différentes règles/tests sur chaque établissement.
    en fonction du résultat des tests, on ajoute un nombre entre 0 et 1 à la liste etbl.oui_h
    chacun de ces scores traduit le respect d'une règle.
    plus le score est proche de 1, plus on est confiant que l'etablissement appartient au réseau.
    
    à la fin, pour chaque établissement, on fait la moyenne des scores qu'il a obtenu.
    si cette moyenne est supérieure 0.8 on le prend
    """

    for etbl in etablissements_b:
        etbl.oui_h = []

        # si il y a un nom et qu'il est correct -> +10
        # si il y a un nom et qu'il n'est pas correct -> -10
        # (exception ici, le nombre de points est plus élevé que 1 car on est sûr de la correspondance)
        if etbl.nom and nettoyer_chaine(nom) in nettoyer_chaine(etbl.nom):
            etbl.oui_h.append(10)
        elif etbl.nom:
            etbl.oui_h.append(-10)
        
        # si le NAF correspond au naf_pc -> +0.8
        # si le NAF ne correspond pas au naf_pc -> +0.2
        if etbl.naf[:2]==naf_pc[:2]:
            etbl.oui_h.append(0.8)
        else:
            etbl.oui_h.append(0.2)

        # si le nom de l'entreprise est bon -> +0.8
        if nettoyer_chaine(nom) in nettoyer_chaine(etbl.nom_unite_legale):
            etbl.oui_h.append(0.8)

        # ici, deux règles qui se basent sur les autres établissements de la même entreprise
        # parmi les autres établissements, X% ont un nom et il est correct : +X%
        # parmi les autres établissements, Y% ont un nom et il n'est pas correct : +(1-Y%)

        # exemple : 
        # nom recherché : "McDonald's"
        # autres établissements : "McDonald's Paris", "McDonald's Lyon", "La Poste Paris", "Pizza Hut Paris", "Pizza Hut Lyon"
        # alors, % de noms corrects = 2/5 = 0.40, % de noms incorrects = 3/5 = 0.60
        compteur = 0
        compteur_noms_bons = 0
        compteur_noms_mauvais = 0
        for etblb in etablissements_b:
            if etblb.ouvert and etblb.siren == etbl.siren and etblb.siret != etbl.siret and etblb.nom:
                compteur += 1
                if nettoyer_chaine(nom) in nettoyer_chaine(etblb.nom):
                    compteur_noms_bons += 1
                else:
                    compteur_noms_mauvais += 1
        
        if compteur > 0:
            pourcentage_noms_bons = compteur_noms_bons/compteur
            pourcentage_noms_mauvais = compteur_noms_mauvais/compteur
        else:
            pourcentage_noms_bons = None
            pourcentage_noms_mauvais = None
        
        if pourcentage_noms_bons:
            etbl.oui_h.append(pourcentage_noms_bons)
            etbl.oui_h.append(1-pourcentage_noms_mauvais)
        
        # les 2 mêmes règles qu'au dessus, mais sur les établissements fermés
        # (on pourra peut-être rendre ces règles plus faibles que les 2 du dessus car elles concernent des etbl fermés)
        compteur = 0
        compteur_noms_bons = 0
        compteur_noms_mauvais = 0
        for etblb in etablissements_b:
            if not etblb.ouvert and etblb.siren == etbl.siren and etblb.siret != etbl.siret and etblb.nom:
                compteur += 1
                if nettoyer_chaine(nom) in nettoyer_chaine(etblb.nom):
                    compteur_noms_bons += 1
                else:
                    compteur_noms_mauvais += 1
        
        if compteur > 0:
            pourcentage_noms_bons = compteur_noms_bons/compteur
            pourcentage_noms_mauvais = compteur_noms_mauvais/compteur
        else:
            pourcentage_noms_bons = None
            pourcentage_noms_mauvais = None
        
        if pourcentage_noms_bons:
            etbl.oui_h.append(pourcentage_noms_bons)
            etbl.oui_h.append(1-pourcentage_noms_mauvais)
    
    # à ce point là, chaque établissement possède une liste de scores
    # filtrage final : on prend les établissements de etablissements_b qui sont ouvert ET dont le score moyen dépasse 80%

    # si on a un nombre cible, on prend les établissements avec les meilleurs scores
    if nb_target:
        etablissements_b = sorted(etablissements_b, key=lambda x: sum(x.oui_h)/len(x.oui_h), reverse=True)
        etablissements_b = etablissements_b[:nb_target]

        return etablissements_b

    # sinon, on prend les établissements dont le score moyen dépasse score_min
    for etbl in etablissements_b:
        moyenne_oui_h = 0
        if len(etbl.oui_h)>0:
            moyenne_oui_h = sum(etbl.oui_h)/len(etbl.oui_h)

        if moyenne_oui_h>score_min and etbl.ouvert:
            etbl.garde = True
        else:
            etbl.garde = False

    return [etbl for etbl in etablissements_b if etbl.garde]

def main(nom: str = None, siren: str = None, siret: str = None, mode: str = "reseau", score_min_filtrage: float = 0.8, nb_target: int = None) -> List[Etablissement]:
    """
    Fonction principale qui permet la reconstruction d'un réseau de franchises ou d'une entreprise.

    nom: nom du réseau à reconstituer
    SIREN: SIREN de l'entreprise à reconstituer (mode=entrerise) ou d'une entreprise du réseau à reconstituer (mode=reseau)
    SIRET: SIRET d'un établissement du réseau à reconstituer
    mode: "reseau" pour reconstruire les établissements d'un réseau de franchises, ou "entreprise" pour retrouver les établissements d'une entreprise
    score_min_filtrage: score minimum pour qu'un établissement soit retenu (0: aucun filtre, 1: filtre très strict) (concerne seulement le mode "reseau")
    nb_target: nombre d'établissements à récupérer (concerne seulement le mode "reseau") (écrase score_min_filtrage)

    nom, SIREN, SIRET (un seul des 3 doit être renseigné) permet de spécifier quel réseau spécifique reconstituer
    mode permet de spécifier si on veut reconstituer un réseau ou une entreprise
    scores_min_filtrage et nb_target (mode=reseau) affectent le filtrage des établissements :
        - score_min_filtrage : score minimum pour qu'un établissement soit retenu (0: aucun filtre, 1: filtre très strict)
        - nb_target : si on le connait, permet d'avoir une liste plus précise des établissements
    """

    # check des arguments
    if nom is None and siren is None and siret is None:
        raise ValueError("nom, SIREN ou SIRET doit être renseigné")
    
    if mode not in ["reseau", "entreprise"]:
        raise ValueError("mode doit être 'reseau' ou 'entreprise'")
    
    if mode == "entreprise" and (siren is None and siret is None):
        raise ValueError("en mode 'entreprise', un SIREN ou SIRET doit être renseigné")

    # on calcule le SIREN à partir du SIRET
    if siret is not None:
        siren = siret[:9]

    # dispatch en fonction du mode
    if mode == "reseau":
        # MODE RECONSTUCTION RESEAU - récupérer les SIRETs d'un réseau de franchises

        if nom is not None:
            etablissements = collecte_donnees(nom)
        else: # on utilise le SIREN
            etablissements = get_etablissements_from_siren(siren)
            etablissements = [etbl for etbl in etablissements if etbl.nom]
            # on récupère un nom pour le réseau
            nom = noms_pc(etablissements).most_common(1)[0][0]
            # puis on lance la reconstruction du réseau à partir de ce nom
            etablissements = collecte_donnees(nom)

        """
        à ce niveau là, la liste etablissements regroupe tous les établissements susceptibles de nous intéresser

        on va faire du filtrage, à base de règles trouvées à partir d'entreprises modèles
        (d'où l'idée de formuler ça sous forme de système experts)
        """

        etablissements = filtrage(nom, etablissements, score_min=score_min_filtrage, nb_target=nb_target)

    elif mode == "entreprise":
        # MODE RECONSTRUCTION ENTREPRISE - récupérer les SIRETs d'une entreprise
        etablissements = get_etablissements_from_siren(siren)

    return etablissements

if __name__ == "__main__":
    nom = input("Nom du réseau à reconstituer : ")
    etbls = main(nom)
    print(etbls)
