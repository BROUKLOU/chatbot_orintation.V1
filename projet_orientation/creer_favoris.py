# -*- coding: utf-8 -*-
"""creer_favoris.py : crée la table favori dans orientation.db.
(Équivalent orientation du script code/creer_reservations.py du TP)
Usage: python creer_favoris.py
"""
import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "orientation.db"
con = sqlite3.connect(DB)
con.execute("""CREATE TABLE IF NOT EXISTS favori (
    id INTEGER PRIMARY KEY,
    session_id TEXT NOT NULL,
    faculte_id INTEGER NOT NULL,
    cree_le TEXT NOT NULL
)""")
con.commit(); con.close()
print("Table favori prête.")
