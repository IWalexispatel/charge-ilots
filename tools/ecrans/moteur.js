// Petit moteur d'affichage : lit un gabarit HTML ({{ valeur }}, <sc-for>, <sc-if>, onClick…), le remplit avec
// ce que renvoie renderVals(), puis met à jour la page sans perdre le focus, la saisie ni le défilement.
const VIDES = new Set(['img', 'input', 'br', 'hr']);
const ENT = {amp: '&', lt: '<', gt: '>', quot: '"', nbsp: '\u00a0', '#39': "'"};
const dec = t => t.replace(/&(amp|lt|gt|quot|nbsp|#39);/g, (_, e) => ENT[e]);

function lire(src) {
  const re = /<!--[\s\S]*?-->|<(\/?)([a-zA-Z][\w-]*)((?:\s+[\w:-]+(?:="[^"]*")?)*)\s*\/?>|[^<]+/g;
  const racine = {c: []}, pile = [racine]; let m;
  while ((m = re.exec(src))) {
    const haut = pile[pile.length - 1];
    if (!m[2]) { if (!m[0].startsWith('<!--') && m[0].trim()) haut.c.push({x: dec(m[0].replace(/\s+/g, ' '))}); else if (/^ +$/.test(m[0])) haut.c.push({x: ' '}); continue; }
    if (m[1]) { if (haut.t !== m[2]) throw new Error('Gabarit : </' + m[2] + '> inattendu dans <' + haut.t + '>'); pile.pop(); continue; }
    const n = {t: m[2], a: [], c: []};
    m[3].replace(/([\w:-]+)(?:="([^"]*)")?/g, (_, k, v) => { n.a.push([k, v == null ? '' : dec(v)]); return ''; });
    haut.c.push(n); if (!VIDES.has(m[2])) pile.push(n);
  }
  if (pile.length > 1) throw new Error('Gabarit : <' + pile[pile.length - 1].t + '> non fermé');
  return racine.c;
}
const chercher = (p, v) => p.split('.').reduce((o, k) => o == null ? o : o[k], v);
const remplir = (s, v) => { const seul = s.match(/^\{\{\s*([\w.$]+)\s*\}\}$/); if (seul) return chercher(seul[1], v);
  return s.replace(/\{\{\s*([\w.$]+)\s*\}\}/g, (_, p) => { const x = chercher(p, v); return x == null ? '' : x; }); };
function deplier(ns, v, out = []) {
  ns.forEach(n => {
    if (n.x != null) { const t = remplir(n.x, v); if (t != null && t !== '' && t !== false) out.push(String(t)); return; }
    const a = k => (n.a.find(z => z[0] === k) || [])[1];
    if (n.t === 'sc-if') { if (remplir(a('value'), v)) deplier(n.c, v, out); return; }
    if (n.t === 'sc-for') { (remplir(a('list'), v) || []).forEach(it => deplier(n.c, Object.assign(Object.create(v), {[a('as')]: it}), out)); return; }
    out.push({t: n.t, a: n.a.map(([k, s]) => [k, remplir(s, v)]), c: deplier(n.c, v)});
  });
  return out;
}
const EV = {onClick: 'click', onChange: 'input', onKeyDown: 'keydown'};
function poser(el, attrs) {
  const vus = new Set(); let val;
  attrs.forEach(([k, v]) => {
    if (EV[k]) { const e = k === 'onChange' && el.tagName === 'SELECT' ? 'change' : EV[k]; el.__ev = el.__ev || {}; if (!(e in el.__ev)) el.addEventListener(e, x => el.__ev[e] && el.__ev[e](x)); el.__ev[e] = v; return; }
    if (k === 'value' && el.tagName !== 'OPTION') { val = v; return; }
    if (typeof v === 'boolean' && k.startsWith('aria-')) v = String(v);
    if (v == null || v === false) return;
    if (v === true) v = '';
    vus.add(k); if (el.getAttribute(k) !== String(v)) el.setAttribute(k, v);
  });
  [...el.attributes].forEach(x => { if (!vus.has(x.name)) el.removeAttribute(x.name); });
  return val;
}
function accorder(par, vs) {
  vs.forEach((v, i) => {
    let n = par.childNodes[i];
    if (typeof v === 'string') { if (n && n.nodeType === 3) { if (n.data !== v) n.data = v; } else { const t = document.createTextNode(v); n ? par.replaceChild(t, n) : par.appendChild(t); } return; }
    if (!n || n.nodeType !== 1 || n.localName !== v.t) { const e = document.createElement(v.t); n ? par.replaceChild(e, n) : par.appendChild(e); n = e; }
    const val = poser(n, v.a); if (!n.hasAttribute('data-libre')) accorder(n, v.c);
    if (val !== undefined && n.value !== String(val == null ? '' : val)) n.value = val == null ? '' : val;
  });
  while (par.childNodes.length > vs.length) par.removeChild(par.lastChild);
}
class Ecran {
  constructor(hote, gabarit, etat) { this.hote = hote; this.g = lire(gabarit); this.depart = etat || {}; }
  ouvrir() { Object.assign(this.state, this.depart); this.vif = true; this.peindre(); if (this.componentDidMount) this.componentDidMount(); }
  setState(o) { Object.assign(this.state, o); if (this.vif) this.peindre(); }
  peindre() { accorder(this.hote, deplier(this.g, this.renderVals())); }
  fermer() { this.vif = false; if (this.componentWillUnmount) this.componentWillUnmount(); this.hote.replaceChildren(); }
}
