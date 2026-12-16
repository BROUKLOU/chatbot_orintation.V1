import sqlite3
import unicodedata
from pathlib import Path

DB = Path(__file__).parent / "bibliotheque.db"


def norm(texte):
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def chercher_disponibilite(titre: str) -> str:
    """Cherche un livre par titre et renvoie ses exemplaires disponibles."""
    # titre : texte choisi par le modèle, donc non fiable
    # base ouverte en LECTURE SEULE : le modèle ne peut rien modifier
    con = sqlite3.connect(f"{DB.resolve().as_uri()}?mode=ro", uri=True)
    try:
        # requête PARAMÉTRÉE : le titre est une donnée, jamais du SQL
        lignes = con.execute(
            "SELECT titre, exemplaires_dispo, exemplaires_total, retour_prevu "
            "FROM livres WHERE titre_norm LIKE ? LIMIT 5",
            (f"%{norm(titre)}%",)).fetchall()
    finally:
        con.close()
    if not lignes:
        return f"Aucun livre trouvé pour « {titre} »."
    resultats = []
    for t, dispo, total, retour in lignes:
        if dispo > 0:
            resultats.append(f"{t} : {dispo} exemplaire(s) disponible(s) sur {total}.")
        else:
            suite = f" Retour prévu le {retour}." if retour else ""
            resultats.append(f"{t} : aucun exemplaire disponible (0 sur {total}).{suite}")
    return "\n".join(resultats)


if __name__ == "__main__":
    print(chercher_disponibilite("beton"))
