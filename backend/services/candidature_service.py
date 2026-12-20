
class CandidatureService:

    def __init__(self):
        self.candidatures = []

    def ajouter_candidature(self, candidature):
        self.candidatures.append(candidature)
        return "Candidature ajoutée avec succès"

    def afficher_candidatures(self):
        return self.candidatures

    def rechercher_candidature(self, id_candidature):
        for candidature in self.candidatures:
            if candidature.id_candidature == id_candidature:
                return candidature

        return None
