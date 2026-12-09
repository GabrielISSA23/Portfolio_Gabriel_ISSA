import openrouteservice

#Insérer le jeton INSEE
TOKEN_INSEE = "Bearer 9647699b-71c0-34e4-9909-c547fbca5f57"

#Insérer le jeton OpenRouteService
TOKEN_ORS = "5b3ce3597851110001cf6248621c692add2e4bd28667ff5a6e4aa8e6"

#Headers pour les requêtes INSEE
headersINSEE = {
    'Accept': 'application/json, application/geo+json, application/gpx+xml, img/png; charset=utf-8',
    "content-type": "application/json;charset=utf-8",
    'Authorization': TOKEN_INSEE
}

#Initialisation du client OpenRouteService
clientORS = openrouteservice.Client(key=TOKEN_ORS)

#Répertoire de stockage des données exogènes
BASE_DIR = "exogenous_data/"


