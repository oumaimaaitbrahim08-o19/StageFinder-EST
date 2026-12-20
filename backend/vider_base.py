from database import get_connection

conn = get_connection()
cursor = conn.cursor()

try:
    cursor.execute("DELETE FROM candidatures")
    cursor.execute("DELETE FROM offres")
    cursor.execute("DELETE FROM candidats")
    cursor.execute("DELETE FROM entreprises")

    cursor.execute("""
        DELETE FROM sqlite_sequence
        WHERE name IN (
            'candidatures',
            'offres',
            'candidats',
            'entreprises'
        )
    """)

    conn.commit()

    print("Toutes les données ont été supprimées !")

except Exception as erreur:
    conn.rollback()
    print("Erreur :", erreur)

finally:
    conn.close()