# -*- coding: utf-8 -*-
# creer_base_orientation.py : cree orientation.db (SQLite) pour le chatbot d'orientation.
# Donnees de demonstration (fictives mais structurees) : facultes, sections, offres (scores dates), favoris.
# Les scores sont indicatifs (annee 2024) : a remplacer par les seuils officiels verifies.
import sqlite3
from pathlib import Path
from datetime import date

DB = Path(__file__).parent / "orientation.db"

FACULTES = [
    # (id, nom, ville, latitude, longitude, site_web)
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
    # (id, nom, domaine)
    (1, "Mathématiques", "sciences"),
    (2, "Sciences expérimentales", "sciences"),
    (3, "Sciences techniques", "technique"),
    (4, "Économie et gestion", "gestion"),
    (5, "Informatique", "informatique"),
    (6, "Lettres", "lettres"),
    (7, "Sport", "sport"),
]

# (faculte_id, section_id, score_min, annee, capacite, formation)
OFFRES = [
    (1, 1, 120.0, 2024, 120, "Licence en Sciences de l'Informatique"),
    (1, 5, 135.0, 2024, 60,  "Licence en Sciences de l'Informatique"),
    (1, 3, 110.0, 2024, 90,  "Licence en Sciences de l'Informatique"),
    (2, 1, 95.0,  2024, 150, "Licence Appliquee en Technologies de l'Informatique"),
    (2, 3, 90.0,  2024, 150, "Licence Appliquee en Genie Electrique"),
    (2, 5, 105.0, 2024, 120, "Licence Appliquee en Technologies de l'Informatique"),
    (3, 1, 150.0, 2024, 200, "Licence en Informatique"),
    (3, 2, 130.0, 2024, 180, "Licence en Informatique"),
    (4, 1, 175.0, 2024, 120, "Cycle Ingenieur Informatique"),
    (4, 5, 185.0, 2024, 60,  "Cycle Ingenieur Informatique"),
    (5, 4, 110.0, 2024, 300, "Licence en Informatique de Gestion"),
    (5, 1, 115.0, 2024, 150, "Licence en Informatique de Gestion"),
    (6, 1, 100.0, 2024, 100, "Licence en Informatique & Multimedia"),
    (6, 5, 115.0, 2024, 80,  "Licence en Informatique & Multimedia"),
    (6, 3, 95.0,  2024, 100, "Licence en Informatique & Multimedia"),
    (7, 4, 100.0, 2024, 350, "Licence en Informatique de Gestion"),
    (8, 1, 92.0,  2024, 140, "Licence Appliquee en Technologies de l'Informatique"),
    (8, 5, 100.0, 2024, 100, "Licence Appliquee en Technologies de l'Informatique"),
    (9, 1, 140.0, 2024, 180, "Licence en Informatique"),
    (9, 2, 125.0, 2024, 160, "Licence en Informatique"),
    (10, 1, 105.0, 2024, 120, "Licence en Technologies de l'Information et Communication"),
    (10, 3, 98.0,  2024, 120, "Licence en Technologies de l'Information et Communication"),
    (11, 1, 185.0, 2024, 200, "Cycle Ingenieur"),
    (11, 3, 175.0, 2024, 200, "Cycle Ingenieur"),
    (12, 4, 120.0, 2024, 150, "Licence en Business Computing"),
    (12, 1, 125.0, 2024, 100, "Licence en Business Computing"),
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
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        faculte_id INTEGER, section_id INTEGER,
        score_min REAL, annee INTEGER, capacite INTEGER, formation TEXT,
        FOREIGN KEY(faculte_id) REFERENCES faculte(id),
        FOREIGN KEY(section_id) REFERENCES section(id))""")
    cur.execute("""CREATE TABLE favori(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT, faculte_id INTEGER, cree_le TEXT,
        FOREIGN KEY(faculte_id) REFERENCES faculte(id))""")
    cur.executemany("INSERT INTO faculte VALUES(?,?,?,?,?,?)", FACULTES)
    cur.executemany("INSERT INTO section VALUES(?,?,?)", SECTIONS)
    cur.executemany("INSERT INTO offre(faculte_id,section_id,score_min,annee,capacite,formation) VALUES(?,?,?,?,?,?)", OFFRES)
    con.commit(); con.close()
    return chemin

if __name__ == "__main__":
    creer()
    con = sqlite3.connect(DB)
    n = con.execute("SELECT count(*) FROM faculte").fetchone()[0]
    m = con.execute("SELECT count(*) FROM offre").fetchone()[0]
    con.close()
    print(f"{n} facultes, {m} offres dans {DB.name} (annee 2024, donnees de demonstration)")
