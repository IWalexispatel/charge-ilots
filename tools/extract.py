"""Extrait les indicateurs hebdomadaires par îlot du classeur CALCUL_CHARGE__LOTS_2026.xlsx
vers un JSON {rows, meta} pour le dashboard.

Sources dans le classeur (mêmes plages que l'onglet DASHBOARD) :
- POSTES+GARNIES : semaine en AF, garnies réalisées AG:AO, postes total BZ:CH (lignes 5-57)
- OPÉRATEURS     : semaine en W, opérateurs prévus X:AF, réalisés AG:AO (cumul jours)
Garnies / op = garnies ÷ opérateurs réalisés (vide si 0 opérateur), comme dans DASHBOARD.
Rien n'est filtré : îlots sans saisie et semaines avec garnies sans opérateur restent dans le JSON.
Usage : python extract.py <classeur.xlsx> <sortie.json>
"""
import json, sys, datetime, os
import openpyxl
from openpyxl.utils import column_index_from_string as C
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classeur  # noqa: E402

ILOTS = ["ELE", "AUT", "CUB", "DIV", "SCH", "AER", "FED", "GAI", "PBA"]
NOMS = {"ELE": "Electronicon", "AUT": "Automobile", "CUB": "Cubic", "DIV": "Divers",
        "SCH": "Schneider", "AER": "Aéro", "FED": "Federal", "GAI": "Gaines",
        "PBA": "Petits bancs", "TOUS": "Tous les îlots"}


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def block(ws, week_col, first_col, rows=range(5, 58)):
    out = {}
    c0, cw = C(first_col), C(week_col)
    for r in rows:
        s = ws.cell(r, cw).value
        if isinstance(s, (int, float)):
            out[int(s)] = [num(ws.cell(r, c0 + i).value) for i in range(len(ILOTS))]
    return out


CODES = {"ELECTRONICON": "ELE", "AUTOMOBILE": "AUT", "CUBIC": "CUB", "DIVERS": "DIV", "SCHNEIDER": "SCH",
         "AÉRO": "AER", "AERO": "AER", "FEDERAL": "FED", "GAINES": "GAI", "PETITS BANCS": "PBA"}
CRENEAUX = ["Lun M", "Lun S", "Lun N", "Mar M", "Mar S", "Mar N", "Mer M", "Mer S", "Mer N",
            "Jeu M", "Jeu S", "Jeu N", "Ven M", "Ven S", "Ven N", "Sam M"]


def machines(wb):
    """Onglet GARNIES PAR MACHINES PAR ÎLOT : semaine en C, îlot D, réf. canettes E, fuseaux F,
    machine G, garnies par créneau H:W (lundi matin -> samedi matin)."""
    ws = wb["GARNIES PAR MACHINES PAR ÎLOT"]
    index, liste, rows = {}, [], []
    for r in ws.iter_rows(min_row=2, values_only=True):
        s, ilot = r[2], r[3]
        if not isinstance(s, (int, float)) or not isinstance(ilot, str):
            continue
        code = CODES.get(ilot.strip().upper())
        if not code:
            continue
        m = str(r[6]).strip()
        key = (code, m)
        if key not in index:
            index[key] = len(liste)
            liste.append({"ilot": code, "machine": m, "canette": None, "fuseaux": None})
        info = liste[index[key]]
        if r[4]:
            info["canette"] = str(r[4]).strip()
        if isinstance(r[5], (int, float)):
            info["fuseaux"] = int(r[5])
        vals = [v if isinstance(v, (int, float)) else None for v in r[7:23]]
        if all(v is None for v in vals):
            continue
        rows.append([int(s), index[key]] + [0 if v is None else (int(v) if float(v).is_integer() else v) for v in vals])
    return {"creneaux": CRENEAUX, "liste": liste, "rows": rows}


