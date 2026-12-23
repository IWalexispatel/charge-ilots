// Navigation entre l'écran principal, la projection, les documents PDF et les analyses détaillées.
const hote = document.createElement('div'); hote.id = 'ecrans'; document.body.appendChild(hote);
const RACINE = hote.attachShadow({mode: 'open'});
const feuille = document.createElement('style'), scene = document.createElement('div'); RACINE.append(feuille, scene);
const ANALYSES = document.querySelector('.app');
let courant = null, memoire = {};

const LISTE_DOCS = [['synthese', 'Synthèse de la semaine'], ['grille', 'Tableau des îlots'], ['trs', 'TRS des îlots'], ['ilot', 'Fiche îlot'], ['ilots', 'Fiches de tous les îlots'], ['machine', 'Fiche machine'], ['machines', 'Garnies par machine'], ['postes', 'Garnies par jour et par poste'], ['annee', 'Bilan de l’année'], ['corriger', 'Données à corriger'], ['dossier', 'Dossier de réunion complet']];
// si une page contient plus de lignes que prévu, son contenu est légèrement réduit au lieu d'être coupé
function ajuster(racine) {
  racine.querySelectorAll('.pg').forEach(p => { const b = p.querySelector('.bd'), i = p.querySelector('.in'); i.style.zoom = ''; const dispo = b.clientHeight - 8; if (i.offsetHeight > dispo && i.offsetHeight) i.style.zoom = (dispo / i.offsetHeight * 0.995).toFixed(4); });
}
class Documents extends Ecran {
  state = {d: 'synthese', s: SL, p: null, k: 'TOUS', m: null};
  componentDidMount() { this.tailler = () => this.echelle(); window.addEventListener('resize', this.tailler); }
  componentWillUnmount() { window.removeEventListener('resize', this.tailler); }
  valeurs() { const S = this.state, T = IL[0], s = gpo(T, S.s) == null ? SL : S.s, p = S.p && S.p !== s && gpo(T, S.p) != null ? S.p : pv(T, s, 'g') || s + 1;
    const k = S.k && S.k !== 'TOUS' ? S.k : IL[1].k, m = D.m.find(z => z[0] + z[1] === S.m) || MA(k).slice().sort((a, b) => (mg(b, s) || 0) - (mg(a, s) || 0))[0]; return {s, p, k, m}; }
  renderVals() {
    const S = this.state, {s, p, k, m} = this.valeurs(), T = IL[0], av = pv(T, s, 'g'), ap = R(s + 1, W1).find(q => gpo(T, q) != null);
    return {s, p, k, m: m[0] + m[1], retour: () => aller('accueil', {s: this.state.s}), noB: !av, noN: !ap, moins: () => this.setState({s: av, p: null}), plus: () => this.setState({s: ap, p: null}),
      liste: LISTE_DOCS.map(([d, n]) => ({n, on: d === S.d, bg: d === S.d ? '#14202e' : 'transparent', fg: d === S.d ? '#ffffff' : '#14202e', go: () => { this.setState({d}); window.scrollTo(0, 0); }})),
      titre: LISTE_DOCS.find(z => z[0] === S.d)[1], nb: this.pages ? this.pages.length + (this.pages.length > 1 ? ' pages' : ' page') : '',
      chIlot: S.d === 'ilot', chMach: S.d === 'machine', ilots: IL.slice(1), setK: e => this.setState({k: e.target.value, m: null}), setM: e => this.setState({m: e.target.value}),
      machs: D.m.map(z => ({k: z[0] + z[1], n: z[1] + ', ' + nom(z[0])})).sort((a, b) => a.n.localeCompare(b.n, 'fr', {numeric: true})), imprimer: () => this.imprimer()};
  }
  peindre() {
    const {s, p, k, m} = this.valeurs(), cle = [this.state.d, s, p, k, m[0] + m[1]].join('|');
    const neuf = cle !== this.cle; if (neuf) { this.cle = cle; this.pages = documents(s, p, k, m)[this.state.d](); this.nomFichier = [this.state.d === 'ilot' ? 'Fiche îlot ' + nom(k) : this.state.d === 'machine' ? 'Fiche machine ' + m[1] : LISTE_DOCS.find(z => z[0] === this.state.d)[1], this.state.d === 'annee' ? D.annee : 'S' + s].join(' '); }
    super.peindre();
    if (neuf) { this.boite = RACINE.getElementById('pages'); this.boite.innerHTML = this.pages.map(h => '<div class="feuille">' + h + '</div>').join(''); ajuster(this.boite); this.echelle(); }
  }
  echelle() { if (!this.boite) return; const l = this.boite.clientWidth; this.boite.querySelectorAll('.feuille').forEach(x => { const w = x.firstChild.offsetWidth; x.style.zoom = Math.min(1.25, l / w).toFixed(4); }); }
  imprimer() {
    const vieux = document.getElementById('impression'); if (vieux) vieux.remove();
    const f = document.createElement('iframe'); f.id = 'impression'; f.setAttribute('aria-hidden', 'true'); f.style.cssText = 'position:fixed;left:-9999px;top:0;width:1200px;height:900px;border:0'; document.body.appendChild(f);
    const larges = this.pages.map(h => h.includes('width: 1123px')), mixte = new Set(larges).size > 1, d = f.contentDocument, titre = document.title;
    d.open(); d.write('<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>' + esc0(this.nomFichier) + '</title><style>' + POLICE + (mixte ? '@page paysage{size:297mm 210mm;margin:0}@page portrait{size:210mm 297mm;margin:0}.L{page:paysage}.P{page:portrait}' : '@page{size:' + (larges[0] ? '297mm 210mm' : '210mm 297mm') + ';margin:0}')
      + '*{-webkit-print-color-adjust:exact;print-color-adjust:exact}body{margin:0}.L,.P{break-after:page;overflow:hidden}.L:last-child,.P:last-child{break-after:auto}.L{width:297mm;height:209.9mm}.P{width:210mm;height:296.9mm}' + CSS_DOC + '</style></head><body>' + this.pages.map((h, i) => '<div class="' + (larges[i] ? 'L' : 'P') + '">' + h + '</div>').join('') + '</body></html>'); d.close();
    d.fonts.load('600 14px Inter').catch(() => {}).then(() => d.fonts.ready).then(() => { ajuster(d); document.title = this.nomFichier; const fin = () => { document.title = titre; }; f.contentWindow.addEventListener('afterprint', fin); setTimeout(fin, 60000); f.contentWindow.focus(); f.contentWindow.print(); });
  }
}
const esc0 = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');

