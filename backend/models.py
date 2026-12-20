class OffreStage:

    def __init__(
        self,
        id,
        titre,
        entreprise,
        domaine,
        ville,
        duree,
        type_stage,
        description,
        competences
    ):
        self.id = id
        self.titre = titre
        self.entreprise = entreprise
        self.domaine = domaine
        self.ville = ville
        self.duree = duree
        self.type_stage = type_stage
        self.description = description
        self.competences = competences

    def to_dict(self):
        return {
            "id": self.id,
            "titre": self.titre,
            "entreprise": self.entreprise,
            "domaine": self.domaine,
            "ville": self.ville,
            "duree": self.duree,
            "type_stage": self.type_stage,
            "description": self.description,
            "competences": self.competences
        }