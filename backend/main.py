
import os
import uuid
from datetime import date

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from flask_cors import CORS


from database import get_connection, init_db, get_all_offres


# ==============================
# CONFIGURATION
# ==============================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_FOLDER = os.path.join(BASE_DIR, "frontend")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
CORS(app)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

init_db()


# ==============================
# PAGE D'ACCUEIL
# ==============================

@app.route("/")
def accueil():
    return send_from_directory(FRONTEND_FOLDER, "accueil.html")


# ==============================
# INSCRIPTION ENTREPRISE
# ==============================

@app.route("/api/entreprises/register", methods=["POST"])
def inscrire_entreprise():

    data = request.get_json(silent=True) or {}

    champs = [
        "name", "sector", "city", "manager",
        "phone", "email", "password"
    ]

    for champ in champs:
        if not data.get(champ):
            return jsonify({"message": "Veuillez remplir tous les champs obligatoires."}), 400

    if len(data["password"]) < 8:
        return jsonify({"message": "Le mot de passe doit contenir au moins 8 caractères."}), 400

    email = data["email"].strip().lower()

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT id FROM entreprises WHERE email = ?",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({"message": "Cette adresse email est déjà utilisée."}), 409

        password_hash = generate_password_hash(data["password"])

        cursor.execute("""
            INSERT INTO entreprises
            (name, sector, city, address, manager, phone,
             email, password_hash, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["name"].strip(),
            data["sector"],
            data["city"].strip(),
            data.get("address", ""),
            data["manager"].strip(),
            data["phone"].strip(),
            email,
            password_hash,
            data.get("description", "")
        ))

        conn.commit()

        return jsonify({
            "message": "Inscription réussie !",
            "id": cursor.lastrowid
        }), 201

    except Exception as erreur:
        conn.rollback()
        print("Erreur inscription :", erreur)
        return jsonify({"message": "Erreur lors de l'inscription."}), 500

    finally:
        conn.close()


# ==============================
# LOGIN ENTREPRISE
# ==============================

@app.route("/api/entreprises/login", methods=["POST"])
def login_entreprise():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT * FROM entreprises
            WHERE email = ?
        """, (email,))

        company = cursor.fetchone()

        if company is None or not check_password_hash(
            company["password_hash"], password
        ):
            return jsonify({
                "message": "Email ou mot de passe incorrect."
            }), 401

        # Ne jamais envoyer le mot de passe au frontend
        resultat = {
            "id": company["id"],
            "name": company["name"],
            "sector": company["sector"],
            "city": company["city"],
            "address": company["address"],
            "manager": company["manager"],
            "phone": company["phone"],
            "email": company["email"],
            "description": company["description"]
        }

        return jsonify({
            "message": "Connexion réussie !",
            "company": resultat
        })

    finally:
        conn.close()


# ==============================
# AFFICHER LES OFFRES POUR LES ETUDIANTS
# ==============================

@app.route("/api/offres", methods=["GET"])
def afficher_offres():
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM offres
            WHERE statut = 'Active'
            AND id_entreprise IS NOT NULL
            AND (
                date_limite IS NULL
                OR date_limite = ''
                OR date_limite >= ?
            )
            ORDER BY id DESC
        """, (date.today().isoformat(),))

        offres = [dict(row) for row in cursor.fetchall()]
        return jsonify(offres)

    except Exception as erreur:
        print("Erreur affichage offres :", erreur)
        return jsonify({
            "message": "Erreur lors du chargement des offres."
        }), 500

    finally:
        conn.close()

# ==============================
# MODIFIER UNE OFFRE
# ==============================
@app.route("/api/entreprises/<int:id_entreprise>/offres", methods=["GET"])
def offres_entreprise(id_entreprise):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM offres
            WHERE id_entreprise = ?
            ORDER BY id DESC
        """, (id_entreprise,))

        return jsonify([dict(row) for row in cursor.fetchall()])

    except Exception as erreur:
        print("Erreur chargement offres :", erreur)
        return jsonify({
            "message": "Erreur lors du chargement des offres."
        }), 500

    finally:
        conn.close()
