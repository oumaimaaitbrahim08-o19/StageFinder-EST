import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_PATH = os.path.join(BASE_DIR, "database", "stagefinder.db")


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS entreprises (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            sector TEXT,
            city TEXT,
            address TEXT,
            manager TEXT,
            phone TEXT,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            description TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS offres (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titre TEXT NOT NULL,
            entreprise TEXT NOT NULL,
            domaine TEXT,
            ville TEXT,
            duree TEXT,
            type_stage TEXT,
            description TEXT,
            competences TEXT,
            id_entreprise INTEGER,
            date_limite TEXT,
            places INTEGER DEFAULT 1,
            statut TEXT DEFAULT 'Active',
            date_creation TEXT,
            FOREIGN KEY (id_entreprise) REFERENCES entreprises(id)
        )
    """)

    cursor.execute("PRAGMA table_info(offres)")
    colonnes = [colonne["name"] for colonne in cursor.fetchall()]

    migrations = {
        "id_entreprise": "INTEGER",
        "date_limite": "TEXT",
        "places": "INTEGER DEFAULT 1",
        "statut": "TEXT DEFAULT 'Active'",
        "date_creation": "TEXT"
    }

    for nom, definition in migrations.items():
        if nom not in colonnes:
            cursor.execute(
                f"ALTER TABLE offres ADD COLUMN {nom} {definition}"
            )

    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            prenom TEXT NOT NULL,
            email TEXT NOT NULL,
            telephone TEXT,
            password_hash TEXT
        )
    """)

    # Ajouter password_hash aux anciennes bases de données
    cursor.execute("PRAGMA table_info(candidats)")
    colonnes_candidats = [col["name"] for col in cursor.fetchall()]

    if "password_hash" not in colonnes_candidats:
        cursor.execute(
            "ALTER TABLE candidats ADD COLUMN password_hash TEXT"
        )

    # Un seul compte étudiant par adresse email
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_candidat_email_compte
        ON candidats(LOWER(email))
        WHERE password_hash IS NOT NULL
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidatures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_candidat INTEGER NOT NULL,
            id_offre INTEGER NOT NULL,
            cv TEXT NOT NULL,
            lettre_motivation TEXT NOT NULL,
            statut TEXT DEFAULT 'En attente',
            FOREIGN KEY (id_candidat) REFERENCES candidats(id),
            FOREIGN KEY (id_offre) REFERENCES offres(id)
        )
    """)

    conn.commit()
    conn.close()

def get_all_offres():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM offres
        WHERE statut = 'Active'
        ORDER BY id DESC
    """)

    offres = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return offres
