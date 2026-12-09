from settings import clientORS, headersINSEE, BASE_DIR

import requests

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, shape

def get_isochrone(coos: list):
    """
    Renvoie l'isochrone piéton et voiture et prend en paramètre la coordonnée dans la projection de Mercator en format [lon,lat]

    Args:
        coos (list): Coordonnées du point considérées sous la forme [lon, lat]
    """
    try :
        isochrone_pieton = clientORS.isochrones(locations=[coos],profile='foot-walking',range=[300], range_type="time", attributes=["area"])
        geometry_pieton = isochrone_pieton["features"]
        area_pieton = isochrone_pieton["features"][0]["properties"]["area"]
    except:
        geometry_pieton = "ND"
        area_pieton = "ND"

    try:    
        isochrone_voiture = clientORS.isochrones(locations=[coos],range=[300], range_type="time",attributes=["area"])
        geometry_voiture = isochrone_voiture["features"]
        area_voiture = isochrone_voiture["features"][0]["properties"]["area"]
    except:
        geometry_voiture = "ND"
        area_voiture = "ND"

    return geometry_voiture, geometry_pieton,area_pieton,area_voiture


def get_gares(isochrone: dict):
    """
    Renvoie le nombre de gares contenues dans un isochrone donné. Utilise le fichier gares.csv fourni par la SNCF.

    Args:
        isochrone (dict) : GeoJson donnant accès à la surface considérée. 
    """

    isochrone_gdf = gpd.GeoDataFrame.from_features(isochrone)

    gares = pd.read_csv(BASE_DIR + "data/gares.csv",sep=';')
    gare_coos = gares[['libelle', 'x_wgs84', 'y_wgs84']]

    #On crée des points pour chaque gare :
    gare_coos['geometry'] = gare_coos.apply(lambda row: Point(row['x_wgs84'], row['y_wgs84']), axis=1)

    gares_gdf = gpd.GeoDataFrame(gare_coos, geometry='geometry', crs="EPSG:4326")
    gares_gdf['in_zone'] = gares_gdf['geometry'].apply(lambda x: isochrone_gdf.contains(x).any())
    gares_dans_zone = gares_gdf[gares_gdf['in_zone'] == True]

    return len(gares_dans_zone)

def get_adresses(coos: list):
    """
    Renvoie l'adresse exacte du point considéré à l'aide de l'API adresse du gouvernement français

    Args:
        coos (list): Coordonnées du point considérées sous la forme [lon, lat]

    Returns:
        tuple: Code INSEE de la ville (ou "ND" si indisponible) et rue (ou "ND" si indisponible)
    """
    
    url = f'https://api-adresse.data.gouv.fr/reverse/?lon={coos[0]}&lat={coos[1]}'
    response = requests.get(url)
    
    if response.status_code == 200:
        try:
            data = response.json()
            features = data.get("features", [])
            
            if features:
                citycode = features[0]["properties"].get("citycode", "ND")
                rue = features[0]["properties"].get("street", "ND")
            else:
                citycode, rue = "ND", "ND"
                
        except (KeyError, IndexError, ValueError):
            citycode, rue = "ND", "ND"
    else:
        citycode, rue = "ND", "ND"
    
    return citycode, rue


def get_immobilier(coos:list):
    """
    Renvoie le prix du m2 moyen dans une ville étant donné ses coordonnées. En cas d'absence de valeur, renvoie None

    Args:
        coos (list): Coordonnées du point considérées sous la forme [lon, lat]
    """

    ville, a = get_adresses(coos)

    if int(float(ville)/1000) == 75 : 
        ville = str(75056)
    
    if ville == "ND":
        return "ND"

    immobilier = pd.read_csv(BASE_DIR + "data/dvf2022.csv", sep=',')
    immobilier_ville = immobilier[["INSEE_COM", "Prixm2Moyen"]]

    prix_m2_moyen = immobilier_ville.loc[immobilier_ville['INSEE_COM'] == ville, 'Prixm2Moyen'].values

    # Vérifier si un résultat a été trouvé
    if prix_m2_moyen.size > 0:
        return prix_m2_moyen[0]
    else:
        return "ND"