@app.route("/api/offres/<int:id_offre>", methods=["PUT"])
def modifier_offre(id_offre):

    data = request.get_json(silent=True) or {}
    id_entreprise = data.get("id_entreprise")

    if not id_entreprise:
        return jsonify({"message": "Entreprise non identifiée."}), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT id FROM offres
            WHERE id = ? AND id_entreprise = ?
        """, (id_offre, id_entreprise))

        if cursor.fetchone() is None:
            return jsonify({"message": "Offre introuvable."}), 404

        cursor.execute("""
            UPDATE offres
            SET titre = ?, domaine = ?, ville = ?,
                duree = ?, type_stage = ?, description = ?,
                competences = ?, date_limite = ?, places = ?
            WHERE id = ? AND id_entreprise = ?
        """, (
            data.get("titre"),
            data.get("domaine"),
            data.get("ville"),
            data.get("duree"),
            data.get("type_stage"),
            data.get("description", ""),
            data.get("competences", ""),
            data.get("date_limite", ""),
            data.get("places", 1),
            id_offre,
            id_entreprise
        ))

        conn.commit()

        return jsonify({"message": "Offre modifiée avec succès !"})

    except Exception as erreur:
        conn.rollback()
        print("Erreur modification :", erreur)
        return jsonify({"message": "Erreur lors de la modification."}), 500

    finally:
        conn.close()


# ==============================
# CHANGER LE STATUT D'UNE OFFRE
# ==============================

@app.route("/api/offres/<int:id_offre>/statut", methods=["PATCH"])
def changer_statut_offre(id_offre):

    data = request.get_json(silent=True) or {}
    id_entreprise = data.get("id_entreprise")
    statut = data.get("statut")

    if statut not in ["Active", "Fermée"]:
        return jsonify({"message": "Statut invalide."}), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            UPDATE offres
            SET statut = ?
            WHERE id = ? AND id_entreprise = ?
        """, (statut, id_offre, id_entreprise))

        if cursor.rowcount == 0:
            return jsonify({"message": "Offre introuvable."}), 404

        conn.commit()

        return jsonify({"message": "Statut modifié avec succès !"})

    finally:
        conn.close()


# ==============================
# SUPPRIMER UNE OFFRE
# ==============================

@app.route("/api/offres/<int:id_offre>", methods=["DELETE"])
def supprimer_offre(id_offre):

    id_entreprise = request.args.get("id_entreprise")

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT id FROM offres
            WHERE id = ? AND id_entreprise = ?
        """, (id_offre, id_entreprise))

        if cursor.fetchone() is None:
            return jsonify({"message": "Offre introuvable."}), 404

        cursor.execute("""
            SELECT COUNT(*) FROM candidatures
            WHERE id_offre = ?
        """, (id_offre,))

        if cursor.fetchone()[0] > 0:
            return jsonify({
                "message": "Impossible de supprimer cette offre car elle contient des candidatures."
            }), 409

        cursor.execute(
            "DELETE FROM offres WHERE id = ?",
            (id_offre,)
        )

        conn.commit()

        return jsonify({"message": "Offre supprimée avec succès !"})

    finally:
        conn.close()


# ==============================
# CANDIDATURES D'UNE ENTREPRISE
# ==============================

@app.route("/api/entreprises/<int:id_entreprise>/candidatures", methods=["GET"])
def candidatures_entreprise(id_entreprise):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT
                c.id,
                ca.nom,
                ca.prenom,
                ca.email,
                ca.telephone,
                o.id AS id_offre,
                o.titre AS titre_offre,
                c.cv,
                c.lettre_motivation,
                c.statut
            FROM candidatures c
            JOIN candidats ca ON c.id_candidat = ca.id
            JOIN offres o ON c.id_offre = o.id
            WHERE o.id_entreprise = ?
            ORDER BY c.id DESC
        """, (id_entreprise,))

        return jsonify([dict(row) for row in cursor.fetchall()])

    finally:
        conn.close()


# ==============================
# ACCEPTER / REFUSER UNE CANDIDATURE
# ==============================

