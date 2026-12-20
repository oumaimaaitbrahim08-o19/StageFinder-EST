from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import os

from database import init_db, get_all_offres

app = Flask(__name__)

CORS(app)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

init_db()


@app.route("/")
def afficher_page():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/offres", methods=["GET"])
def afficher_offres():
    offres = get_all_offres()
    return jsonify(offres)


if __name__ == "__main__":
    app.run(debug=True, port=5000)