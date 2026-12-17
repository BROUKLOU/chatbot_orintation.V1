# -*- coding: utf-8 -*-
# creer_base_orientation.py : cree orientation.db (SQLite) pour le chatbot d'orientation.
# Donnees 2026 : guide d'orientation MESRS 2026 + guide de capacites 2026 (resources/).
# IMPORTANT : le "score_min" stocke le dernier score oriente 2025 (indicateur),
# pas un seuil officiel 2026. Le guide 2026 precise que les seuils ne sont pas
# fixes a l'avance et dependent du rang/competition (guide2026.pdf p.26).
import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "orientation.db"

FACULTES = [
    (1, "ISI Tunis (Institut Superieur d'Informatique)", "Tunis", 36.8131, 10.0639, "http://www.isi.rnu.tn"),
    (2, "ISET Radès", "Radès", 36.7681, 10.2753, "http://www.isetr.rnu.tn"),
    (3, "FST Tunis (Faculte des Sciences de Tunis)", "Tunis", 36.8336, 10.1478, "https://fst.rnu.tn"),
    (4, "ENSI (Ecole Nationale des Sciences de l'Informatique)", "Manouba", 36.8138, 10.0636, "https://www.ensi.rnu.tn"),
    (5, "ISG Tunis (Institut Superieur de Gestion)", "Tunis", 36.8426, 10.1972, "http://www.isg.rnu.tn"),
    (6, "ISIMS (Institut Superieur d'Informatique et Multimedia de Sfax)", "Sfax", 34.7398, 10.7603, "http://www.isimsf.rnu.tn"),
    (7, "FSEGS Sfax (Faculte des Sciences Economiques et de Gestion)", "Sfax", 34.7375, 10.7485, "https://fsegs.rnu.tn"),
    (8, "ISET Nabeul", "Nabeul", 36.4561, 10.7376, "http://www.isetn.rnu.tn"),
    (9, "FST Sfax (Faculte des Sciences de Sfax)", "Sfax", 34.7390, 10.7290, "http://www.fss.rnu.tn"),
    (10, "ISITCom Hammam Sousse", "Sousse", 35.8629, 10.6031, "http://www.isitcom.rnu.tn"),
    (11, "ENIT (Ecole Nationale d'Ingenieurs de Tunis)", "Tunis", 36.8319, 10.1460, "http://www.enit.rnu.tn"),
    (12, "ESEN (Ecole Superieure d'Economie Numerique)", "Manouba", 36.8085, 10.0738, "https://www.esen.tn"),
]

SECTIONS = [
    (1, "Mathématiques", "sciences"),
    (2, "Sciences expérimentales", "sciences"),
    (3, "Sciences techniques", "technique"),
    (4, "Économie et gestion", "gestion"),
    (5, "Informatique", "informatique"),
    (6, "Lettres", "lettres"),
    (7, "Sport", "sport"),
]