def heures(wb, liste):
    """Onglet COMPTEURS MÉTIERS : relevés des compteurs horaires (ligne 2 = dates, une ligne par machine).
    Heures d'une semaine = écart entre deux relevés consécutifs, rattaché à la semaine ISO du relevé ;
    un écart couvrant plusieurs semaines est réparti à parts égales (marqué estimé)."""
    if "COMPTEURS MÉTIERS" not in wb.sheetnames:
        return {"releves": None, "par_machine": {}}
    ws = wb["COMPTEURS MÉTIERS"]
    hdr = [c.value for c in ws[2]]
    cols = [i for i, h in enumerate(hdr) if isinstance(h, datetime.datetime)]
    idx = {(m["ilot"], str(m["machine"]).strip().upper()): k for k, m in enumerate(liste)}
    out, last = {}, None
    for r in ws.iter_rows(min_row=3, values_only=True):
        if not isinstance(r[1], (int, float)) or not isinstance(r[2], str):
            continue
        nom = r[2].strip().upper()
        code = CODES.get("AUTOMOBILE" if nom == "AUTO" else nom)
        k = idx.get((code, str(r[3]).strip().upper())) if code else None
        if k is None:
            continue
        pts = [(hdr[i].date(), float(r[i])) for i in cols if isinstance(r[i], (int, float)) and not isinstance(r[i], bool)]
        if len(pts) < 2 or max(v for _, v in pts) <= 0:
            continue
        sem = {}
        for (d1, v1), (d2, v2) in zip(pts, pts[1:]):
            w1, w2 = d1.isocalendar()[1], d2.isocalendar()[1]
            if d1.isocalendar()[0] != d2.isocalendar()[0] or w2 <= w1:
                continue
            h = v2 - v1
            if h < 0:
                continue
            n = w2 - w1
            for w in range(w1 + 1, w2 + 1):
                sem[w] = [round(h / n, 2), 1 if n > 1 else 0]
        out[k] = {"semaines": sem, "premier": pts[0][0].isoformat(), "dernier": pts[-1][0].isoformat()}
        last = max(last or pts[-1][0], pts[-1][0])
    return {"releves": last.isoformat() if last else None, "par_machine": out}


def ouverture(wb):
    """Onglet OUVERTURE POSTES (style planning) : 1/0 par poste, durées sur la ligne « Durée du poste (h) »,
    minimum par semaine à droite du libellé « Minimum ». Renvoie {"S_ILOT": heures d'ouverture par machine}."""
    if "OUVERTURE POSTES" not in wb.sheetnames:
        return None
    ws = wb["OUVERTURE POSTES"]
    rows = list(ws.iter_rows(min_row=1, max_row=12, values_only=True))
    dur_row = next((r for r in rows if len(r) > 1 and r[1] == "Durée du poste (h)"), None)
    if not dur_row:
        return None
    cols = [i for i in range(2, len(dur_row)) if isinstance(dur_row[i], (int, float))]
    # le minimum est la dernière valeur numérique de la ligne, après le libellé « Minimum »
    mini = 0
    for i, v in enumerate(dur_row):
        if isinstance(v, str) and v.startswith("Minimum"):
            nxt = [x for x in dur_row[i + 1:] if isinstance(x, (int, float))]
            mini = float(nxt[0]) if nxt else 0
            cols = [c for c in cols if c < i]
    inv = {v: k for k, v in NOMS.items()}
    out = {}
    for r in ws.iter_rows(min_row=9, values_only=True):
        if not isinstance(r[0], (int, float)) or r[1] not in inv:
            continue
        h = sum((float(r[c]) if isinstance(r[c], (int, float)) else 0) * float(dur_row[c]) for c in cols)
        if h > 0:
            out["%d_%s" % (int(r[0]), inv[r[1]])] = round(max(mini, h), 3)
    return out


def jours_ouverts(wb):
    """Onglet OPÉRATEURS : une ligne par jour (B = semaine sur le lundi, C = jour), réalisés en M:U.
    Renvoie {semaine: {"lv": [jours lun-ven avec opérateurs]*9, "sam": [samedi avec opérateurs]*9}}."""
    ws = wb["OPÉRATEURS"]
    out, w = {}, None
    for r in ws.iter_rows(min_row=5, values_only=True):
        if isinstance(r[1], (int, float)):
            w = int(r[1])
        jour = str(r[2] or "").strip().upper()
        if w is None or jour not in ("LUNDI", "MARDI", "MERCREDI", "JEUDI", "VENDREDI", "SAMEDI"):
            continue
        d = out.setdefault(w, {"lv": [0] * 9, "sam": [0] * 9})
        for i in range(9):
            v = r[12 + i]
            if isinstance(v, (int, float)) and v > 0:
                if jour == "SAMEDI":
                    d["sam"][i] = 1
                else:
                    d["lv"][i] += 1
    return out


