# Charge des îlots — garnies / opérateur

Tableau de bord protégé par mot de passe (données chiffrées AES-256 dans la page).
Régénéré à partir du classeur `CALCUL CHARGE ÎLOTS 2026.xlsx` :

    CHARGE_PW='…' python tools/build_site.py "CALCUL CHARGE ÎLOTS 2026.xlsx" .

Unité garnies / kg : la conversion utilise `tools/canettes.json` (consigne C IW235-C) — à modifier si un poids de canette change.