@app.route("/api/candidatures/<int:id_candidature>/statut", methods=["PATCH"])
def modifier_statut_candidature(id_candidature):

    data = request.get_json(silent=True) or {}

    id_entreprise = data.get("id_entreprise")
    statut = data.get("statut")

    if statut not in ["Acceptée", "Refusée", "En attente"]:
        return jsonify({"message": "Statut invalide."}), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            UPDATE candidatures
            SET statut = ?
            WHERE id = ?
            AND id_offre IN (
                SELECT id FROM offres WHERE id_entreprise = ?
            )
        """, (statut, id_candidature, id_entreprise))

        if cursor.rowcount == 0:
            return jsonify({"message": "Candidature introuvable."}), 404

        conn.commit()

        return jsonify({"message": "Statut de la candidature modifié !"})

    finally:
        conn.close()


# ==============================
# AFFICHER / ENVOYER LES CANDIDATURES
# ==============================


@app.route("/api/etudiants/candidatures", methods=["GET"])
def candidatures_etudiant():

    email = request.args.get("email", "").strip().lower()

    if not email:
        return jsonify({
            "message": "Email étudiant manquant."
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT
                c.id,
                c.id_offre,
                o.titre AS titre_offre,
                o.entreprise,
                o.domaine,
                o.ville,
                c.statut
            FROM candidatures c
            JOIN candidats ca ON c.id_candidat = ca.id
            JOIN offres o ON c.id_offre = o.id
            WHERE LOWER(ca.email) = ?
            ORDER BY c.id DESC
        """, (email,))

        candidatures = [dict(row) for row in cursor.fetchall()]

        return jsonify(candidatures)

    except Exception as erreur:
        print("Erreur candidatures étudiant :", erreur)
        return jsonify({
            "message": "Erreur lors du chargement des candidatures."
        }), 500

    finally:
        conn.close()


@app.route("/candidatures", methods=["POST"])
def ajouter_candidature():

    data = request.form

    champs = ["nom", "prenom", "email", "telephone", "id_offre"]

    for champ in champs:
        if not data.get(champ):
            return jsonify({
                "message": "Veuillez remplir tous les champs obligatoires."
            }), 400

    cv = request.files.get("cv")
    lettre = request.files.get("lettre_motivation")

    if not cv or not cv.filename or not lettre or not lettre.filename:
        return jsonify({
            "message": "Veuillez ajouter le CV et la lettre de motivation."
        }), 400

    if not cv.filename.lower().endswith(".pdf") or not lettre.filename.lower().endswith(".pdf"):
        return jsonify({
            "message": "Les fichiers doivent être au format PDF."
        }), 400

    try:
        id_offre = int(data["id_offre"])
    except (ValueError, TypeError):
        return jsonify({"message": "Identifiant de l'offre invalide."}), 400

    conn = get_connection()
    cursor = conn.cursor()

    nom_cv = None
    nom_lettre = None

    try:
        cursor.execute("""
            SELECT id FROM offres
            WHERE id = ? AND statut = 'Active'
        """, (id_offre,))

        if cursor.fetchone() is None:
            return jsonify({
                "message": "Cette offre n'existe pas ou n'est plus active."
            }), 404

        nom_cv = str(uuid.uuid4()) + "_" + secure_filename(cv.filename)
        nom_lettre = str(uuid.uuid4()) + "_" + secure_filename(lettre.filename)

        cv.save(os.path.join(UPLOAD_FOLDER, nom_cv))
        lettre.save(os.path.join(UPLOAD_FOLDER, nom_lettre))

        cursor.execute("""
            INSERT INTO candidats (nom, prenom, email, telephone)
            VALUES (?, ?, ?, ?)
        """, (
            data["nom"],
            data["prenom"],
            data["email"],
            data["telephone"]
        ))

        id_candidat = cursor.lastrowid

        cursor.execute("""
            INSERT INTO candidatures
            (id_candidat, id_offre, cv, lettre_motivation, statut)
            VALUES (?, ?, ?, ?, 'En attente')
        """, (
            id_candidat,
            id_offre,
            nom_cv,
            nom_lettre
        ))

        conn.commit()

        return jsonify({
            "message": "Candidature envoyée avec succès !"
        }), 201

    except Exception as erreur:
        conn.rollback()

        for nom_fichier in [nom_cv, nom_lettre]:
            if nom_fichier:
                chemin = os.path.join(UPLOAD_FOLDER, nom_fichier)
                if os.path.exists(chemin):
                    os.remove(chemin)

        print("Erreur candidature :", erreur)

        return jsonify({
            "message": "Erreur lors de l'enregistrement de la candidature."
        }), 500

    finally:
        conn.close()


