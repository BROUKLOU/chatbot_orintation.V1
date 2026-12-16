import sqlite3
con = sqlite3.connect('bibliotheque.db')
con.execute('''CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY,
    livre_id INTEGER NOT NULL,
    lecteur TEXT NOT NULL,
    cree_le TEXT NOT NULL,
    statut TEXT NOT NULL,
    jeton TEXT,       -- jeton et expire_le : utilisés dans le TP suivant
    expire_le TEXT)''')
con.commit(); con.close()
print('Table reservations prête.')
