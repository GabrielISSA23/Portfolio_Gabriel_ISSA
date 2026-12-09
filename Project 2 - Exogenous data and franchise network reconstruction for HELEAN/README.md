
# Retail Network Optimization

Une librairie Python de récupération de données exogènes et de reconstitution de réseaux. 

Chaque fonction utilisée dans la librairie est détaillée par sa docstring. Cette documentation est donc simplement un complément aux commentaires du code. 
## Sommaire
-  Installation de la librairie
- Documentation de la récupération de données exogènes
- Documentation de la reconstitution de réseaux
## Installation

Pour installer le projet, vous pouvez cloner le repository sur votre ordinateur. 

```bash
  git init
  git clone git@github.com:Helean-rno/projet-final.git
```

Puis installer les dépendances du projet avec la commande : 
```bash
pip install -r requirements.txt
```

L'arborescence de la librairie est alors la suivante : 
```
📦retail-network-optimization
 ┣ 📂exogenous_data           // Module correspondant à la récupération des données exogènes
 ┣ 📂network_reconstruction   // Module correspondant à la reconstitution de réseaux
 ┣ 📜__init.py__
 ┗ 📜README.md
``` 
## Données exogènes
Les données exogènes qui peuvent être récupérées par le programme sont répertoriées dans le tableau ci-dessous avec leur source : 
|   Nom de la donnée   |   Source  |   Date  |   Echelle | 
|---   |:-:    |:-:    |:-: 
|   [Prix immobilier](https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/)   |  Ministère de l'Economie   |   2022 |   Ville | 
|   [Surface isochrone piéton](https://openrouteservice.org/)   |   OpenRouteService  |   2024 |   / |
|   [Surface isochrone voiture](https://openrouteservice.org/)  |   OpenRouteService   |   2024 |   / |
|   [Gares dans l'isochrone piéton](https://ressources.data.sncf.com/explore/dataset/liste-des-gares/information/) |   SNCF   |   2024 |   / |
|   [Gares dans l'isochrone voiture](https://ressources.data.sncf.com/explore/dataset/liste-des-gares/information/)  |   SNCF   |   2024 |  / |
|   [Revenu médian](https://www.insee.fr/fr/statistiques/8229323) |   INSEE   |   2021 |   Quartier |
|   [Revenu premier quartile](https://www.insee.fr/fr/statistiques/8229323) |   INSEE   |   2021 |   Quartier |
|   [Revenu troisième quartile](https://www.insee.fr/fr/statistiques/8229323) |   INSEE   |   2021 |   Quartier |
|   [Densité de population](https://www.insee.fr/fr/statistiques/7704076) |   INSEE   |   2021 |   Quartier |
|   [Âge moyen](https://www.insee.fr/fr/statistiques/7704076) |   INSEE   |   2021 |   Quartier | 
|   [Données socio-professionnelles](https://www.insee.fr/fr/statistiques/7704076) |   INSEE   |   2021 |   Quartier |

Le module de données exogènes possèdent plusieurs fonctions mais la principale est : ``get_data(coos) `` qui étant données des coordonnées géographiques entrée dans le format ``[lon,lat] `` renvoie un tableau contenant les données exogènes récupérées  par le programme.

Pour utiliser cette fonction il peut être nécessaire de modifier des informations du fichier `exogenous_data/settings.py`. Notamment la clef de l'API OpenRouteService ou de l'API INSEE (qui n'est utilisée que lors de la création d'un jeu de test à l'aide d'un SIRET d'un magasin voir plus bas). Il peut également être nécessaire de modifier le paramètre BASE_DIR qui détermine le chemin depuis la racine du projet. 

Finalement, le module contient la possibilité de créer un jeu de test à l'aide des fonctions du fichier `export.py`. Pour ce faire, il est nécessaire de fournir en entrée un fichier CSV nommé "jeu_test.py" et placé dans le dossier `exogenous_data/data/`. Les deux premières colonnes de ce fichier doivent être le SIRET et le chiffre d'affaire du commerce considéré. Le programme crée alors un fichier de sortie au format CSV avec les données exogènes renvoyées par le programme. 

## Reconstitution de réseaux

L'algorithme complet de reconstitution de réseaux est implémenté dans le fichier `network_reconstruction/main.py`.
Il se base sur 2 APIS de l'INSEE : Recherche d'entreprises et Sirene.

Voici comment il fonctionne :

![schema](assets/network_reconstruction.drawio.png)

Explication :
- **Cas 1: on donne un nom (nécessairement mode="reseau")** : l'algorithme va reconstruire le réseau de franchises associé à ce nom. Voici les étapes de reconstruction :
  - première requête qui fait une recherche par nom sur l'API Annuaire des entreprises. On récupère une liste d'entreprises, et pour chaque entreprise un certain nombre de leurs établissements (impossible de les avoir tous avec cet API).
  - seconde requête vers l'API Sirene. Le but ici est de compléter les établissements manqués pour chaque entreprise lors de la première requête. On va donc faire autant de requêtes vers Sirene qu'il y a d'entreprises sans tous leurs établissements. On va donc compléter la liste des établissements pour chaque entreprise.

  - filtrage : parmi les établissements récupérés, très souvent, une très grande partie sont des établissements qui ne nous intéressent pas*. On utilise alors différentes règles pour filtrer et éliminer les mauvais établissements.

*par exemple, pour la recherche "Marie Blachère", on peut avoir des établissements qui correspondent à des micro-entreprises dont l'entrepreneuse est "Huguette Blachère". 

- **Cas 2: on donne un SIREN/SIREN avec mode="reseau"** : l'algorithme va reconstruire le réseau de franchises associé à ce SIREN/SIRET.

- **Cas 3: on donne un SIREN/SIREN avec mode="entreprise"** : l'algorithme va reconstruire les établissements associés à ce SIREN.

Deux modes d'exécution sont possibles :
- dans un script, appel de la fonction `main` (exemple: `main("Picard")`) après avoir importé `main.py`
- dans un terminal, exécution du script en lui-même (mode démo, ne prend pas en charges tous les arguments)

L'algorithme prend en entrée un nom (ou un SIRET ou SIREN), effectue la collecte et le filtrage des données, et donne en sortie la liste des établissements du réseau. Chaque établissement est implémenté sous la forme de l'objet `Etablissement` du fichier `network_reconstruction/definition.py`.

Par ailleurs, la fonction `get_etablissements_from_siren` du fichier `network_reconstruction/requetes_sirene.py` permet d'obtenir la liste des établissements d'une entreprise donnée. Elle est utilisée par l'algorithme principal et peut s'avérer utile en fonction des usages. Exemple d'utilisation : `get_etablissements_from_siren("403052111")` renvoie tous les établissements de l'entreprise ayant pour SIREN 403052111.