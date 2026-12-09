class Etablissement:
    def __init__(self, nom=None, nom_unite_legale=None, ouvert=None, adresse=None, siren=None, siret=None, naf=None, coords=None, tags={}):
        self.nom = nom
        self.nom_unite_legale = nom_unite_legale
        self.ouvert = ouvert
        self.adresse = adresse
        self.siren = siren
        self.siret = siret
        self.naf = naf
        self.coords = coords  # {'lat': _, 'long': _}
        self.tags = tags
        self.credibilite = 0

    def __repr__(self):
        return f"Etablissement(nom={self.nom}, siret={self.siret})"

    def incrementer_credibilite(self, valeur=1):
        self.credibilite += valeur
    