"""Construit le site (index.html autonome) à partir du classeur CALCUL_CHARGE__LOTS_2026.xlsx.
Usage : python build_site.py <classeur.xlsx> <dossier_sortie> [mot_de_passe]
Le mot de passe peut aussi venir de la variable d'environnement CHARGE_PW.
Avec un mot de passe, les données sont chiffrées (AES-256-GCM, clé PBKDF2-SHA256)
et ne sont lisibles dans la page qu'après saisie du mot de passe.
"""
import json, os, sys, datetime, tempfile, base64, secrets

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, HERE)
import extract  # noqa: E402


ITER = 600_000


def encrypt(obj, password):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    salt, iv = secrets.token_bytes(16), secrets.token_bytes(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(password.encode("utf-8"))
    ct = AESGCM(key).encrypt(iv, json.dumps(obj, ensure_ascii=False).encode("utf-8"), None)
    b = lambda x: base64.b64encode(x).decode()
    return {"enc": {"salt": b(salt), "iv": b(iv), "ct": b(ct), "iter": ITER}}


def build(src, out_dir, password=None):
    tmp = os.path.join(tempfile.mkdtemp(), "hebdo.json")
    extract.main(src, tmp)
    ext = json.load(open(tmp, encoding="utf-8"))
    data = {
        "rows": ext["rows"],
        "machines": ext["machines"],
        "heures_poste": ext.get("heures_poste"),
        "ouverture": ext.get("ouverture"),
        "source": os.path.basename(src),
        "extrait_le": datetime.datetime.now().strftime("%d/%m/%Y à %H:%M"),
        "annee": 2026,
    }
    par = ext.get("parametres")
    if par is None:
        sys.exit("Feuille « PARAMÈTRES TABLEAU DE BORD » absente du classeur : l’ajouter d’abord (tools/classeur.py parametres).")
    data["canettes"], data["compteurs"] = par["canettes"], par["compteurs"]
    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    if password:
        data = encrypt(data, password)
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    os.makedirs(out_dir, exist_ok=True)
    A = os.path.join(HERE, "assets")
    b64 = lambda n: base64.b64encode(open(os.path.join(A, n), "rb").read()).decode()
    svg = open(os.path.join(A, "iw-europe-france.svg"), encoding="utf-8").read().strip()
    tpl = (tpl.replace("__LOGO_SVG__", svg).replace("__MARK_PNG__", b64("iw-mark.png"))
              .replace("__BG_JPG__", b64("bandeau-globe.jpg")))
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(tpl.replace("__DATA__", js))
    print("Site généré :", os.path.join(out_dir, "index.html"))


if __name__ == "__main__":
    pw = sys.argv[3] if len(sys.argv) > 3 else os.environ.get("CHARGE_PW")
    build(sys.argv[1], sys.argv[2], pw)
