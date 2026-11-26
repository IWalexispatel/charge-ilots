"""Extrait les indicateurs hebdomadaires par îlot du classeur CALCUL_CHARGE__LOTS_2026.xlsx
vers un JSON {rows, meta} pour le dashboard.

Sources dans le classeur (mêmes plages que l'onglet DASHBOARD) :
- POSTES+GARNIES : semaine en AF, garnies réalisées AG:AO, postes total BZ:CH (lignes 5-57)
- OPÉRATEURS     : semaine en W, opérateurs prévus X:AF, réalisés AG:AO (cumul jours)
Garnies / op = garnies ÷ opérateurs réalisés (vide si 0 opérateur), comme dans DASHBOARD.
Usage : python extract.py <classeur.xlsx> <sortie.json>
"""
import json, sys, datetime, os
import openpyxl
from openpyxl.utils import column_index_from_string as C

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


def main(src, dst):
    wb = openpyxl.load_workbook(src, data_only=True)
    pg, op = wb["POSTES+GARNIES"], wb["OPÉRATEURS"]
    garnies = block(pg, "AF", "AG")
    postes = block(pg, "AF", "BZ")
    prevu = block(op, "W", "X")
    realise = block(op, "W", "AG")

    rows = []
    for s in sorted(garnies):
        g, p = garnies[s], postes.get(s, [0] * 9)
        pv, rl = prevu.get(s, [0] * 9), realise.get(s, [0] * 9)
        if sum(rl) == 0:  # semaine sans opérateur saisi : ignorée, comme dans DASHBOARD
            continue
        recs = [(k, g[i], p[i], pv[i], rl[i]) for i, k in enumerate(ILOTS)]
        recs.append(("TOUS", sum(g), sum(p), sum(pv), sum(rl)))
        for k, gg, pp, pvv, rll in recs:
            if gg == 0 and rll == 0 and pvv == 0:
                continue  # îlot à l'arrêt cette semaine
            rows.append({
                "semaine": s, "ilot": k, "ilot_nom": NOMS[k],
                "garnies": round(gg, 2), "postes": round(pp, 2),
                "op_prevu": round(pvv, 2), "op_realise": round(rll, 2),
                "ecart_op": round(rll - pvv, 2),
                "garnies_par_op": round(gg / rll, 3) if rll else None,
                "garnies_par_poste": round(gg / pp, 3) if pp else None,
            })
    code = open(os.path.abspath(__file__), encoding="utf-8").read()
    meta = [
        {"label": "extract.py", "value": code, "type": "code", "lang": "python"},
        {"label": "Classeur", "value": os.path.basename(src)},
        {"label": "Extrait le", "value": datetime.datetime.now().strftime("%d/%m/%Y %H:%M")},
    ]
    with open(dst, "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "meta": meta}, f, ensure_ascii=False)
    print(len(rows), "lignes, semaines", rows[0]["semaine"], "→", rows[-1]["semaine"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