# ==============================
# TELECHARGER LES DOCUMENTS
# ==============================

@app.route("/uploads/<path:nom_fichier>")
def telecharger_document(nom_fichier):
    return send_from_directory(UPLOAD_FOLDER, nom_fichier)


# ==============================
# LANCEMENT DU SERVEUR
# ==============================

@app.route("/api/offres", methods=["POST"])
def ajouter_offre():

    data = request.get_json(silent=True) or {}

    champs = [
        "id_entreprise",
        "titre",
        "domaine",
        "type_stage",
        "ville",
        "duree",
        "description"
    ]

    for champ in champs:
        if not data.get(champ):
            return jsonify({
                "message": "Veuillez remplir tous les champs obligatoires."
            }), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Vérifier que l'entreprise existe
        cursor.execute(
            "SELECT name FROM entreprises WHERE id = ?",
            (data["id_entreprise"],)
        )

        entreprise = cursor.fetchone()

        if entreprise is None:
            return jsonify({
                "message": "Entreprise introuvable."
            }), 404

        # Ajouter l'offre
        cursor.execute("""
            INSERT INTO offres (
                titre,
                entreprise,
                domaine,
                ville,
                duree,
                type_stage,
                description,
                competences,
                id_entreprise,
                date_limite,
                places,
                statut,
                date_creation
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["titre"],
            entreprise["name"],
            data["domaine"],
            data["ville"],
            data["duree"],
            data["type_stage"],
            data["description"],
            data.get("competences", ""),
            data["id_entreprise"],
            data.get("date_limite"),
            data.get("places", 1),
            "Active",
            date.today().isoformat()
        ))

        conn.commit()

        return jsonify({
            "message": "Offre ajoutée avec succès !",
            "id": cursor.lastrowid
        }), 201

    except Exception as erreur:
        conn.rollback()
        print("Erreur ajout offre :", erreur)

        return jsonify({
            "message": "Erreur lors de l'ajout de l'offre."
        }), 500

    finally:
        conn.close()

    
@app.route("/api/etudiants/register", methods=["POST"])
def register_etudiant():
    data = request.get_json() or {}

    nom = data.get("nom", "").strip()
    prenom = data.get("prenom", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not nom or not prenom or not email or not password:
        return jsonify({"message": "Veuillez remplir tous les champs."}), 400

    if len(password) < 8:
        return jsonify({"message": "Le mot de passe doit contenir au moins 8 caractères."}), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT id FROM candidats
            WHERE LOWER(email) = ? AND password_hash IS NOT NULL
        """, (email,))

        if cursor.fetchone():
            return jsonify({"message": "Cette adresse email possède déjà un compte."}), 409

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO candidats (nom, prenom, email, password_hash)
            VALUES (?, ?, ?, ?)
        """, (nom, prenom, email, password_hash))

        conn.commit()

        return jsonify({
            "message": "Compte étudiant créé avec succès."
        }), 201

    except Exception as erreur:
        print("Erreur inscription étudiant :", erreur)
        return jsonify({"message": "Erreur lors de la création du compte."}), 500

    finally:
        conn.close()


@app.route("/api/etudiants/login", methods=["POST"])
def login_etudiant():
    data = request.get_json() or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"message": "Veuillez saisir votre email et votre mot de passe."}), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT id, nom, prenom, email, password_hash
            FROM candidats
            WHERE LOWER(email) = ?
              AND password_hash IS NOT NULL
            ORDER BY id ASC
            LIMIT 1
        """, (email,))

        student = cursor.fetchone()

        if not student or not check_password_hash(student["password_hash"], password):
            return jsonify({"message": "Email ou mot de passe incorrect."}), 401

        return jsonify({
            "message": "Connexion réussie.",
            "student": {
                "id": student["id"],
                "nom": student["nom"],
                "prenom": student["prenom"],
                "name": student["prenom"] + " " + student["nom"],
                "email": student["email"]
            }
        }), 200

    except Exception as erreur:
        print("Erreur connexion étudiant :", erreur)
        return jsonify({"message": "Erreur lors de la connexion."}), 500

    finally:
        conn.close()


if __name__ == "__main__":
    app.run(debug=True, port=5000)
