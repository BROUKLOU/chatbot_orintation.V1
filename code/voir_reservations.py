import sqlite3, sys
con = sqlite3.connect('bibliotheque.db')
if '--vider' in sys.argv:
    con.execute('DELETE FROM reservations'); con.commit(); print('Table vidée.')
for r in con.execute('SELECT id, livre_id, lecteur, statut, jeton, expire_le FROM reservations'):
    print(r)
con.close()
