# Charge des îlots — garnies / opérateur

Tableau de bord protégé par mot de passe (données chiffrées AES-256-GCM dans la page, clé PBKDF2-SHA256).
Aucune donnée n’est stockée en clair dans ce dépôt : chiffres, poids des canettes, compteurs bloqués,
corrections, autres noms de machines et congés sont tous lus dans le classeur
(feuille « PARAMÈTRES TABLEAU DE BORD »), qui n’est jamais versé ici.

Mise à jour complète (site + feuille « CALCULS TABLEAU DE BORD » écrite dans une copie du classeur) :

    CHARGE_PW='…' python tools/mettre_a_jour.py "CALCUL CHARGE ÎLOTS 2026.xlsx" . "classeur_mis_a_jour.xlsx"
