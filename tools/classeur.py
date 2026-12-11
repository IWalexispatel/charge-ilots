"""Feuilles du classeur liées au tableau de bord.

- « PARAMÈTRES TABLEAU DE BORD » : informations de réglage (poids des canettes, compteurs bloqués,
  corrections d'heures, machines sans garnie, autres noms de machines, congés…). Elles vivent dans le
  classeur, plus dans le dépôt : le tableau de bord les lit à chaque mise à jour.
- « CALCULS TABLEAU DE BORD » : trace de tous les calculs et des graphes, recréée à chaque mise à jour.

Les feuilles sont écrites directement dans le XML du .xlsx (sans réenregistrer le classeur avec une
bibliothèque) pour ne rien perdre des graphiques, tableaux et mises en forme existants.

Usage :
  python classeur.py parametres <entrée.xlsx> <sortie.xlsx> [config_initiale.json]
  python classeur.py calculs    <entrée.xlsx> <calculs.json> <sortie.xlsx>
"""
import json, re, sys, zipfile, datetime, unicodedata, posixpath

PARAM_SHEET = "PARAMÈTRES TABLEAU DE BORD"
CALC_SHEET = "CALCULS TABLEAU DE BORD"
ILOTS = ["ELE", "AUT", "CUB", "DIV", "SCH", "AER", "FED", "GAI", "PBA"]
NOMS = {"ELE": "Electronicon", "AUT": "Automobile", "CUB": "Cubic", "DIV": "Divers", "SCH": "Schneider",
        "AER": "Aéro", "FED": "Federal", "GAI": "Gaines", "PBA": "Petits bancs"}

# titres des sections de la feuille PARAMÈTRES (le lecteur les repère en colonne A)
S_SRC = "CANETTES — SOURCE ET RÈGLE DE CONVERSION"
S_CAN = "CANETTES — POIDS"
S_CALI = "CANETTES — AUTRES NOMS SAISIS"
S_CDEF = "CANETTES PAR DÉFAUT (machine sans référence de canette)"
S_BLOQ = "COMPTEURS HORAIRES BLOQUÉS"
S_CORR = "CORRECTIONS D’HEURES DE MARCHE"
S_SG = "MACHINES SANS GARNIE — SITUATION CONFIRMÉE"
S_ALIAS = "AUTRES NOMS DE MACHINES"
S_CONG = "SEMAINES DE CONGÉS"
S_REL = "PROCHAIN RELEVÉ DES COMPTEURS"

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CT_SHEET = "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"
CT_DRAW = "application/vnd.openxmlformats-officedocument.drawing+xml"
CT_CHART = "application/vnd.openxmlformats-officedocument.drawingml.chart+xml"
RT_SHEET = NS_R + "/worksheet"
RT_DRAW = NS_R + "/drawing"
RT_CHART = NS_R + "/chart"


# ---------------------------------------------------------------- utilitaires
def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]+", " ", t).strip()


ILOT_DE_NOM = {norm(v): k for k, v in NOMS.items()}
ILOT_DE_NOM.update({k: k for k in ILOTS})
ILOT_DE_NOM.update({"AERO": "AER", "PETIT BANC": "PBA", "PETITS BANCS": "PBA", "GAINE": "GAI", "AUTO": "AUT"})


def ilot_code(v):
    return ILOT_DE_NOM.get(norm(v))