const VUES = {accueil: [Accueil, 'accueil'], projection: [Projection, 'projection'], documents: [Documents, 'documents']};
function aller(vue, etat, sansHistorique) {
  if (courant && courant.vif) { Object.assign(memoire, (({s, p, k, m, u}) => ({s, p, k, m, u}))(courant.state)); courant.fermer(); }
  Object.assign(memoire, etat || {}); courant = null;
  if (vue !== 'projection' && document.fullscreenElement) document.exitFullscreen().catch(() => {});
  if (!sansHistorique) history.pushState({vue}, '');
  const an = vue === 'analyses'; ANALYSES.hidden = !an; hote.hidden = an; document.body.classList.toggle('analyses', an);
  if (an) { window.dispatchEvent(new Event('resize')); window.scrollTo(0, 0); return; }
  const [C, n] = VUES[vue], e = Object.fromEntries(Object.entries(memoire).filter(([k, v]) => v !== undefined)); if (vue === 'accueil' && !e.k) e.k = 'TOUS'; if (vue === 'projection' && e.k === 'TOUS') e.k = null;
  feuille.textContent = ':host([hidden]){display:none}' + STYLES[n]; courant = new C(scene, GABARITS[n], e); courant.ouvrir(); window.scrollTo(0, 0);
  if (vue === 'projection' && !sansHistorique && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => {});
}
window.addEventListener('popstate', e => aller((e.state && e.state.vue) || 'accueil', null, true));
{ const b = document.createElement('button'); b.type = 'button'; b.className = 'retour'; b.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4 11l8-7 8 7"/><path d="M6 10v10h12V10"/></svg>Accueil'; b.addEventListener('click', () => aller('accueil')); const t = document.querySelector('.tabs'); t.insertBefore(b, t.children[1]); }
history.replaceState({vue: 'accueil'}, ''); aller('accueil', null, true);