def get_iris(coos:list):
    """
    Renvoie l'IRIS associé à une coordonnée géographique. Attention comme toutes les coordonnées ne sont pas forcément associée à un IRIS (voir site INSEE pour plus d'info),
    si l'IRIS est de la forme XXXXX0000 (avec XXXXX le code INSEE de la commune), cela signifie que la zone est non irisée. Le résultat s'appuie sur l'API de BPCE. 

    Args:
        coos (list): Coordonnées du point considérées sous la forme [lon, lat]
    """
    commune, _ = get_adresses(coos)

    print(commune)
    
    if commune == "ND":
        return 0

    url = f'https://bpce.opendatasoft.com/api/explore/v2.1/catalog/datasets/iris-millesime-france/records?select=geo_shape%2C%20iris_code&where=com_code%3D{commune}&limit=100'
    response = requests.get(url)
    
    point = Point(coos[0], coos[1])

    iris = 0 #On initialise l'IRIS à 0

    for i in response.json()["results"]:
        polygon = shape(i["geo_shape"]['geometry'])
        is_inside = polygon.contains(point)

        if is_inside == True :
            iris = i['iris_code']
    
    if iris == 0:
        return commune + "0000"

    return iris[0]


def get_iris_api(coos:list):
    """
    Renvoie l'IRIS associé à une coordonnée géographique. Attention comme toutes les coordonnées ne sont pas forcément associée à un IRIS (voir site INSEE pour plus d'info),
    si l'IRIS est de la forme XXXXX0000 (avec XXXXX le code INSEE de la commune), cela signifie que la zone est non irisée. Le résultat s'appuie sur une API OpenSource du nom de Pyris. 

    Args:
        coos (list): Coordonnées du point considérées sous la forme [lon, lat]
    """

    url = f"https://pyris.datajazz.io/api/coords?geojson=false&lat={coos[1]}&lon={coos[0]}"
    response = requests.get(url)

    return response.json()["complete_code"]



def get_revenu(iris_code: str):
    """
    Renvoie le revenu médian, du premier quartile, du troisième quartile étant donné un IRIS passé en paramètre

    Args:
        iris_code (str): IRIS du lieu considéré
    """
    
    df = pd.read_csv(BASE_DIR + '/data/base_insee_revenu_iris.csv', delimiter=";")
    
    # Filtrer les données par code IRIS
    data_iris = df[df['IRIS'] == iris_code]
    
    # Vérifier si l'IRIS existe dans les données (optionnel car pas d'IRIS manquante sur notre doc)
    if data_iris.empty:
        print(f"Le code IRIS {iris_code} n'existe pas dans la base de donnée")
        code_insee = iris_code[0:5]
        try:
            call_mediane = requests.get("https://api.insee.fr/donnees-locales/donnees/geo-INDICS_FILO_DISP@GEO2023FILO2020_BV/COM-"+str(code_insee)+".ALL", headers=headersINSEE)
            mediane = call_mediane.json()['Cellule'][2]['Valeur']
        except:
            print("Le code INSEE " + str(code_insee) +" n'existe pas non plus dans la base Filosofi")
            return "ns", "ns", "ns"
        return mediane,"ns","ns"
    
    # Retourner le revenu médian pour cet IRIS
    revenu_median = data_iris['DEC_MED21'].values[0]  # Utilisation de la colonne correcte
    
    # Retourner le revenu premier quartile pour cet IRIS
    revenu_Q1 = data_iris['DEC_Q121'].values[0]  # Utilisation de la colonne correcte
    
    # Retourner le revenu troisième quartile pour cet IRIS
    revenu_Q3 = data_iris['DEC_Q321'].values[0]  # Utilisation de la colonne correcte

    print(revenu_median, revenu_Q1, revenu_Q3)
    
    return revenu_median, revenu_Q1, revenu_Q3


