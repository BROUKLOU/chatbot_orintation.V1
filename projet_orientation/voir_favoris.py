# -*- coding: utf-8 -*-
"""voir_favoris.py : affiche (ou vide) la table favori d'orientation.db.
(Equivalent orientation du script code/voir_reservations.py)
Usage: python voir_favoris.py          -> liste
       python voir_favoris.py --vider  -> vide la table
"""
import sqlite3, sys
from pathlib import Path

DB = Path(__file__).parent / "orientation.db"
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
if '--vider' in sys.argv:
    con.execute('DELETE FROM favori'); con.commit(); print('Table favori videe.')
rows = con.execute('SELECT id, session_id, faculte_id, cree_le FROM favori ORDER BY id DESC').fetchall()
if not rows:
    print('(aucun favori)')
for r in rows:
    print(dict(r))
con.close()
