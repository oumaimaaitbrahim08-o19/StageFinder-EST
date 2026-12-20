
const API_URL = "http://127.0.0.1:5000";

// Récupérer l'offre réellement sélectionnée
const offreStockee = localStorage.getItem("offreChoisie");
const formulaire = document.getElementById("candidatureForm");
const message = document.getElementById("message");

let offre = null;

if (offreStockee) {
    try {
        offre = JSON.parse(offreStockee);
    } catch (erreur) {
        console.error("Offre invalide :", erreur);
    }
}

// Afficher les informations de l'offre
if (offre) {
    const idOffre = offre.id_offre ?? offre.id;

    document.getElementById("id_offre").value = idOffre || "";

    document.getElementById("entreprise").textContent =
        offre.entreprise ?? "";

    document.getElementById("titre_offre").textContent =
        offre.titre_offre ?? offre.titre ?? "";

    document.getElementById("domaine").textContent =
        offre.domaine ?? "";

    document.getElementById("ville").textContent =
        offre.ville ?? "";

    document.getElementById("type").textContent =
        offre.type ?? offre.type_stage ?? "";

    document.getElementById("duree").textContent =
        offre.duree ?? "";
} else {
    message.textContent =
        "Aucune offre sélectionnée. Veuillez retourner à la liste des offres.";

    message.style.color = "#c62828";

    formulaire.querySelector('button[type="submit"]').disabled = true;
}

// Envoyer la candidature à Flask
formulaire.addEventListener("submit", async function(event) {
    event.preventDefault();

    if (!offre || !(offre.id_offre ?? offre.id)) {
        message.textContent = "Veuillez sélectionner une offre valide.";
        message.style.color = "#c62828";
        return;
    }

    const donnees = new FormData(formulaire);
    const idOffre = offre.id_offre ?? offre.id;
    donnees.set("id_offre", idOffre);
    // Vérifier les fichiers PDF
    const cv = formulaire.querySelector('[name="cv"]').files[0];
    const lettre = formulaire.querySelector('[name="lettre_motivation"]').files[0];

    if (!cv || !lettre ||
        cv.type !== "application/pdf" ||
        lettre.type !== "application/pdf") {

        message.textContent = "Veuillez sélectionner deux fichiers PDF.";
        message.style.color = "#c62828";
        return;
    }

    try {
        const bouton = formulaire.querySelector('button[type="submit"]');
        bouton.disabled = true;
        bouton.textContent = "Envoi en cours...";

        const reponse = await fetch(`${API_URL}/candidatures`, {
            method: "POST",
            body: donnees
        });

        const resultat = await reponse.json();

        if (!reponse.ok) {
            throw new Error(resultat.message || "Erreur lors de l'envoi.");
        }

        message.textContent =
            resultat.message || "Votre candidature a été envoyée avec succès !";

        message.style.color = "#218838";

        formulaire.reset();
        localStorage.removeItem("offreChoisie");

    } catch (erreur) {
        console.error("Erreur candidature :", erreur);

        message.textContent = erreur.message;
        message.style.color = "#c62828";

    } finally {
        const bouton = formulaire.querySelector('button[type="submit"]');
        bouton.disabled = false;
        bouton.textContent = "Envoyer ma candidature";
    }
});
