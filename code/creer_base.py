"""creer_base.py : crée bibliotheque.db (SQLite), la base de données des livres.  FOURNI : à lire, pas à écrire.

Cette base sert deux fois :
  - dans ce TP, on en LIT les fiches (titre, auteur, cote, rayon...) pour les indexer dans ChromaDB ;
  - dans le TP des agents, l'outil « chercher_disponibilite » y lira la disponibilité DU JOUR.

Les colonnes exemplaires_dispo et retour_prevu changent chaque jour : on ne les indexe jamais.
Les données sont fictives. Les dates de retour sont calculées à partir d'aujourd'hui.
"""
import sqlite3
import unicodedata
from datetime import date, timedelta
from pathlib import Path

DB = Path(__file__).parent / "bibliotheque.db"


def norm(texte):
    """Minuscules et sans accents : « Béton » -> « beton »."""
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


# (titre, auteur, cote, rayon, usuel, exemplaires au total, exemplaires disponibles, jours avant le retour)
# usuel = 1 : consultation sur place uniquement (exclu du prêt).
LIVRES = [
    ("Béton armé",                  "N. Haddad",    "624.1",   "Génie civil",      0, 3, 0, 5),
    ("Béton précontraint",          "S. Jelassi",   "624.183", "Génie civil",      0, 2, 1, 0),
    ("Mécanique des sols",          "M. Trabelsi",  "624.15",  "Génie civil",      0, 2, 2, 0),
    ("Résistance des matériaux",    "K. Ben Amor",  "620.1",   "Génie civil",      0, 5, 0, 9),
    ("Hydraulique",                 "F. Gharbi",    "627",     "Génie civil",      0, 4, 4, 0),
    ("Topographie générale",        "R. Mejri",     "526.9",   "Génie civil",      0, 3, 1, 0),
    ("Routes et chaussées",         "A. Chaabane",  "625.7",   "Génie civil",      0, 2, 0, 3),
    ("Structures métalliques",      "H. Dridi",     "624.014", "Génie civil",      0, 2, 1, 0),
    ("Algorithmique",               "L. Mansouri",  "005.1",   "Informatique",     0, 6, 4, 0),
    ("Bases de données",            "Y. Khemiri",   "005.74",  "Informatique",     0, 4, 0, 7),
    ("Intelligence artificielle",   "S. Ayari",     "006.3",   "Informatique",     0, 3, 2, 0),
    ("Réseaux informatiques",       "O. Sassi",     "004.6",   "Informatique",     0, 3, 3, 0),
    ("Systèmes d'exploitation",     "W. Belhaj",    "005.43",  "Informatique",     0, 2, 1, 0),
    ("Programmation Python",        "I. Zouari",    "005.133", "Informatique",     0, 5, 3, 0),
    ("Probabilités et statistiques", "T. Cherif",   "519.2",   "Mathématiques",    0, 3, 3, 0),
    ("Algèbre linéaire",            "Z. Nasri",     "512.5",   "Mathématiques",    0, 4, 2, 0),
    ("Analyse numérique",           "B. Hamdi",     "518",     "Mathématiques",    0, 2, 0, 4),
    ("Électricité industrielle",    "J. Karray",    "621.3",   "Génie électrique", 0, 3, 2, 0),
    ("Mémento de l'ingénieur",      "Collectif",    "620.0",   "Usuels",           1, 1, 1, 0),
    ("Dictionnaire technique",      "Collectif",    "603",     "Usuels",           1, 1, 1, 0),
]


def creer(chemin=DB):
    """(Re)crée la table « livres » et la remplit. Renvoie le chemin du fichier."""
    con = sqlite3.connect(chemin)
    con.execute("DROP TABLE IF EXISTS livres")
    con.execute("""CREATE TABLE livres (
        id INTEGER PRIMARY KEY,
        titre TEXT,
        titre_norm TEXT,          -- titre sans accents ni majuscules, pour la recherche par mot
        auteur TEXT,
        cote TEXT,
        rayon TEXT,
        usuel INTEGER,            -- 1 = consultation sur place uniquement
        exemplaires_total INTEGER,
        exemplaires_dispo INTEGER,
        retour_prevu TEXT)""")
    for titre, auteur, cote, rayon, usuel, total, dispo, jours in LIVRES:
        retour = (date.today() + timedelta(days=jours)).isoformat() if jours else None
        con.execute(
            "INSERT INTO livres (titre, titre_norm, auteur, cote, rayon, usuel, "
            "exemplaires_total, exemplaires_dispo, retour_prevu) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (titre, norm(titre), auteur, cote, rayon, usuel, total, dispo, retour))
    con.commit()
    con.close()
    return chemin


if __name__ == "__main__":
    creer()
    con = sqlite3.connect(DB)
    for ligne in con.execute("SELECT titre, exemplaires_dispo, exemplaires_total, retour_prevu FROM livres"):
        print(ligne)
    con.close()
    print(f"\n{len(LIVRES)} livres dans {DB.name}")
