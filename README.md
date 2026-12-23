# Charge des îlots — garnies / opérateur

Tableau de bord protégé par mot de passe (données chiffrées AES-256-GCM dans la page, clé PBKDF2-SHA256).
Aucune donnée n’est stockée en clair dans ce dépôt : chiffres, poids des canettes, compteurs bloqués,
corrections, autres noms de machines et congés sont tous lus dans le classeur
(feuille « PARAMÈTRES TABLEAU DE BORD »), qui n’est jamais versé ici.

Mise à jour complète (site + feuille « CALCULS TABLEAU DE BORD » écrite dans une copie du classeur) :

    CHARGE_PW='…' python tools/mettre_a_jour.py "CALCUL CHARGE ÎLOTS 2026.xlsx" . "classeur_mis_a_jour.xlsx"

## Écrans

- `tools/template.html` : connexion, moteur de calcul et « Analyses détaillées » (TRS, machines, heures, kg/h, année).
- `tools/ecrans/` : écran principal, projection et documents PDF. `build_site.py` les assemble dans `index.html`.
  - `calculs.js` : seuils de couleur, moyennes et phrases automatiques ;
  - `ecrans.js`, `accueil.html`, `projection.html` : écran principal et projection ;
  - `documents.js`, `documents.css` : pages A4 à enregistrer en PDF ;
  - `appli.js`, `moteur.js` : navigation, impression et affichage.

Seuils : garnies, écart à la moyenne de l’îlot (vert −5 % et mieux, jaune −15 %, orange −25 %, rouge au-delà) ;
TRS (vert 85 %, jaune 70 %, orange 40 %, rouge en dessous). La moyenne va de S36 à la dernière semaine complète.