# (id, faculte_id, section_id, score_min, annee_campagne, capacite, formation,
#  score_statut, score_annee_reference, source_donnees, fs_formule, page_source)
OFFRES = [
    (1, 1, 1, 182.4, 2026, 25, "Licence en Sciences de l'Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.81 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 81),
    (2, 1, 5, 192.55, 2026, 48, "Licence en Sciences de l'Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.81 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Algo)/2", 81),
    (3, 1, 3, 178.78, 2026, 2, "Licence en Sciences de l'Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.81 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 81),
    (4, 2, 1, 132.82, 2026, 14, "Licence Appliquee en Technologies de l'Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.88 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 88),
    (5, 2, 3, 146.46, 2026, 14, "Licence Appliquee en Genie Electrique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.88 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 88),
    (6, 2, 5, 160.67, 2026, 83, "Licence Appliquee en Technologies de l'Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.88 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Algo)/2", 88),
    (7, 3, 1, 119.82, 2026, 9, "Licence en Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.69 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 69),
    (8, 3, 2, 110.61, 2026, 17, "Licence en Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.69 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 69),
    (9, 4, 1, None, 2026, None, "Cycle Ingenieur Informatique", "non_communique", None, "etablissement a concours / non present dans le guide 2026 ; seuil non communique", None, None),
    (10, 4, 5, None, 2026, None, "Cycle Ingenieur Informatique", "non_communique", None, "etablissement a concours / non present dans le guide 2026 ; seuil non communique", None, None),
    (11, 5, 4, 143.77, 2026, 112, "Licence en Informatique de Gestion", "indicateur_2025", 2025, "guide_2026_tp.pdf p.57 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+ECO)/2", 57),
    (12, 5, 1, 126.81, 2026, 30, "Licence en Informatique de Gestion", "indicateur_2025", 2025, "guide_2026_tp.pdf p.57 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+M", 57),
    (13, 6, 1, 98.14, 2026, 53, "Licence en Informatique & Multimedia", "indicateur_2025", 2025, "guide_2026_tp.pdf p.83 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 83),
    (14, 6, 5, 128.1, 2026, 185, "Licence en Informatique & Multimedia", "indicateur_2025", 2025, "guide_2026_tp.pdf p.83 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Algo)/2", 83),
    (15, 6, 3, 155.49, 2026, 8, "Licence en Informatique & Multimedia", "indicateur_2025", 2025, "guide_2026_tp.pdf p.83 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 83),
    (16, 7, 4, 93.34, 2026, 559, "Licence en Informatique de Gestion", "indicateur_2025", 2025, "guide_2026_tp.pdf p.58 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+ECO)/2", 58),
    (17, 8, 1, 123.6, 2026, 10, "Licence Appliquee en Technologies de l'Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.89 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 89),
    (18, 8, 5, 151.61, 2026, 58, "Licence Appliquee en Technologies de l'Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.89 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Algo)/2", 89),
    (19, 9, 1, 99.4, 2026, 6, "Licence en Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.73 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+SP)/2", 73),
    (20, 9, 2, 73.11, 2026, 75, "Licence en Informatique", "indicateur_2025", 2025, "guide_2026_tp.pdf p.73 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+SP)/2", 73),
    (21, 10, 1, 136.78, 2026, 12, "Licence en Technologies de l'Information et Communication", "indicateur_2025", 2025, "guide_2026_tp.pdf p.82 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 82),
    (22, 10, 3, 171.65, 2026, 2, "Licence en Technologies de l'Information et Communication", "indicateur_2025", 2025, "guide_2026_tp.pdf p.82 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 82),
    (23, 11, 1, None, 2026, None, "Cycle Ingenieur", "non_communique", None, "etablissement a concours / non present dans le guide 2026 ; seuil non communique", None, None),
    (24, 11, 3, None, 2026, None, "Cycle Ingenieur", "non_communique", None, "etablissement a concours / non present dans le guide 2026 ; seuil non communique", None, None),
    (25, 12, 4, 150.01, 2026, 105, "Licence en Business Computing", "indicateur_2025", 2025, "guide_2026_tp.pdf p.69 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 69),
    (26, 12, 1, 122.76, 2026, 30, "Licence en Business Computing", "indicateur_2025", 2025, "guide_2026_tp.pdf p.69 (MESRS 2026) ; score=dernier oriente 2025 (indicateur, non critere 2026)", "FG+(M+Info)/2", 69),
]

def creer(chemin=DB):
    con = sqlite3.connect(chemin)
    cur = con.cursor()
    cur.execute("DROP TABLE IF EXISTS favori")
    cur.execute("DROP TABLE IF EXISTS offre")
    cur.execute("DROP TABLE IF EXISTS section")
    cur.execute("DROP TABLE IF EXISTS faculte")
    cur.execute("""CREATE TABLE faculte(
        id INTEGER PRIMARY KEY, nom TEXT, ville TEXT,
        latitude REAL, longitude REAL, site_web TEXT)""")
    cur.execute("""CREATE TABLE section(
        id INTEGER PRIMARY KEY, nom TEXT, domaine TEXT)""")
    cur.execute("""CREATE TABLE offre(
        id INTEGER PRIMARY KEY,
        faculte_id INTEGER, section_id INTEGER,
        score_min REAL, annee INTEGER, capacite INTEGER, formation TEXT,
        score_statut TEXT, score_annee_reference INTEGER,
        source_donnees TEXT, fs_formule TEXT, page_source INTEGER,
        FOREIGN KEY(faculte_id) REFERENCES faculte(id),
        FOREIGN KEY(section_id) REFERENCES section(id))""")
    cur.execute("""CREATE TABLE favori(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT, faculte_id INTEGER, cree_le TEXT,
        FOREIGN KEY(faculte_id) REFERENCES faculte(id))""")
    cur.executemany("INSERT INTO faculte VALUES(?,?,?,?,?,?)", FACULTES)
    cur.executemany("INSERT INTO section VALUES(?,?,?)", SECTIONS)
    cur.executemany("""INSERT INTO offre(id,faculte_id,section_id,score_min,annee,capacite,formation,
                     score_statut,score_annee_reference,source_donnees,fs_formule,page_source)
                     VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", OFFRES)
    con.commit(); con.close()
    return chemin

if __name__ == "__main__":
    creer()
    con = sqlite3.connect(DB)
    n = con.execute("SELECT count(*) FROM faculte").fetchone()[0]
    m = con.execute("SELECT count(*) FROM offre").fetchone()[0]
    a = con.execute("SELECT annee, count(*) FROM offre GROUP BY annee").fetchall()
    con.close()
    print(f"{n} facultes, {m} offres dans {DB.name} ({a})")
    print("score_min = indicateur du dernier oriente 2025 (non seuil officiel 2026)")