def main(src, dst):
    wb = openpyxl.load_workbook(src, data_only=True)
    pg, op = wb["POSTES+GARNIES"], wb["OPÉRATEURS"]
    garnies = block(pg, "AF", "AG")
    postes = block(pg, "AF", "BZ")
    pM, pS, pN = block(pg, "AF", "AY"), block(pg, "AF", "BH"), block(pg, "AF", "BQ")
    prevu = block(op, "W", "X")
    realise = block(op, "W", "AG")

    rows = []
    for s in sorted(garnies):
        g, p = garnies[s], postes.get(s, [0] * 9)
        pv, rl = prevu.get(s, [0] * 9), realise.get(s, [0] * 9)
        if sum(rl) == 0 and sum(g) == 0:  # semaine vide (future ou congés) ; une semaine avec garnies mais sans opérateur est gardée
            continue
        recs = [(k, g[i], p[i], pv[i], rl[i]) for i, k in enumerate(ILOTS)]
        recs.append(("TOUS", sum(g), sum(p), sum(pv), sum(rl)))
        for k, gg, pp, pvv, rll in recs:
            # îlot sans rien de saisi : gardé (à zéro) pour que le trou soit visible
            rows.append({
                "semaine": s, "ilot": k, "ilot_nom": NOMS[k],
                "garnies": round(gg, 2), "postes": round(pp, 2),
                "op_prevu": round(pvv, 2), "op_realise": round(rll, 2),
                "ecart_op": round(rll - pvv, 2),
                "garnies_par_op": round(gg / rll, 3) if rll else None,
                "garnies_par_poste": round(gg / pp, 3) if pp else None,
                "postes_msn": [round(sum(x.get(s, [0] * 9)) if k == "TOUS" else x.get(s, [0] * 9)[ILOTS.index(k)], 2) for x in (pM, pS, pN)],
            })
    code = open(os.path.abspath(__file__), encoding="utf-8").read()
    meta = [
        {"label": "extract.py", "value": code, "type": "code", "lang": "python"},
        {"label": "Classeur", "value": os.path.basename(src)},
        {"label": "Extrait le", "value": datetime.datetime.now().strftime("%d/%m/%Y %H:%M")},
    ]
    hp = [7.75, 7.75, 8.5]
    if "HEURES" in wb.sheetnames:
        v = [wb["HEURES"].cell(16, c).value for c in (4, 5, 6)]
        if all(isinstance(x, (int, float)) for x in v):
            hp = [round(x, 4) for x in v]
    mach = machines(wb)
    # postes d'ouverture : tous les postes des jours où l'îlot a des opérateurs, même sans garnie
    jo = jours_ouverts(wb)
    sam_g = {}
    for r in mach["rows"]:
        if r[2 + 15]:
            sam_g[(r[0], mach["liste"][r[1]]["ilot"])] = 1
    tot = {}
    for row in rows:
        if row["ilot"] == "TOUS":
            continue
        i = ILOTS.index(row["ilot"]); d = jo.get(row["semaine"], {"lv": [0] * 9, "sam": [0] * 9})
        pm, ps, pn = row["postes_msn"]
        sam = 1 if d["sam"][i] or sam_g.get((row["semaine"], row["ilot"])) else 0
        row["postes_ouv"] = [max(pm, d["lv"][i] + sam), max(ps, d["lv"][i]), pn]
        t = tot.setdefault(row["semaine"], [0, 0, 0])
        for j in range(3):
            t[j] += row["postes_ouv"][j]
    for row in rows:
        if row["ilot"] == "TOUS":
            row["postes_ouv"] = tot.get(row["semaine"], row["postes_msn"])
    mach["heures"] = heures(wb, mach["liste"])
    with open(dst, "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "machines": mach, "heures_poste": hp, "ouverture": ouverture(wb), "meta": meta,
                   "parametres": classeur.lire_parametres(wb)}, f, ensure_ascii=False)
    print(len(rows), "lignes, semaines", rows[0]["semaine"], "→", rows[-1]["semaine"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