def machine_txt(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip() if v is not None else ""


class Pkg:
    """Un .xlsx ouvert en mémoire (parties XML), modifié puis réécrit."""

    def __init__(self, path):
        z = zipfile.ZipFile(path)
        self.order = [i.filename for i in z.infolist()]
        self.parts = {n: z.read(n) for n in self.order}
        self.infos = {i.filename: i for i in z.infolist()}

    def text(self, n):
        return self.parts[n].decode("utf-8")

    def put(self, n, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        if n not in self.parts:
            self.order.append(n)
        self.parts[n] = data

    def drop(self, n):
        if n in self.parts:
            del self.parts[n]
            self.order.remove(n)

    def save(self, path):
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for n in self.order:
                z.writestr(n, self.parts[n])

    # -- classeur
    def sheets(self):
        wb = self.text("xl/workbook.xml")
        rels = self.rels("xl/workbook.xml")
        out = []
        for m in re.finditer(r"<sheet\b[^>]*/>", wb):
            tag = m.group(0)
            name = re.search(r'name="([^"]*)"', tag).group(1)
            rid = re.search(r'r:id="([^"]*)"', tag).group(1)
            tgt = rels[rid][1]
            out.append((unesc(name), rid, tgt.lstrip("/") if tgt.startswith("/") else posixpath.normpath("xl/" + tgt)))
        return out

    def rels(self, part):
        rp = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
        if rp not in self.parts:
            return {}
        x = self.text(rp)
        return {re.search(r'Id="([^"]*)"', t).group(1): (re.search(r'Type="([^"]*)"', t).group(1), re.search(r'Target="([^"]*)"', t).group(1))
                for t in re.findall(r"<Relationship\b[^>]*/>", x)}

    def ct_override(self, part, ctype):
        ct = self.text("[Content_Types].xml")
        if 'PartName="/%s"' % part not in ct:
            ct = ct.replace("</Types>", '<Override PartName="/%s" ContentType="%s"/></Types>' % (part, ctype))
            self.put("[Content_Types].xml", ct)

    def ct_drop(self, part):
        ct = re.sub(r'<Override PartName="/%s"[^>]*/>' % re.escape(part), "", self.text("[Content_Types].xml"))
        self.put("[Content_Types].xml", ct)

    def remove_sheet(self, name):
        """Supprime une feuille (et son dessin / ses graphiques) si elle existe."""
        for nm, rid, path in self.sheets():
            if nm != name:
                continue
            srels = self.rels(path)
            for _rid, (typ, tgt) in srels.items():
                if typ == RT_DRAW:
                    dpath = posixpath.normpath(posixpath.join(posixpath.dirname(path), tgt))
                    for _r2, (t2, tg2) in self.rels(dpath).items():
                        if t2 == RT_CHART:
                            cpath = posixpath.normpath(posixpath.join(posixpath.dirname(dpath), tg2))
                            for _r3, (t3, tg3) in self.rels(cpath).items():
                                p3 = posixpath.normpath(posixpath.join(posixpath.dirname(cpath), tg3))
                                self.drop(p3); self.ct_drop(p3)
                            self.drop(cpath); self.ct_drop(cpath)
                            self.drop(relpath(cpath))
                    self.drop(dpath); self.ct_drop(dpath); self.drop(relpath(dpath))
            self.drop(path); self.ct_drop(path); self.drop(relpath(path))
            wb = self.text("xl/workbook.xml")
            wb = re.sub(r'<sheet\b[^>]*r:id="%s"[^>]*/>' % rid, "", wb)
            self.put("xl/workbook.xml", wb)
            wr = re.sub(r'<Relationship\b[^>]*Id="%s"[^>]*/>' % rid, "", self.text("xl/_rels/workbook.xml.rels"))
            self.put("xl/_rels/workbook.xml.rels", wr)

    def add_sheet(self, name, xml, tab_after=None):
        n = 1
        while "xl/worksheets/sheet%d.xml" % n in self.parts:
            n += 1
        path = "xl/worksheets/sheet%d.xml" % n
        self.put(path, xml)
        self.ct_override(path, CT_SHEET)
        wr = self.text("xl/_rels/workbook.xml.rels")
        rids = {int(x) for x in re.findall(r'Id="rId(\d+)"', wr)}
        rid = "rId%d" % (max(rids | {0}) + 1)
        wr = wr.replace("</Relationships>", '<Relationship Id="%s" Type="%s" Target="worksheets/sheet%d.xml"/></Relationships>' % (rid, RT_SHEET, n))
        self.put("xl/_rels/workbook.xml.rels", wr)
        wb = self.text("xl/workbook.xml")
        ids = [int(x) for x in re.findall(r'<sheet\b[^>]*sheetId="(\d+)"', wb)]
        wb = wb.replace("</sheets>", '<sheet name="%s" sheetId="%d" r:id="%s"/></sheets>' % (esc(name), max(ids + [0]) + 1, rid))
        if "fullCalcOnLoad" not in wb:
            if re.search(r"<calcPr\b", wb):
                wb = re.sub(r"<calcPr\b", '<calcPr fullCalcOnLoad="1"', wb, count=1)
            else:
                wb = wb.replace("</workbook>", '<calcPr fullCalcOnLoad="1"/></workbook>')
        self.put("xl/workbook.xml", wb)
        return path


def relpath(part):
    return posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")


def unesc(t):
    return t.replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


class Styles:
    """Ajoute quelques styles à styles.xml et renvoie leurs index."""

    def __init__(self, pkg):
        self.pkg = pkg
        self.st = pkg.text("xl/styles.xml")

    def _append(self, tag, items):
        m = re.search(r"<%s count=\"(\d+)\"[^>]*>" % tag, self.st)
        if not m:  # bloc vide ou sans count
            m2 = re.search(r"<%s\s*/>" % tag, self.st)
            self.st = self.st[:m2.start()] + '<%s count="0"></%s>' % (tag, tag) + self.st[m2.end():]
            m = re.search(r"<%s count=\"(\d+)\"[^>]*>" % tag, self.st)
        n0 = int(m.group(1))
        end = self.st.index("</%s>" % tag, m.end())
        self.st = self.st[:end] + "".join(items) + self.st[end:]
        self.st = self.st[:m.start()] + m.group(0).replace('count="%d"' % n0, 'count="%d"' % (n0 + len(items))) + self.st[m.end():]
        return list(range(n0, n0 + len(items)))

    def numfmt(self, code):
        m = re.search(r"<numFmts count=\"(\d+)\">", self.st)
        ids = [int(x) for x in re.findall(r'numFmtId="(\d+)"', self.st)]
        nid = max([200] + ids) + 1
        item = '<numFmt numFmtId="%d" formatCode="%s"/>' % (nid, esc(code))
        if m:
            self._append("numFmts", [item])
        else:
            self.st = re.sub(r"(<styleSheet\b[^>]*>)", r'\1<numFmts count="1">%s</numFmts>' % item, self.st, count=1)
        return nid

    def build(self, spec):
        """spec : dict nom -> (font, fill, border, numfmt, horizontal, wrap) ; renvoie dict nom -> index xf."""
        fonts = {
            "titre": '<font><b/><sz val="15"/><color rgb="FF0B1726"/><name val="Calibri"/><family val="2"/></font>',
            "note": '<font><i/><sz val="10"/><color rgb="FF595959"/><name val="Calibri"/><family val="2"/></font>',
            "blanc": '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/><family val="2"/></font>',
            "gras": '<font><b/><sz val="10"/><color rgb="FF0B1726"/><name val="Calibri"/><family val="2"/></font>',
            "txt": '<font><sz val="10"/><color rgb="FF1F2933"/><name val="Calibri"/><family val="2"/></font>',
            "gris": '<font><sz val="10"/><color rgb="FF8A94A3"/><name val="Calibri"/><family val="2"/></font>',
            "rouge": '<font><b/><sz val="10"/><color rgb="FFC0392B"/><name val="Calibri"/><family val="2"/></font>',
            "sect": '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/><family val="2"/></font>',
        }
        fills = {"navy": "0B1726", "orange": "C1562F", "gris": "F2F2F2", "peche": "FBE5D6", "jaune": "FFF2CC", "bleu": "DCE9F5"}
        fk = list(fonts); flk = list(fills)
        F = dict(zip(fk, self._append("fonts", [fonts[k] for k in fk])))
        FL = dict(zip(flk, self._append("fills", ['<fill><patternFill patternType="solid"><fgColor rgb="FF%s"/><bgColor indexed="64"/></patternFill></fill>' % fills[k] for k in flk])))
        FL[None] = 0
        B = dict(zip(["fin", "haut"], self._append("borders", [
            '<border><left style="thin"><color rgb="FFD9D9D9"/></left><right style="thin"><color rgb="FFD9D9D9"/></right><top style="thin"><color rgb="FFD9D9D9"/></top><bottom style="thin"><color rgb="FFD9D9D9"/></bottom><diagonal/></border>',
            '<border><left/><right/><top style="medium"><color rgb="FFC1562F"/></top><bottom style="thin"><color rgb="FFD9D9D9"/></bottom><diagonal/></border>'])))
        B[None] = 0
        NF = {None: 0, "int": 3, "d1": 4, "pct": 10, "date": 14}
        NF["d1"] = self.numfmt("#,##0.0")
        NF["pct"] = self.numfmt("0.0%")
        NF["date"] = self.numfmt("dd/mm/yyyy")
        names = list(spec)
        xfs = []
        for k in names:
            f, fl, b, nf, h, wrap = spec[k]
            al = '<alignment%s%s vertical="center"/>' % (' horizontal="%s"' % h if h else "", ' wrapText="1"' if wrap else "")
            xfs.append('<xf numFmtId="%d" fontId="%d" fillId="%d" borderId="%d" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">%s</xf>'
                       % (NF[nf], F[f], FL[fl], B[b], al))
        X = dict(zip(names, self._append("cellXfs", xfs)))
        self.pkg.put("xl/styles.xml", self.st)
        return X


SPEC = {
    "titre": ("titre", None, None, None, None, False),
    "note": ("note", None, None, None, None, False),
    "notew": ("note", None, None, None, "left", True),
    "sect": ("sect", "orange", None, None, "left", False),
    "th": ("blanc", "navy", "fin", None, "center", True),
    "txt": ("txt", None, "fin", None, "left", False),
    "txtw": ("txt", None, "fin", None, "left", True),
    "txtc": ("txt", None, "fin", None, "center", False),
    "gras": ("gras", None, "fin", None, "left", False),
    "int": ("txt", None, "fin", "int", "right", False),
    "d1": ("txt", None, "fin", "d1", "right", False),
    "pct": ("txt", None, "fin", "pct", "right", False),
    "f_d1": ("gras", "bleu", "fin", "d1", "right", False),
    "f_pct": ("gras", "bleu", "fin", "pct", "right", False),
    "f_int": ("gras", "bleu", "fin", "int", "right", False),
    "tot_txt": ("gras", "peche", "haut", None, "left", False),
    "tot_int": ("gras", "peche", "haut", "int", "right", False),
    "tot_d1": ("gras", "peche", "haut", "d1", "right", False),
    "tot_pct": ("gras", "peche", "haut", "pct", "right", False),
    "edit": ("txt", "jaune", "fin", None, "left", False),
    "edit_int": ("txt", "jaune", "fin", "int", "right", False),
    "edit_d1": ("txt", "jaune", "fin", "d1", "right", False),
    "edit_date": ("txt", "jaune", "fin", "date", "center", False),
    "gris": ("gris", None, "fin", None, "left", False),
    "rouge": ("rouge", None, "fin", None, "left", False),
}


class Sheet:
    """Construit le XML d'une feuille cellule par cellule."""

    def __init__(self, X):
        self.X = X
        self.rows = {}
        self.merges = []
        self.heights = {}

    def _c(self, r, c, body, st, t=None):
        ref = "%s%d" % (col(c), r)
        self.rows.setdefault(r, {})[c] = '<c r="%s" s="%d"%s>%s</c>' % (ref, self.X[st], ' t="%s"' % t if t else "", body)

    def s(self, r, c, txt, st="txt"):
        if txt is None or txt == "":
            self.e(r, c, st)
        else:
            self._c(r, c, "<is><t xml:space=\"preserve\">%s</t></is>" % esc(txt), st, "inlineStr")

    def n(self, r, c, v, st="d1"):
        if v is None or (isinstance(v, float) and v != v):
            self.e(r, c, st)
        else:
            self._c(r, c, "<v>%s</v>" % (repr(float(v)) if isinstance(v, float) else int(v)), st)

    def f(self, r, c, formula, st="f_d1", cached=None):
        if isinstance(cached, str):
            self._c(r, c, "<f>%s</f><v>%s</v>" % (esc(formula), esc(cached)), st, "str")
        elif cached is None:
            self._c(r, c, "<f>%s</f>" % esc(formula), st)
        else:
            self._c(r, c, "<f>%s</f><v>%r</v>" % (esc(formula), float(cached)), st)

    def e(self, r, c, st="txt"):
        self._c(r, c, "", st)

    def xml(self, widths, freeze=None, tab="FFC1562F", drawing_rid=None, zoom=90):
        maxr = max(self.rows) if self.rows else 1
        maxc = max((max(v) for v in self.rows.values()), default=1)
        out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="%s" xmlns:r="%s">' % (NS_MAIN, NS_R),
               '<sheetPr><tabColor rgb="%s"/></sheetPr><dimension ref="A1:%s%d"/>' % (tab, col(maxc), maxr)]
        pane = ""
        if freeze:
            fr, fc = freeze
            pane = '<pane%s%s topLeftCell="%s%d" activePane="%s" state="frozen"/>' % (
                ' xSplit="%d"' % (fc - 1) if fc > 1 else "", ' ySplit="%d"' % (fr - 1) if fr > 1 else "", col(fc), fr,
                "bottomRight" if fc > 1 and fr > 1 else ("bottomLeft" if fr > 1 else "topRight"))
        out.append('<sheetViews><sheetView workbookViewId="0" zoomScale="%d" zoomScaleNormal="%d">%s</sheetView></sheetViews>' % (zoom, zoom, pane))
        out.append('<sheetFormatPr defaultRowHeight="15"/><cols>%s</cols><sheetData>' % "".join(
            '<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i + 1, i + 1, w) for i, w in enumerate(widths)))
        for r in sorted(self.rows):
            ht = ' ht="%s" customHeight="1"' % self.heights[r] if r in self.heights else ""
            out.append('<row r="%d"%s>%s</row>' % (r, ht, "".join(self.rows[r][c] for c in sorted(self.rows[r]))))
        out.append("</sheetData>")
        if self.merges:
            out.append('<mergeCells count="%d">%s</mergeCells>' % (len(self.merges), "".join('<mergeCell ref="%s"/>' % m for m in self.merges)))
        out.append('<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.3" footer="0.3"/><pageSetup paperSize="9" orientation="landscape" fitToHeight="0"/>')
        if drawing_rid:
            out.append('<drawing r:id="%s"/>' % drawing_rid)
        out.append("</worksheet>")
        return "".join(out)


# ---------------------------------------------------------------- PARAMÈTRES
def param_sheet_xml(X, cfg):
    can, cpt = cfg["canettes"], cfg["compteurs"]
    sh = Sheet(X)
    sh.s(1, 1, "PARAMÈTRES DU TABLEAU DE BORD", "titre"); sh.heights[1] = 22
    sh.s(2, 1, "Ces informations sont lues à chaque mise à jour du tableau de bord (elles ne sont plus stockées ailleurs). Modifiez ou ajoutez des lignes dans les cases jaunes ; gardez les titres orange et les en-têtes bleu foncé tels quels.", "note")
    sh.s(3, 1, "Îlot : nom en clair (Electronicon, Automobile, Cubic, Divers, Schneider, Aéro, Federal, Gaines, Petits bancs). Machine : numéro tel qu’il est écrit dans GARNIES PAR MACHINES PAR ÎLOT. Une ligne vide termine un tableau.", "note")
    r = [5]

    def section(title, heads, rows, kinds, extra_blank=3):
        rr = r[0]
        sh.s(rr, 1, title, "sect")
        for c in range(2, len(heads) + 1):
            sh.e(rr, c, "sect")
        rr += 1
        for i, h in enumerate(heads):
            sh.s(rr, i + 1, h, "th")
        sh.heights[rr] = 30
        rr += 1
        for row in rows:
            for i, (v, k) in enumerate(zip(row, kinds)):
                if k == "t":
                    sh.s(rr, i + 1, v, "edit")
                elif k == "i":
                    sh.n(rr, i + 1, v, "edit_int") if v not in (None, "") else sh.e(rr, i + 1, "edit_int")
                elif k == "d":
                    sh.n(rr, i + 1, v, "edit_d1") if v not in (None, "") else sh.e(rr, i + 1, "edit_d1")
                elif k == "date":
                    sh.n(rr, i + 1, v, "edit_date")
            rr += 1
        for _ in range(extra_blank):  # lignes libres pour en ajouter
            for i, k in enumerate(kinds):
                sh.e(rr, i + 1, {"t": "edit", "i": "edit_int", "d": "edit_d1", "date": "edit_date"}[k])
            rr += 1
        r[0] = rr + 1

    section(S_SRC, ["Élément", "Valeur"], [["Source", can.get("source", "")], ["Règle de conversion", can.get("regle", "")]], "tt", 0)
    section(S_CAN, ["Référence canette", "Poids à vide (g)", "Poids maxi (g)", "Poids à vide estimé (g) — si absent de la consigne", "Remarque"],
            [[k, v.get("vide_g"), v.get("maxi_g"), v.get("vide_estime_g"), v.get("note", "")] for k, v in can.get("canettes", {}).items()], "tiiit")
    section(S_CALI, ["Nom saisi dans le classeur", "Référence de la consigne"], [[k, v] for k, v in can.get("alias", {}).items()], "tt")
    section(S_CDEF, ["Îlot", "Fuseaux concernés (vide = tous)", "Canette", "Remarque"],
            [[NOMS.get(p["ilot"], p["ilot"]), " ; ".join(str(x) for x in p.get("fuseaux", [])), p["canette"], p.get("note", "")] for p in can.get("par_defaut", [])], "tttt")
    key_rows = lambda d: [[NOMS.get(k.split("|")[0], k.split("|")[0]), k.split("|")[1], v] for k, v in d.items() if "|" in k]
    section(S_BLOQ, ["Îlot", "Machine", "Commentaire"], key_rows(cpt.get("bloques", {})), "ttt")
    corr = []
    for k, d in cpt.get("corrections_heures", {}).items():
        g, m = k.split("|")
        for w, h in d.items():
            if w != "note":
                corr.append([NOMS.get(g, g), m, int(w), h, d.get("note", "")])
    section(S_CORR, ["Îlot", "Machine", "Semaine", "Heures retenues (h)", "Motif"], corr, "ttidt")
    section(S_SG, ["Îlot", "Machine", "Commentaire"], key_rows(cpt.get("sans_garnie_confirme", {})), "ttt")
    al = cpt.get("alias", {})
    section(S_ALIAS, ["Îlot", "Machine (nom du classeur)", "Autre nom", "Où l’autre nom est utilisé"],
            [[NOMS.get(k.split("|")[0]), k.split("|")[1], v, al.get("note", "")] for k, v in al.items() if "|" in k], "tttt")
    cg = cpt.get("conges", {})
    section(S_CONG, ["Semaine", "Libellé"], [[w, cg.get("libelle", "Congés")] for w in cg.get("semaines", [])], "it")
    rel = cpt.get("prochain_releve")
    rel_v = None
    if rel:
        d = datetime.date.fromisoformat(rel)
        rel_v = (d - datetime.date(1899, 12, 30)).days
    section(S_REL, ["Date prévue"], [[rel_v]], ["date"], 0)
    return sh.xml([30, 22, 22, 26, 70], freeze=None, tab="FFFFC000", zoom=100)


def ajouter_parametres(src, dst, cfg_json=None):
    pkg = Pkg(src)
    if any(n == PARAM_SHEET for n, _, _ in pkg.sheets()):
        print("La feuille « %s » existe déjà : rien à faire." % PARAM_SHEET)
        pkg.save(dst)
        return
    cfg = json.load(open(cfg_json, encoding="utf-8"))
    X = Styles(pkg).build(SPEC)
    pkg.add_sheet(PARAM_SHEET, param_sheet_xml(X, cfg))
    pkg.save(dst)
    print("Feuille « %s » ajoutée." % PARAM_SHEET)


def lire_parametres(wb):
    """Lit la feuille PARAMÈTRES (classeur openpyxl). Renvoie {'canettes':…, 'compteurs':…} ou None."""
    if PARAM_SHEET not in wb.sheetnames:
        return None
    ws = wb[PARAM_SHEET]
    pos = {}
    for r in range(1, ws.max_row + 1):
        v = ws.cell(r, 1).value
        if isinstance(v, str) and v.strip() in (S_SRC, S_CAN, S_CALI, S_CDEF, S_BLOQ, S_CORR, S_SG, S_ALIAS, S_CONG, S_REL):
            pos[v.strip()] = r

    def table(title, ncol):
        if title not in pos:
            return []
        out, r = [], pos[title] + 2
        while r <= ws.max_row:
            row = [ws.cell(r, c).value for c in range(1, ncol + 1)]
            if all(x is None or (isinstance(x, str) and not x.strip()) for x in row):
                break
            out.append([x.strip() if isinstance(x, str) else x for x in row])
            r += 1
        return out

    def numv(x):
        if x is None or x == "":
            return None
        try:
            return float(str(x).replace(",", ".")) if not isinstance(x, (int, float)) else x
        except ValueError:
            return None

    def key(g, m):
        c = ilot_code(g)
        return ("%s|%s" % (c, machine_txt(m))) if c and machine_txt(m) else None

    src = dict((a, b) for a, b in table(S_SRC, 2))
    can = {"source": src.get("Source", ""), "regle": src.get("Règle de conversion", ""), "canettes": {}, "alias": {}, "par_defaut": []}
    for ref, vide, maxi, est, note in table(S_CAN, 5):
        if not ref:
            continue
        d = {"vide_g": numv(vide), "maxi_g": numv(maxi)}
        if numv(est) is not None:
            d["vide_estime_g"] = numv(est)
        if note:
            d["note"] = note
        can["canettes"][str(ref).strip().upper()] = d
    for a, b in table(S_CALI, 2):
        if a and b:
            can["alias"][str(a).strip().upper()] = str(b).strip().upper()
    for g, fx, c, note in table(S_CDEF, 4):
        code = ilot_code(g)
        if not code or not c:
            continue
        p = {"ilot": code, "canette": str(c).strip().upper(), "note": note or ""}
        fl = [int(float(x)) for x in re.findall(r"\d+(?:[.,]\d+)?", str(fx or "").replace(",", "."))]
        if fl:
            p["fuseaux"] = fl
        can["par_defaut"].append(p)
    cpt = {"bloques": {}, "corrections_heures": {}, "sans_garnie_confirme": {}, "alias": {}, "conges": {"semaines": [], "libelle": "Congés"}}
    for g, m, com in table(S_BLOQ, 3):
        k = key(g, m)
        if k:
            cpt["bloques"][k] = com or "Compteur horaire bloqué"
    for g, m, w, h, motif in table(S_CORR, 5):
        k = key(g, m)
        if k and numv(w) is not None and numv(h) is not None:
            d = cpt["corrections_heures"].setdefault(k, {})
            d[str(int(numv(w)))] = float(numv(h))
            if motif:
                d["note"] = motif
    for g, m, com in table(S_SG, 3):
        k = key(g, m)
        if k:
            cpt["sans_garnie_confirme"][k] = com or ""
    notes = []
    for g, m, a, ou in table(S_ALIAS, 4):
        k = key(g, m)
        if k and a:
            cpt["alias"][k] = machine_txt(a)
            if ou and ou not in notes:
                notes.append(ou)
    if notes:
        cpt["alias"]["note"] = " ".join(notes)
    for w, lib in table(S_CONG, 2):
        if numv(w) is not None:
            cpt["conges"]["semaines"].append(int(numv(w)))
            if lib:
                cpt["conges"]["libelle"] = lib
    rel = table(S_REL, 1)
    if rel and rel[0][0]:
        v = rel[0][0]
        if isinstance(v, datetime.datetime):
            cpt["prochain_releve"] = v.date().isoformat()
        elif isinstance(v, (int, float)):
            cpt["prochain_releve"] = (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(v))).isoformat()
        else:
            m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", str(v))
            if m:
                y = int(m.group(3)); y += 2000 if y < 100 else 0
                cpt["prochain_releve"] = datetime.date(y, int(m.group(2)), int(m.group(1))).isoformat()
    return {"canettes": can, "compteurs": cpt}


# ---------------------------------------------------------------- CALCULS
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def div(a, b):
    return a / b if a is not None and b else None


def calc_sheet(X, C):
    sh = Sheet(X)
    il = C["ilots"]
    ILN = [NOMS[k] for k in ILOTS] + ["Tous les îlots"]
    sh.s(1, 1, "CALCULS DU TABLEAU DE BORD — trace des calculs et des graphes", "titre"); sh.heights[1] = 22
    sh.s(2, 1, "Feuille recréée automatiquement à chaque mise à jour du tableau de bord (données jusqu’à S%d, extraites le %s). Ne pas la modifier : les changements seraient perdus." % (C["lastw"], C.get("extrait", "")), "note")
    sh.s(3, 1, "Cases bleues = formules : cliquez une case pour voir le calcul. Les tableaux du bas (détail îlot × semaine et machine × semaine) sont la base de tous les totaux et graphiques au-dessus.", "note")
    r = 5

    def sect(rr, title, n):
        sh.s(rr, 1, title, "sect")
        for c in range(2, n + 1):
            sh.e(rr, c, "sect")

    def heads(rr, hs):
        for i, h in enumerate(hs):
            sh.s(rr, i + 1, h, "th")
        sh.heights[rr] = 42

    # ---- méthode
    sect(r, "MÉTHODE — définitions utilisées par le tableau de bord", 13); r += 1
    meth = [
        ("Garnies / opérateur", "Garnies de l’îlot ÷ opérateurs réalisés (cumul des jours, onglet OPÉRATEURS). Sur plusieurs semaines : total des garnies ÷ total des opérateurs, uniquement sur les semaines où des opérateurs sont saisis (et non la moyenne des ratios)."),
        ("kg", "Garnies × fuseaux de la machine × (poids maxi − poids à vide) de la canette — poids dans la feuille PARAMÈTRES TABLEAU DE BORD. Semaines sans détail par machine : poids moyen par garnie de l’îlot."),
        ("Heures de marche", "Différence entre deux relevés du compteur horaire de la machine (COMPTEURS MÉTIERS), répartie à parts égales sur les semaines couvertes par le relevé (« estimée »). Corrections et compteurs bloqués : feuille PARAMÈTRES."),
        ("Heures d’ouverture", "Par machine et par semaine : somme des durées des postes réalisés par l’îlot, minimum 70 h par semaine travaillée (feuille OUVERTURE POSTES)."),
        ("TRS", "Heures de marche ÷ heures d’ouverture, sur les machines dont le compteur est relevé cette semaine-là. Machines à compteur bloqué exclues."),
        ("kg / h et garnies / h", "kg (ou garnies) des machines relevées ÷ leurs heures de marche, sur les mêmes machines et semaines."),
        ("Mois", "Une semaine est rattachée au mois de son jeudi."),
    ]
    for a, b in meth:
        sh.s(r, 1, a, "gras"); sh.s(r, 2, b, "txtw"); sh.merges.append("B%d:M%d" % (r, r)); sh.heights[r] = 30
        for c in range(3, 14):
            sh.e(r, c, "txtw")
        r += 1
    r += 1

    # positions du grand tableau (calculées avant d'écrire les synthèses)
    n_week = len(il)
    # ---- prépare la mise en page : synthèse année, mois, TRS îlot × mois, semaine tous îlots, machines année, détail
    yr_rows = len(ILN)
    months = sorted({x["mois"] for x in il})
    r_year = r
    r_month = r_year + 2 + yr_rows + 2
    r_trsm = r_month + 2 + len(months) + 1 + 2
    r_week = r_trsm + 2 + len(ILN) + 2
    weeks = sorted({x["w"] for x in il})
    r_mach = r_week + 2 + len(weeks) + 2
    r_det = r_mach + 2 + len(C["stats"]) + 2
    d0 = r_det + 2
    d1 = d0 + n_week - 1
    r_md = d1 + 3
    D = lambda c: "$%s$%d:$%s$%d" % (c, d0, c, d1)

    # ---- détail îlot × semaine (base)
    sect(r_det, "DÉTAIL ÎLOT × SEMAINE — base de tous les calculs (une ligne par îlot et par semaine)", 23)
    hd = ["Semaine", "Mois", "Îlot", "Garnies", "Opérateurs réalisés", "Opérateurs prévus", "Garnies comptées dans le ratio (opérateurs > 0)", "Opérateurs comptés",
          "Garnies / opérateur", "kg", "kg / opérateur", "Postes ouverts", "Heures d’ouverture par machine (h)", "Machines-semaines relevées", "Heures de marche (h)",
          "Heures d’ouverture comptées (h)", "TRS", "kg des machines relevées", "Heures base kg/h (h)", "kg / h", "Garnies des machines relevées", "Heures base garnies/h (h)", "Garnies / h", "Remarque"]
    heads(r_det + 1, hd)
    for i, x in enumerate(il):
        rr = d0 + i
        g, op = x["garnies"], x["op"]
        sh.n(rr, 1, x["w"], "int"); sh.s(rr, 2, MOIS[x["mois"] - 1], "txtc"); sh.s(rr, 3, x["nom"], "gras" if x["g"] == "TOUS" else "txt")
        sh.n(rr, 4, g, "int"); sh.n(rr, 5, op, "d1"); sh.n(rr, 6, x["prev"], "d1")
        sh.f(rr, 7, "IF(N(E%d)>0,N(D%d),0)" % (rr, rr), "f_int", (g or 0) if (op or 0) > 0 else 0)
        sh.f(rr, 8, "IF(N(E%d)>0,N(E%d),0)" % (rr, rr), "f_d1", (op or 0) if (op or 0) > 0 else 0)
        sh.f(rr, 9, 'IF(N(E%d)>0,D%d/E%d,"NA")' % (rr, rr, rr), "f_d1", div(g, op) if op else "NA")
        sh.n(rr, 10, x["kg"], "int")
        kop = x.get("kg_op") if x.get("kg_op") is not None else op
        sh.f(rr, 11, 'IF(AND(N(E%d)>0,ISNUMBER(J%d)),J%d/E%d,"NA")' % (rr, rr, rr, rr), "f_d1", div(x["kg"], op) if op and x["kg"] is not None else "NA")
        sh.n(rr, 12, x["postes"], "d1")
        sh.n(rr, 13, x["ouv"], "d1")
        sh.n(rr, 14, x["trs_n"] or 0, "int")
        sh.n(rr, 15, x["trs_h"], "d1"); sh.n(rr, 16, x["trs_o"], "d1")
        sh.f(rr, 17, 'IF(N(P%d)>0,O%d/P%d,"NA")' % (rr, rr, rr), "f_pct", div(x["trs_h"], x["trs_o"]) if x["trs_o"] else "NA")
        sh.n(rr, 18, x["kgh_kg"], "int"); sh.n(rr, 19, x["kgh_h"], "d1")
        sh.f(rr, 20, 'IF(N(S%d)>0,R%d/S%d,"NA")' % (rr, rr, rr), "f_d1", div(x["kgh_kg"], x["kgh_h"]) if x["kgh_h"] else "NA")
        sh.n(rr, 21, x["gh_n"], "int"); sh.n(rr, 22, x["gh_h"], "d1")
        sh.f(rr, 23, 'IF(N(V%d)>0,U%d/V%d,"NA")' % (rr, rr, rr), "f_d1", div(x["gh_n"], x["gh_h"]) if x["gh_h"] else "NA")
        rem = "Congés" if x.get("conge") else ("Pas de saisie" if not g and not op else ("Garnies sans opérateur saisi" if g and not op else ""))
        sh.s(rr, 24, rem, "gris")

    # ---- synthèse année par îlot (formules SOMME.SI sur le détail)
    sect(r_year, "SYNTHÈSE DE L’ANNÉE PAR ÎLOT (S%d à S%d) — formules sur le détail îlot × semaine" % (C["w0"], C["lastw"]), 13)
    heads(r_year + 1, ["Îlot", "Garnies", "Opérateurs réalisés", "Garnies / opérateur", "kg", "kg / opérateur", "Heures de marche (h)", "Heures d’ouverture (h)", "TRS",
                       "kg des machines relevées", "Heures base kg/h (h)", "kg / h", "Semaines saisies"])
    agg = {}
    for x in il:
        a = agg.setdefault(x["nom"], dict(g=0, op=0, gc=0, oc=0, kg=0, h=0, o=0, kk=0, kh=0, n=0))
        a["g"] += x["garnies"] or 0; a["op"] += x["op"] or 0; a["kg"] += x["kg"] or 0
        if (x["op"] or 0) > 0:
            a["gc"] += x["garnies"] or 0; a["oc"] += x["op"]
        a["h"] += x["trs_h"] or 0; a["o"] += x["trs_o"] or 0; a["kk"] += x["kgh_kg"] or 0; a["kh"] += x["kgh_h"] or 0
        a["n"] += 1 if (x["garnies"] or x["op"]) else 0
    for i, nm in enumerate(ILN):
        rr = r_year + 2 + i; a = agg.get(nm, {})
        t = "tot" if nm == "Tous les îlots" else None
        sh.s(rr, 1, nm, "tot_txt" if t else "gras")
        si = lambda c: 'SUMIFS(%s,%s,$A%d)' % (D(c), D("C"), rr)
        sh.f(rr, 2, si("D"), "tot_int" if t else "f_int", a.get("g"))
        sh.f(rr, 3, si("E"), "tot_d1" if t else "f_d1", a.get("op"))
        sh.f(rr, 4, 'IF(%s>0,%s/%s,"NA")' % (si("H"), si("G"), si("H")), "tot_d1" if t else "f_d1", div(a.get("gc"), a.get("oc")) or "NA")
        sh.f(rr, 5, si("J"), "tot_int" if t else "f_int", a.get("kg"))
        sh.f(rr, 6, 'IF(%s>0,%s/%s,"NA")' % (si("H"), 'SUMIFS(%s,%s,$A%d,%s,">0")' % (D("J"), D("C"), rr, D("E")), si("H")), "tot_d1" if t else "f_d1", None)
        sh.f(rr, 7, si("O"), "tot_d1" if t else "f_d1", a.get("h"))
        sh.f(rr, 8, si("P"), "tot_d1" if t else "f_d1", a.get("o"))
        sh.f(rr, 9, 'IF(H%d>0,G%d/H%d,"NA")' % (rr, rr, rr), "tot_pct" if t else "f_pct", div(a.get("h"), a.get("o")) or "NA")
        sh.f(rr, 10, si("R"), "tot_int" if t else "f_int", a.get("kk"))
        sh.f(rr, 11, si("S"), "tot_d1" if t else "f_d1", a.get("kh"))
        sh.f(rr, 12, 'IF(K%d>0,J%d/K%d,"NA")' % (rr, rr, rr), "tot_d1" if t else "f_d1", div(a.get("kk"), a.get("kh")) or "NA")
        sh.f(rr, 13, 'COUNTIFS(%s,$A%d,%s,">0")' % (D("C"), rr, D("D")), "tot_int" if t else "f_int", None)
    yr_first, yr_last = r_year + 2, r_year + 1 + len(ILN) - 1  # îlots sans « Tous »

    # ---- mois par mois (tous les îlots)
    sect(r_month, "MOIS PAR MOIS — TOUS LES ÎLOTS", 10)
    heads(r_month + 1, ["Mois", "N° mois", "Garnies", "Opérateurs réalisés", "Garnies / opérateur", "Heures de marche (h)", "Heures d’ouverture (h)", "TRS", "kg / h", "Semaines"])
    for i, m in enumerate(months):
        rr = r_month + 2 + i
        xs = [x for x in il if x["g"] == "TOUS" and x["mois"] == m]
        gc = sum((x["garnies"] or 0) for x in xs if (x["op"] or 0) > 0); oc = sum((x["op"] or 0) for x in xs if (x["op"] or 0) > 0)
        h = sum(x["trs_h"] or 0 for x in xs); o = sum(x["trs_o"] or 0 for x in xs)
        kk = sum(x["kgh_kg"] or 0 for x in xs); kh = sum(x["kgh_h"] or 0 for x in xs)
        sh.s(rr, 1, MOIS[m - 1], "gras"); sh.n(rr, 2, m, "int")
        cond = '%s,"Tous les îlots",%s,$B%d' % (D("C"), D("B").replace("$B$", "$B$"), rr)
        cond = '%s,"Tous les îlots",%s,$A%d' % (D("C"), D("B"), rr)
        sm = lambda c: "SUMIFS(%s,%s)" % (D(c), cond)
        sh.f(rr, 3, sm("D"), "f_int", sum(x["garnies"] or 0 for x in xs))
        sh.f(rr, 4, sm("E"), "f_d1", sum(x["op"] or 0 for x in xs))
        sh.f(rr, 5, 'IF(%s>0,%s/%s,"NA")' % (sm("H"), sm("G"), sm("H")), "f_d1", div(gc, oc) or "NA")
        sh.f(rr, 6, sm("O"), "f_d1", h); sh.f(rr, 7, sm("P"), "f_d1", o)
        sh.f(rr, 8, 'IF(G%d>0,F%d/G%d,"NA")' % (rr, rr, rr), "f_pct", div(h, o) or "NA")
        sh.f(rr, 9, 'IF(%s>0,%s/%s,"NA")' % (sm("S"), sm("R"), sm("S")), "f_d1", div(kk, kh) or "NA")
        sh.f(rr, 10, 'COUNTIFS(%s,"Tous les îlots",%s,$A%d,%s,">0")' % (D("C"), D("B"), rr, D("D")), "f_int", None)
    m_first, m_last = r_month + 2, r_month + 1 + len(months)

    # ---- TRS îlot × mois
    sect(r_trsm, "TRS PAR ÎLOT ET PAR MOIS — heures de marche ÷ heures d’ouverture", len(months) + 2)
    heads(r_trsm + 1, ["Îlot"] + [MOIS[m - 1] for m in months] + ["Année"])
    for i, nm in enumerate(ILN):
        rr = r_trsm + 2 + i
        sh.s(rr, 1, nm, "tot_txt" if nm == "Tous les îlots" else "gras")
        for j, m in enumerate(months):
            xs = [x for x in il if x["nom"] == nm and x["mois"] == m]
            h = sum(x["trs_h"] or 0 for x in xs); o = sum(x["trs_o"] or 0 for x in xs)
            c1 = 'SUMIFS(%s,%s,$A%d,%s,"%s")' % (D("O"), D("C"), rr, D("B"), MOIS[m - 1])
            c2 = 'SUMIFS(%s,%s,$A%d,%s,"%s")' % (D("P"), D("C"), rr, D("B"), MOIS[m - 1])
            sh.f(rr, 2 + j, 'IF(%s>0,%s/%s,"NA")' % (c2, c1, c2), "f_pct", div(h, o) or "NA")
        sh.f(rr, 2 + len(months), "I%d" % (yr_first + i), "tot_pct", div(agg.get(nm, {}).get("h"), agg.get(nm, {}).get("o")) or "NA")

    # ---- semaine par semaine, tous les îlots (base des graphiques)
    sect(r_week, "SEMAINE PAR SEMAINE — TOUS LES ÎLOTS (données des graphiques)", 8)
    heads(r_week + 1, ["Semaine", "Libellé", "Garnies", "Opérateurs réalisés", "Garnies / opérateur", "Heures de marche (h)", "Heures d’ouverture (h)", "TRS"])
    tous = {x["w"]: x for x in il if x["g"] == "TOUS"}
    for i, w in enumerate(weeks):
        rr = r_week + 2 + i; x = tous.get(w, {})
        cond = '%s,"Tous les îlots",%s,$A%d' % (D("C"), D("A"), rr)
        sh.n(rr, 1, w, "int"); sh.s(rr, 2, "S%d" % w, "txtc")
        sh.f(rr, 3, "SUMIFS(%s,%s)" % (D("D"), cond), "f_int", x.get("garnies") or 0)
        sh.f(rr, 4, "SUMIFS(%s,%s)" % (D("E"), cond), "f_d1", x.get("op") or 0)
        sh.f(rr, 5, "IF(D%d>0,C%d/D%d,NA())" % (rr, rr, rr), "f_d1", div(x.get("garnies"), x.get("op")))
        sh.f(rr, 6, "SUMIFS(%s,%s)" % (D("O"), cond), "f_d1", x.get("trs_h") or 0)
        sh.f(rr, 7, "SUMIFS(%s,%s)" % (D("P"), cond), "f_d1", x.get("trs_o") or 0)
        sh.f(rr, 8, "IF(G%d>0,F%d/G%d,NA())" % (rr, rr, rr), "f_pct", div(x.get("trs_h"), x.get("trs_o")))
    w_first, w_last = r_week + 2, r_week + 1 + len(weeks)

    # ---- machines sur l'année
    sect(r_mach, "MACHINES SUR L’ANNÉE (depuis S%d, début de la saisie par machine)" % C["mw0"], 15)
    heads(r_mach + 1, ["Îlot", "Machine", "Fuseaux", "Canette", "kg par garnie", "Rang dans l’îlot", "Garnies (total)", "Moyenne / semaine de l’îlot", "Utilisation",
                       "Semaines garnie / semaines îlot", "Dernière garnie", "Heures de marche (h)", "TRS", "kg / h", "Statut"])
    for i, d in enumerate(C["stats"]):
        rr = r_mach + 2 + i
        sh.s(rr, 1, d["ilot"]); sh.s(rr, 2, d["machine"], "gras"); sh.n(rr, 3, d["fx"], "int"); sh.s(rr, 4, d["can"], "txtc"); sh.n(rr, 5, d["kgGar"], "d1")
        sh.s(rr, 6, "%d / %d" % (d["rang"], d["n"]), "txtc"); sh.n(rr, 7, d["tot"], "int"); sh.n(rr, 8, d["moy"], "d1"); sh.n(rr, 9, d["util"], "pct")
        sh.s(rr, 10, "%d / %d" % (d["nOn"], d["nWg"]), "txtc"); sh.s(rr, 11, "S%d" % d["last"] if d["last"] else "jamais", "txtc")
        bq = d["statut"] == "Compteur bloqué"
        if bq:
            sh.s(rr, 12, "bloqué", "rouge"); sh.s(rr, 13, "bloqué", "rouge"); sh.s(rr, 14, "bloqué", "rouge")
        else:
            sh.n(rr, 12, d["h"], "d1"); sh.n(rr, 13, d["trs"], "pct"); sh.n(rr, 14, d["kgh"], "d1")
        sh.s(rr, 15, d["statut"] or "", "rouge" if d["statut"] in ("Compteur bloqué", "Jamais garnie", "Peu garnie") else "txt")

    # ---- détail machine × semaine
    mach = C["mach"]
    sect(r_md, "DÉTAIL MACHINE × SEMAINE — base des TRS, heures et kg / h par machine (semaines avec garnie ou heures relevées)", 13)
    heads(r_md + 1, ["Îlot", "Machine", "Autre nom", "Semaine", "Garnies", "kg", "Heures de marche (h)", "Heures estimées (relevé sur plusieurs semaines)", "Heures corrigées",
                     "Heures d’ouverture (h)", "TRS", "Compteur bloqué", "Remarque"])
    for i, m in enumerate(mach):
        rr = r_md + 2 + i
        sh.s(rr, 1, m["ilot"]); sh.s(rr, 2, m["machine"], "gras"); sh.s(rr, 3, m["alias"], "gris"); sh.n(rr, 4, m["w"], "int")
        sh.n(rr, 5, m["garnies"], "int"); sh.n(rr, 6, m["kg"], "int"); sh.n(rr, 7, m["h"], "d1")
        sh.s(rr, 8, "oui" if m["est"] else "", "txtc"); sh.s(rr, 9, "oui" if m["corr"] else "", "txtc"); sh.n(rr, 10, m["ouv"], "d1")
        ok = (m["h"] is not None) and m["ouv"] and not m["bq"]
        sh.f(rr, 11, 'IF(AND(ISNUMBER(G%d),N(J%d)>0,L%d=""),G%d/J%d,"NA")' % (rr, rr, rr, rr, rr), "f_pct", (m["h"] / m["ouv"]) if ok else "NA")
        sh.s(rr, 12, "bloqué" if m["bq"] else "", "rouge" if m["bq"] else "txtc")
        rem = ""
        if ok and m["h"] / m["ouv"] > 1.05:
            rem = "TRS > 100 % : relevé à vérifier"
        elif m["h"] is not None and m["h"] > 0 and not m["garnies"]:
            rem = "Heures de marche sans garnie"
        sh.s(rr, 13, rem, "rouge" if rem else "gris")
    widths = [16, 15, 15, 13, 12, 12, 13, 14, 12, 13, 12, 12, 13, 13, 13, 13, 11, 13, 12, 10, 13, 12, 10, 26]
    pos = dict(year=(yr_first, yr_last), month=(m_first, m_last), week=(w_first, w_last), r_year=r_year, r_week=r_week)
    return sh, widths, pos


# ------------------------------------------------------------- graphiques (DrawingML)
C_NS = 'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def _txpr(sz=900, color="595959", bold=False):
    return '<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="%d" b="%d"><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:latin typeface="Calibri"/></a:defRPr></a:pPr><a:endParaRPr lang="fr-FR"/></a:p></c:txPr>' % (sz, 1 if bold else 0, color)


def _title(t):
    return ('<c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="1200" b="1"><a:solidFill><a:srgbClr val="0B1726"/></a:solidFill></a:defRPr></a:pPr>'
            '<a:r><a:rPr lang="fr-FR" sz="1200" b="1"><a:solidFill><a:srgbClr val="0B1726"/></a:solidFill></a:rPr><a:t>%s</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>' % esc(t))


def _strref(ref, vals):
    return '<c:strRef><c:f>%s</c:f><c:strCache><c:ptCount val="%d"/>%s</c:strCache></c:strRef>' % (esc(ref), len(vals), "".join('<c:pt idx="%d"><c:v>%s</c:v></c:pt>' % (i, esc(v)) for i, v in enumerate(vals)))


def _numref(ref, vals, fmt):
    pts = "".join('<c:pt idx="%d"><c:v>%r</c:v></c:pt>' % (i, float(v)) for i, v in enumerate(vals) if v is not None)
    return '<c:numRef><c:f>%s</c:f><c:numCache><c:formatCode>%s</c:formatCode><c:ptCount val="%d"/>%s</c:numCache></c:numRef>' % (esc(ref), esc(fmt), len(vals), pts)


def chart_xml(kind, title, cat_ref, cats, series, fmt, horizontal=False, pct=False):
    """kind: 'line' ou 'bar' ; series: [(nom, ref, valeurs, couleur)]"""
    sers = []
    for i, (nm, ref, vals, colr) in enumerate(series):
        sp = ('<c:spPr><a:ln w="28575" cap="rnd"><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:round/></a:ln></c:spPr><c:marker><c:symbol val="circle"/><c:size val="5"/><c:spPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr></c:marker>' % (colr, colr)
              if kind == "line" else '<c:spPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr><c:invertIfNegative val="0"/>' % colr)
        dl = ('<c:dLbls><c:numFmt formatCode="%s" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>%s<c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>'
              % (esc(fmt), _txpr(800, "404040")) if kind == "bar" else "")
        sers.append('<c:ser><c:idx val="%d"/><c:order val="%d"/><c:tx><c:v>%s</c:v></c:tx>%s%s<c:cat>%s</c:cat><c:val>%s</c:val>%s</c:ser>'
                    % (i, i, esc(nm), sp, dl, _strref(cat_ref, cats), _numref(ref, vals, fmt), '<c:smooth val="0"/>' if kind == "line" else ""))
    ax = '<c:axId val="500001"/><c:axId val="500002"/>'
    if kind == "line":
        plot = '<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>%s<c:marker val="1"/>%s</c:lineChart>' % ("".join(sers), ax)
    else:
        plot = '<c:barChart><c:barDir val="%s"/><c:grouping val="clustered"/><c:varyColors val="0"/>%s<c:gapWidth val="60"/>%s</c:barChart>' % ("bar" if horizontal else "col", "".join(sers), ax)
    grid = '<c:majorGridlines><c:spPr><a:ln w="6350"><a:solidFill><a:srgbClr val="E6E6E6"/></a:solidFill></a:ln></c:spPr></c:majorGridlines>'
    catax = ('<c:catAx><c:axId val="500001"/><c:scaling><c:orientation val="%s"/></c:scaling><c:delete val="0"/><c:axPos val="%s"/><c:numFmt formatCode="General" sourceLinked="0"/>'
             '<c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:spPr><a:ln w="6350"><a:solidFill><a:srgbClr val="BFBFBF"/></a:solidFill></a:ln></c:spPr>%s<c:crossAx val="500002"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>'
             % ("maxMin" if horizontal else "minMax", "l" if horizontal else "b", _txpr(800)))
    valax = ('<c:valAx><c:axId val="500002"/><c:scaling><c:orientation val="minMax"/><c:min val="0"/></c:scaling><c:delete val="0"/><c:axPos val="%s"/>%s<c:numFmt formatCode="%s" sourceLinked="0"/>'
             '<c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:spPr><a:ln><a:noFill/></a:ln></c:spPr>%s<c:crossAx val="500001"/><c:crosses val="autoZero"/><c:crossBetween val="between"/></c:valAx>'
             % ("b" if horizontal else "l", grid, esc("0%" if pct else "#,##0.0" if "0.0" in fmt else "#,##0"), _txpr(800)))
    legend = '<c:legend><c:legendPos val="b"/><c:overlay val="0"/>%s</c:legend>' % _txpr(900) if len(series) > 1 else ""
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<c:chartSpace %s><c:roundedCorners val="0"/><c:chart>%s<c:autoTitleDeleted val="0"/><c:plotArea><c:layout/>%s%s%s</c:plotArea>%s<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>'
            '<c:spPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:ln w="9525"><a:solidFill><a:srgbClr val="D9D9D9"/></a:solidFill></a:ln></c:spPr></c:chartSpace>'
            % (C_NS, _title(title), plot, catax, valax, legend))


def drawing_xml(anchors):
    """anchors: [(col0, row0, col1, row1, rid, nom)] — index 0-based"""
    parts = []
    for i, (c0, r0, c1, r1, rid, nm) in enumerate(anchors):
        parts.append('<xdr:twoCellAnchor editAs="oneCell"><xdr:from><xdr:col>%d</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>%d</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>'
                     '<xdr:to><xdr:col>%d</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>%d</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>'
                     '<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="%d" name="%s"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr>'
                     '<xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
                     '<c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="%s"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor>'
                     % (c0, r0, c1, r1, i + 2, esc(nm), rid))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">%s</xdr:wsDr>' % "".join(parts))


def ecrire_calculs(src, calc_json, dst):
    C = json.load(open(calc_json, encoding="utf-8"))
    pkg = Pkg(src)
    pkg.remove_sheet(CALC_SHEET)
    X = Styles(pkg).build(SPEC)
    sh, widths, pos = calc_sheet(X, C)
    # graphiques : à droite des tableaux du haut (colonnes O et suivantes)
    q = "'%s'" % CALC_SHEET
    il = C["ilots"]
    ILN = [NOMS[k] for k in ILOTS]
    yf, yl = pos["year"]
    wf, wl = pos["week"]
    mf, ml = pos["month"]
    tous = {x["w"]: x for x in il if x["g"] == "TOUS"}
    weeks = sorted(tous)
    agg = {}
    for x in il:
        a = agg.setdefault(x["nom"], [0, 0, 0, 0])
        if (x["op"] or 0) > 0:
            a[0] += x["garnies"] or 0; a[1] += x["op"]
        a[2] += x["trs_h"] or 0; a[3] += x["trs_o"] or 0
    months = sorted({x["mois"] for x in il})
    mg = [sum((x["garnies"] or 0) for x in il if x["g"] == "TOUS" and x["mois"] == m) for m in months]
    charts = [
        chart_xml("line", "Garnies par opérateur — tous les îlots, par semaine", "%s!$B$%d:$B$%d" % (q, wf, wl), ["S%d" % w for w in weeks],
                  [("Garnies / opérateur", "%s!$E$%d:$E$%d" % (q, wf, wl), [div(tous[w]["garnies"], tous[w]["op"]) for w in weeks], "C1562F")], "0.0"),
        chart_xml("bar", "TRS — tous les îlots, par semaine", "%s!$B$%d:$B$%d" % (q, wf, wl), ["S%d" % w for w in weeks],
                  [("TRS", "%s!$H$%d:$H$%d" % (q, wf, wl), [div(tous[w]["trs_h"], tous[w]["trs_o"]) for w in weeks], "2E75B6")], "0%", pct=True),
        chart_xml("bar", "TRS de l’année par îlot", "%s!$A$%d:$A$%d" % (q, yf, yl), ILN,
                  [("TRS", "%s!$I$%d:$I$%d" % (q, yf, yl), [div(agg.get(n, [0] * 4)[2], agg.get(n, [0] * 4)[3]) for n in ILN], "2E75B6")], "0%", horizontal=True, pct=True),
        chart_xml("bar", "Garnies par opérateur de l’année par îlot", "%s!$A$%d:$A$%d" % (q, yf, yl), ILN,
                  [("Garnies / opérateur", "%s!$D$%d:$D$%d" % (q, yf, yl), [div(agg.get(n, [0] * 4)[0], agg.get(n, [0] * 4)[1]) for n in ILN], "C1562F")], "0.0", horizontal=True),
        chart_xml("bar", "Garnies par mois — tous les îlots", "%s!$A$%d:$A$%d" % (q, mf, ml), [MOIS[m - 1] for m in months],
                  [("Garnies", "%s!$C$%d:$C$%d" % (q, mf, ml), mg, "C1562F")], "#,##0"),
    ]
    # noms de parties libres
    def free(pattern):
        n = 1
        while pattern % n in pkg.parts:
            n += 1
        return pattern % n
    dpath = free("xl/drawings/drawing%d.xml")
    cpaths = []
    for cx in charts:
        p = free("xl/charts/chart%d.xml")
        pkg.put(p, cx); pkg.ct_override(p, CT_CHART); cpaths.append(p)
    top = pos["r_year"] - 1
    h = 18
    anchors = [(14, top, 24, top + h, "rId%d" % (i + 1), "Graphique %d" % (i + 1)) for i in range(0)]
    lay = [(14, top, 23, top + h), (23, top, 32, top + h), (14, top + h + 1, 23, top + 2 * h + 1), (23, top + h + 1, 32, top + 2 * h + 1), (14, top + 2 * h + 2, 23, top + 3 * h + 2)]
    anchors = [(a, b, c, d, "rId%d" % (i + 1), "Graphique %d" % (i + 1)) for i, (a, b, c, d) in enumerate(lay)]
    pkg.put(dpath, drawing_xml(anchors)); pkg.ct_override(dpath, CT_DRAW)
    pkg.put(relpath(dpath), '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>'
            % "".join('<Relationship Id="rId%d" Type="%s" Target="../charts/%s"/>' % (i + 1, RT_CHART, posixpath.basename(p)) for i, p in enumerate(cpaths)))
    widths = widths + [11] * 20
    spath = pkg.add_sheet(CALC_SHEET, sh.xml(widths, freeze=(5, 1), tab="FF2E75B6", drawing_rid="rId1"))
    pkg.put(relpath(spath), '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="%s" Target="../drawings/%s"/></Relationships>'
            % (RT_DRAW, posixpath.basename(dpath)))
    pkg.save(dst)
    print("Feuille « %s » écrite (%d lignes îlot × semaine, %d lignes machine × semaine, %d graphiques)." % (CALC_SHEET, len(il), len(C["mach"]), len(charts)))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "parametres":
        ajouter_parametres(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    elif cmd == "calculs":
        ecrire_calculs(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(__doc__)
