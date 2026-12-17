# -*- coding: utf-8 -*-
"""nettoyer_resources.py : convertit les ressources fournies en textes UTF-8 propres.

- XLSX (24 gouvernorats) -> .txt lisibles (anciens .txt etaient illisibles).
- orientation.db -> offres_2026_extraites.csv (donnees 2026 sourcées, pour le RAG).

A lancer avant indexer_orientation.py.
"""
import csv
import sqlite3
from pathlib import Path
from openpyxl import load_workbook

DIR = Path(__file__).parent
SRC = DIR.parent / "resources"
DOCS = DIR / "documents_orientation"
DB = DIR / "orientation.db"
DOCS.mkdir(exist_ok=True)

def convertir_xlsx():
    nb = 0
    for f in sorted(SRC.glob("*.xlsx")):
        wb = load_workbook(f, data_only=True, read_only=True)
        lignes = []
        for ws in wb.worksheets:
            lignes.append(f"== Feuille : {ws.title} ==")
            for row in ws.iter_rows(values_only=True):
                cells = [str(v).strip() for v in row if v is not None and str(v).strip()]
                if cells:
                    lignes.append("\t".join(cells))
        out = DOCS / (f.stem + ".txt")
        out.write_text("\n".join(lignes) + "\n", encoding="utf-8")
        nb += 1
    return nb

def exporter_db():
    con = sqlite3.connect(f"{DB.resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = con.execute("""
        SELECT f.nom AS faculte, f.ville, s.nom AS section, o.formation,
               o.score_min, o.score_statut, o.score_annee_reference, o.annee,
               o.capacite, o.fs_formule, o.page_source, o.source_donnees
        FROM offre o JOIN faculte f ON f.id=o.faculte_id
        JOIN section s ON s.id=o.section_id ORDER BY o.id
    """).fetchall()
    con.close()
    out = DOCS / "offres_2026_extraites.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows([dict(r) for r in rows])
    return len(rows)

if __name__ == "__main__":
    n = convertir_xlsx()
    m = exporter_db()
    print(f"{n} XLSX convertis en TXT UTF-8 dans {DOCS.name}")
    print(f"{m} offres exportees dans offres_2026_extraites.csv")