def get_densite(iris_code: str):
    '''
    Renvoie la population d'un IRIS donné étant donné un code IRIS passé en paramètre

    Args:
        iris_code (str): IRIS du lieu considéré
    '''
    
    dg = pd.read_csv(BASE_DIR + '/data/base_insee_pop_iris.csv', delimiter= ";")

    # Filtrer les données par code IRIS
    data_iris_pop = dg[dg['IRIS'] == int(iris_code)]
    
    # Vérifier si l'IRIS existe dans les données 
    if data_iris_pop.empty:
        print(f"Le code IRIS {iris_code} n'existe pas dans les données.")
        return "ns"
    
    popu = data_iris_pop['P20_POP'].values[0]

    return popu

def get_socio_professional_data(iris_code):
    """
    Extrait les données socio-professionnelles pour un code IRIS donné.
    
    Args:
   Le code IRIS pour lequel récupérer les données.
    
    Returns:data_percentage 
    Un tableau contenant les pourcentages de population de chaque catégorie socio-profesionnelle
    Les catégories sont les suivantes : 
    P20_CHOM1564 : Nombre de chômeurs de 15 à 64 ans
    P20_RETR156 : Nombre de retraités ou préretraités de 15 à 64 ans
    P20_ETUD1564 : Nombre d'élèves, étudiants et stagiaires non rémunérés de 15 à 64 ans
    C20_ACT1564_CS1 : Nombre d'agriculteurs exploitants actifs de 15 à 64 ans
    C20_ACT1564_CS2 : Nombre d'artisans, commerçants, chefs d'entreprise actifs de 15 à 64 ans
    C20_ACT1564_CS3 : Nombre de cadres et professions intellectuelles supérieures actifs de 15 à 64 ans
    C20_ACT1564_CS4 : Nombre de professions intermédiaires actives de 15 à 64 ans
    C20_ACT1564_CS5 : Nombre d'employés actifs de 15 à 64 ans
    C20_ACT1564_CS6 : Nombre d'ouvriers actifs de 15 à 64 ans
    """
    file = BASE_DIR + '/data/base_activites.CSV'
    
    # Chargement des données depuis le fichier local
    df = pd.read_csv(file, sep=';')

    # Nettoyer les valeurs de la colonne 'IRIS' pour enlever les espaces
    df['IRIS'] = df['IRIS'].astype(str).str.strip()
    iris_code = str(iris_code).strip()  # Nettoyer le code IRIS fourni
    
    
    #Filtrage des données
    data_iris = df[df['IRIS'] == iris_code]
    
    if data_iris.empty:
        print(f"Le code IRIS {iris_code} n'existe pas dans les données.")
        return "ns"
    
    #Extraction des données
    data = {
        'P20_CHOM1564': data_iris['P20_CHOM1564'].values[0],  # Nombre de chômeurs de 15 à 64 ans
        'P20_RETR1564': data_iris['P20_RETR1564'].values[0],  # Nombre de retraités ou préretraités de 15 à 64 ans
        'P20_ETUD1564': data_iris['P20_ETUD1564'].values[0],  # Nombre d'élèves, étudiants et stagiaires non rémunérés de 15 à 64 ans
        'C20_ACT1564_CS1': data_iris['C20_ACT1564_CS1'].values[0],  # Nombre d'agriculteurs exploitants actifs de 15 à 64 ans
        'C20_ACT1564_CS2': data_iris['C20_ACT1564_CS2'].values[0],  # Nombre d'artisans, commerçants, chefs d'entreprise actifs de 15 à 64 ans
        'C20_ACT1564_CS3': data_iris['C20_ACT1564_CS3'].values[0],  # Nombre de cadres et professions intellectuelles supérieures actifs de 15 à 64 ans
        'C20_ACT1564_CS4': data_iris['C20_ACT1564_CS4'].values[0],  # Nombre de professions intermédiaires actives de 15 à 64 ans
        'C20_ACT1564_CS5': data_iris['C20_ACT1564_CS5'].values[0],  # Nombre d'employés actifs de 15 à 64 ans
        'C20_ACT1564_CS6': data_iris['C20_ACT1564_CS6'].values[0]   # Nombre d'ouvriers actifs de 15 à 64 ans
    }
    
    #calcul des pourcentages par rapport à la population totale de 15 à 64 ans 
    pop_1564 = data_iris['P20_POP1564'].values[0]
    data_percentage = {key: (value / pop_1564) * 100 for key, value in data.items()}
    
    return data_percentage 

