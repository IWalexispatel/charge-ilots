"""Mise à jour complète à partir du classeur envoyé :
  1. recalcul du classeur (LibreOffice) pour lire les valeurs des formules ;
  2. génération du site (index.html, données chiffrées) — paramètres lus dans la feuille PARAMÈTRES TABLEAU DE BORD ;
  3. calcul de tous les indicateurs par le tableau de bord lui-même (navigateur sans affichage) ;
  4. écriture de la feuille CALCULS TABLEAU DE BORD (tableaux + graphiques) dans une copie du classeur.

Usage : CHARGE_PW='…' python mettre_a_jour.py <classeur.xlsx> <dossier_site> <classeur_sortie.xlsx>
"""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_site, classeur  # noqa: E402


def calculs_depuis_site(index_html, pw, out_json):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1400, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + os.path.abspath(index_html))
        pg.fill("#lock-pw", pw); pg.keyboard.press("Enter")
        pg.wait_for_function("() => typeof window.__calc === 'function'", timeout=60000)
        c = pg.evaluate("() => window.__calc()")
        b.close()
    if errs:
        sys.exit("Erreur dans le tableau de bord : " + "; ".join(errs))
    json.dump(c, open(out_json, "w", encoding="utf-8"), ensure_ascii=False)
    return c


def main(src, site_dir, dst):
    pw = os.environ.get("CHARGE_PW")
    if not pw:
        sys.exit("Mot de passe manquant (variable CHARGE_PW).")
    tmp = tempfile.mkdtemp()
    rc = os.path.join(tmp, os.path.basename(src))
    subprocess.run([sys.executable, os.path.join(HERE, "recalc.py"), src, rc], check=True)
    build_site.build(rc, site_dir, pw)
    cj = os.path.join(tmp, "calculs.json")
    c = calculs_depuis_site(os.path.join(site_dir, "index.html"), pw, cj)
    classeur.ecrire_calculs(src, cj, dst)
    print("Données jusqu’à S%d · %d lignes îlot × semaine · %d lignes machine × semaine" % (c["lastw"], len(c["ilots"]), len(c["mach"])))


if __name__ == "__main__":
    main(*sys.argv[1:4])
