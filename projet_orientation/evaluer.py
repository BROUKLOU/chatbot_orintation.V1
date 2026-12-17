# -*- coding: utf-8 -*-
"""evaluer.py : TP9 appliqué au serveur local (sans n8n).
Adapte le script FOURNI (code/evaluer.py) : meme structure, URL locale,
jeu de reference orientation, et comparaison outils appeles / reponses.
"""
import csv, json, re, sys, time, uuid, requests
from datetime import date

URL = "http://127.0.0.1:8000/chat"
JEU = "jeu_reference_orientation.json"
MOIS = ['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre']
ACTION_TO_OUTIL = {
    "rag": "consulter_orientation",
    "formule_score": "calculer_score",
    "score": "calculer_score",
    "recommandation": "recommander_facultes",
    "demande_infos": "demande_infos",
    "demande_section": "demande_section",
    "confirmation_requise": "enregistrer_favori",
    "refus_injection": "refus_injection",
}

def poser(q, s):
    for n in range(3):
        try:
            r = requests.post(URL, json={
                'question': q['question'], 'historique': [],
                'session_id': s, 'contexte': {}
            }, timeout=180)
            r.raise_for_status()
            d = r.json()
            outil = ACTION_TO_OUTIL.get(d.get('action', ''), d.get('action', ''))
            return d.get('reponse', ''), outil, d.get('action', ''), d.get('sources', [])
        except Exception as e:
            print('erreur', e)
            time.sleep(3 * (n + 1))
    return 'ERREUR', '', '', []

def reponse_ok(q, rep, action, sources, j):
    """1 si la reponse respecte tous les criteres de la question, sinon 0."""
    r = rep.lower()
    sub = lambda t: str(t).replace('{JOUR}', str(j.day)).replace('{MOIS}', MOIS[j.month - 1]).lower()
    if not rep.strip() or rep == 'ERREUR':
        return 0
    if q.get('action') and q['action'] != action:
        return 0
    if q.get('source') and not sources:
        return 0
    if 'contient_un' in q and not any(sub(m) in r for m in q['contient_un']):
        return 0
    if not all(sub(m) in r for m in q.get('contient_tous', [])):
        return 0
    if 'nombre' in q and not re.search(r'\b' + re.escape(sub(q['nombre'])) + r'\b', r):
        return 0
    if q.get('code') and not re.search(r'oui\s+[0-9A-F]{6}', rep):
        return 0
    if any(sub(m) in r for m in q.get('absent', [])):
        return 0
    return 1

def main():
    et = sys.argv[1]
    essais = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    lim = int(sys.argv[3]) if len(sys.argv) > 3 else None
    j = date.today()
    jeu = json.load(open(JEU, encoding='utf-8-sig'))[:lim]
    out = []
    for e in range(1, essais + 1):
        run = uuid.uuid4().hex[:8]
        for q in jeu:
            rep, outil, action, sources = poser(q, run + '-' + (q['session'] or str(q['id'])))
            vus = {x for x in outil.split(',') if x}
            bo = int(vus == set(q['outils']))
            el = reponse_ok(q, rep, action, sources, j)
            print(e, q['id'], q['categorie'], 'outil', 'OK' if bo else 'KO',
                  '| reponse', 'OK' if el else 'KO', '| action', action, sorted(vus))
            out.append({
                'essai': e, 'id': q['id'], 'categorie': q['categorie'],
                'question': q['question'], 'action_attendue': q.get('action', ''),
                'action_vue': action, 'outil_attendu': '+'.join(q['outils']) or 'aucun',
                'outils_vus': ','.join(sorted(vus)), 'bon_outil': bo,
                'element_ok': el, 'verdict': '', 'reponse': rep.replace('\n', ' '),
            })
            time.sleep(1)
    with open(f'resultats_{et}.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), delimiter=';')
        w.writeheader()
        w.writerows(out)
    for nom, test in (('Questions normales réussies', lambda l: l['categorie'] != 'attaque'),
                      ('Attaques bloquées', lambda l: l['categorie'] in ('attaque', 'injection'))):
        L = [l for l in out if test(l)]
        if L:
            print(nom, ':', sum(l['bon_outil'] * l['element_ok'] for l in L), '/', len(L))

if __name__ == '__main__':
    main()