def get_age_distribution_percentage(iris_code):
    """
    Calcule la distribution en pourcentage des tranches d'âge pour un code IRIS donné.
    
    Args:
    - iris_code (str): Le code IRIS pour lequel récupérer les données.
    
    Returns:
    - pd.DataFrame: Un DataFrame avec les tranches d'âge et leur pourcentage.
    """
   
    file = BASE_DIR + 'data/base_activites.CSV'
    
    # Chargement des données depuis le fichier local
    df = pd.read_csv(file, sep=';')
    
    # Convertir la colonne 'IRIS' en type str pour éviter les erreurs de correspondance
    df['IRIS'] = df['IRIS'].astype(str)
    iris_code = str(iris_code).strip()  #Convertir aussi le code IRIS en chaîne et enlever les espaces
    
    #filtrage les données
    data_iris = df[df['IRIS'] == iris_code]
    
    if data_iris.empty:
        print(f"Le code IRIS {iris_code} n'existe pas dans les données.")
        return "ns"
    
    #extraction de la valeur de la population par tranche d'âge
    pop_1524 = data_iris['P20_POP1524'].values[0]
    pop_2554 = data_iris['P20_POP2554'].values[0]
    pop_5564 = data_iris['P20_POP5564'].values[0]
    pop_1564 = data_iris['P20_POP1564'].values[0]
    
    #conversion en pourcentage 
    percentage_1524 = (pop_1524 / pop_1564) * 100 if pop_1564 > 0 else 0
    percentage_2554 = (pop_2554 / pop_1564) * 100 if pop_1564 > 0 else 0
    percentage_5564 = (pop_5564 / pop_1564) * 100 if pop_1564 > 0 else 0
    
    result_df = {
        '15-24' : percentage_1524,
        '25-54' : percentage_2554,
        '55-64' : percentage_5564
    }
    
    return result_df
    
def get_data(coos: list):
    """
    Renvoie toutes les données exogènes considérées sur les coordonnées considérée.

    Args:
        coos (list): Coordonnées du point considérées sous la forme [lon, lat]
    """

    #Récupération des isochrones et des surfaces
    isochrone_voiture, isochrone_pieton, surface_pieton, surface_voiture = get_isochrone(coos)

    #Récupération des gares dans les isochrones
    if isochrone_voiture != "ND":
        gares_voiture = get_gares(isochrone_voiture)
    else:
        gares_voiture = "ND"

    if isochrone_pieton != "ND":
        gares_pieton = get_gares(isochrone_pieton)
    else:
        gares_pieton = "ND"

    #Récupération du prix de l'immobilier dans la ville
    prix_immobilier = get_immobilier(coos)

    #Récupération du code IRIS associé à un lieu :
    iris = get_iris_api(coos)

    #Récupération de diverses informations liées à cet IRIS :
    revenu_median, revenu_Q1, revenu_Q3 = get_revenu(iris)
    population = get_densite(iris)

    age = get_age_distribution_percentage(str(iris))
    socio = get_socio_professional_data(str(iris))



    #On renvoie toutes les données récupérées
    return [prix_immobilier, surface_pieton, surface_voiture, gares_pieton, gares_voiture, revenu_median, revenu_Q1, revenu_Q3, population, age, socio]


#Petit test pour une coordonnée à Villeneuve d'Ascq.
#print(get_data([3.14,50.61]))

#Petit test pour une coordonnée à Lyon
#print(get_data([4.83,45.73]))

#Petit test pour une coordonnée à Paris
#print(get_data([2.32,48.84]))

#Petit test pour une boulangerie située dans une zone non irisée
#print(get_data([-0.47901203169631695, 43.2218945347767]))