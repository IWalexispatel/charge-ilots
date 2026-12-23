// Données et règles de calcul communes aux écrans et aux documents.
// D vient du moteur de calcul du tableau de bord (window.__api.donnees) : rien n'est figé, tout suit le classeur.
const D=window.__api.donnees();
const {w0:W0,w1:W1,s0:S0,sl:SL,mw0:MW0}=D; // 1re et dernière semaines, début de la moyenne, dernière semaine complète, 1re semaine détaillée par machine
const A0=Math.max(S0,W1-17); // début des graphiques courts
const REF='S'+S0+' à S'+SL;
// lundi de la semaine ISO 1
const LUNDI1=(()=>{const j=new Date(Date.UTC(D.annee,0,4));return j.getTime()-((j.getUTCDay()||7)-1)*864e5})();
const semDe=t=>Math.floor((t-LUNDI1)/6048e5)+1;
// jours fériés tombant du lundi au samedi : {semaine:[jour 0-5]}
const FER=(()=>{const a=D.annee,g=a%19,c=Math.floor(a/100),h=(c-Math.floor(c/4)-Math.floor((8*c+13)/25)+19*g+15)%30,i=h-Math.floor(h/28)*(1-Math.floor(29/(h+1))*Math.floor((21-g)/11)),j=(a+Math.floor(a/4)+i+2-c+Math.floor(c/4))%7,l=i-j,m=3+Math.floor((l+40)/44),d=l+28-31*Math.floor(m/4),P=Date.UTC(a,m-1,d),o={};
[Date.UTC(a,0,1),P+864e5,Date.UTC(a,4,1),Date.UTC(a,4,8),P+39*864e5,P+50*864e5,Date.UTC(a,6,14),Date.UTC(a,7,15),Date.UTC(a,10,1),Date.UTC(a,10,11),Date.UTC(a,11,25)].forEach(t=>{const n=(new Date(t).getUTCDay()+6)%7;if(n<6)(o[semDe(t)]=o[semDe(t)]||[]).push(n)});return o})();
const IL=D.il, BLK=D.bloques, AL=D.alertes;
const at=(a,s)=>s<W0||s>W1?null:a[s-W0];
const gpo=(il,s)=>{const g=at(il.g,s),o=at(il.o,s);return o?g/o:null};
const avg=il=>{let g=0,o=0;for(let s=S0;s<=SL;s++)if(at(il.o,s)){g+=at(il.g,s);o+=at(il.o,s)}return g/o};
const f=(v,d=1)=>v==null?'—':(Math.round(v*10**d+1e-7)/10**d).toFixed(d).replace('.',',');
const n0=v=>v==null?'—':String(v).replace('.',',');
const sg=v=>v==null?'—':(v>0.05?'+':v<-0.05?'−':'')+f(Math.abs(v))+' %';
const dl=(a,b)=>a==null||!b?null:(a/b-1)*100;
const MO=['janv.','févr.','mars','avr.','mai','juin','juil.','août','sept.','oct.','nov.','déc.'];
const dt=(s,j)=>{const x=new Date(LUNDI1+((s-1)*7+j)*864e5);return x.getUTCDate()+' '+MO[x.getUTCMonth()]};
const rng=s=>dt(s,0)+' au '+dt(s,5);
const st=(il,s)=>D.conges.semaines.includes(s)?D.conges.libelle:at(il.g,s)==null?'Semaine sans saisie':!at(il.g,s)&&!at(il.o,s)?'Rien de saisi':!at(il.o,s)?'Opérateurs non saisis':'';
const prev=(il,s)=>{for(let q=s-1;q>=W0;q--)if(gpo(il,q)!=null)return q;return null};
const MA=k=>D.m.filter(m=>k==='TOUS'||m[0]===k);
const mg=(m,s)=>at(m[4],s);
const nom=k=>IL.find(i=>i.k===k).n;
const R=(a,b)=>Array.from({length:b-a+1},(_,i)=>a+i);
const curve=(vals,w,h,o={})=>{const ok=vals.filter(v=>v!=null),p=o.pad||0,mx=o.max||Math.max(...ok,o.ref||0)*1.12||1,mn=o.min||0,X=i=>p+(w-2*p)*(vals.length<2?.5:i/(vals.length-1)),Y=v=>h-(h*(v-mn)/(mx-mn));let d='',pen=false;vals.forEach((v,i)=>{if(v==null){pen=false;return}d+=(pen?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);pen=true});return{d,X,Y,mx}};
const UN=[['g','Garnies / opé',1,'garnies par opérateur'],['k','kg / opé',0,'kg par opérateur'],['gh','Garnies / h',2,'garnies par heure de marche'],['kh','kg / h',1,'kg par heure de marche'],['t','TRS',1,'de TRS']];
const ud=u=>UN.find(x=>x[0]===u)[2], ul=u=>UN.find(x=>x[0]===u)[3];
const val=(il,s,u)=>{if(u==='t')return at(il.t,s);if(u==='gh'||u==='kh')return at(il[u],s);const o=at(il.o,s),n=at(u==='k'?il.kg:il.g,s);return o?n/o:null};
const moy=(il,u)=>{if(u==='t')return il.tm;let n=0,d=0;for(let s=S0;s<=SL;s++){const v=val(il,s,u),w=at(u==='gh'||u==='kh'?il.h:il.o,s);if(v!=null&&w){n+=v*w;d+=w}}return d?n/d:null};
const petit=(il,s)=>{const o=at(il.o,s);return o!=null&&o>0&&o<4};
const fu=(v,u)=>f(v,ud(u))+(u==='t'&&v!=null?' %':'');
const tx=(il,s)=>{const v=at(il.t,s);return v==null?'—':(at(il.e,s)?'≈ ':'')+f(v)+' %'};
const pts=(a,b)=>a==null||b==null?'—':(a-b>0.05?'+':a-b<-0.05?'−':'')+f(Math.abs(a-b))+' pt';
const dn=(a,b,d=0)=>{if(a==null||b==null)return'—';const x=a-b;return Math.abs(x)<0.05?'=':(x>0?'+':'−')+(Number.isInteger(+Math.abs(x).toFixed(1))?Math.abs(x).toFixed(0):f(Math.abs(x),1))};
const pv=(il,s,u)=>{for(let q=s-1;q>=W0;q--)if(val(il,q,u)!=null)return q;return null};
const lab=d=>d==null?'':d>15?'nettement mieux':d>5?'mieux':d>=-5?'=':d>=-15?'moins bien':'nettement moins bien';
const cap=t=>t.charAt(0).toUpperCase()+t.slice(1);
const nul=(il,s,u)=>u!=='g'&&u!=='k'&&at(il.g,s)?'Compteurs non relevés':st(il,s)||'Pas de donnée';
const verdict=(il,s,p,u)=>{const v=val(il,s,u),w=p?val(il,p,u):null,m=moy(il,u);if(v==null)return nul(il,s,u);if(u==='t'){const a=w==null?'':pts(v,w)+' sur S'+p+', ',d=v-m;return'TRS '+a+pts(v,m)+' sur sa moyenne'+(v<40?(d>0?', mais':',')+' sous 40 %':'')}
const b=lab(dl(v,m)),B=b==='='?'proche de sa moyenne':b+' que d’habitude';if(!w)return cap((pv(il,s,u)==null?'première valeur saisie, ':w===0?'S'+p+' était à 0, ':'pas de valeur en S'+p+', ')+B);const a=lab(dl(v,w));if(a===b)return a==='='?'Au niveau de S'+p+' et de sa moyenne':cap(a)+' que S'+p+' et que d’habitude';return cap(a==='='?'au niveau de S'+p:a+' que S'+p)+', '+B};
const min1=t=>/^(TRS|S\d)/.test(t)?t:t.charAt(0).toLowerCase()+t.slice(1);
const JR=['lundi','mardi','mercredi','jeudi','vendredi','samedi'];
const pourquoi=(il,s,p,u)=>{const g=at(il.g,s),q=p&&at(il.g,p),o=at(il.o,s),r=p&&at(il.o,p);if(u==='t')return at(il.t,s)==null?'':at(il.e,s)?'Valeur estimée : les compteurs sont relevés toutes les deux semaines. ':'';if(g==null||q==null||!o||!r)return'';const a=+(g-q).toFixed(1),b=+(o-r).toFixed(1),eg=Math.abs(b)<.3,A=a===0?'autant de garnies qu’en S'+p:n0(Math.abs(a))+(Math.abs(a)>1?' garnies de ':' garnie de ')+(a>0?'plus':'moins')+' qu’en S'+p,Bt=n0(Math.abs(b))+(Math.abs(b)>=2?' opérateurs de ':' opérateur de ')+(b>0?'plus':'moins'),op=a&&Math.sign(g/o-q/r)!==Math.sign(a);let t=eg?(b===0?'À effectif égal, ':'À effectif presque égal, ')+A:cap(A)+(op?', mais ':' avec ')+Bt;const x=at(il.d,s),y=x&&at(il.d,p);if(y&&a){let m=0;for(let i=1;i<6;i++)if((x[i]-y[i])*Math.sign(a)>(x[m]-y[m])*Math.sign(a))m=i;const z=(x[m]-y[m])/a;if(z>=.4&&z<=1)t+=', dont '+n0(Math.abs(x[m]-y[m]))+' le '+JR[m]+' ('+n0(y[m])+' → '+n0(x[m])+((FER[a<0?s:p]||[]).includes(m)?', férié en S'+(a<0?s:p):'')+')'}return t+'. '};
const tend=(il,s,u)=>{if(u==='t'||val(il,s,u)==null||petit(il,s))return'';const w=[];for(let q=s;q>=W0&&w.length<6;q--)if(val(il,q,u)!=null)w.push(q);if(w.length<6)return'';const m=l=>{let n=0,d=0;l.forEach(q=>{const z=u==='g'||u==='k'?at(il.o,q):at(il.h,q);n+=val(il,q,u)*z;d+=z});return n/d};return'De S'+w[2]+' à S'+w[0]+' contre S'+w[5]+' à S'+w[3]+' : '+sg(dl(m(w.slice(0,3)),m(w.slice(3))))+'.'};
const mt=(m,s)=>at(m[5],s);
const vide=s=>at(IL[0].g,s)==null;
const mD=(k,s,p)=>s<MW0||!p||p<MW0||vide(s)||vide(p)?[]:MA(k).map(m=>{const a=mg(m,s),b=p?mg(m,p):null;return{m,a:a||0,b:b||0,d:(a||0)-(b||0)}}).filter(x=>x.a||x.b);
const norm=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const alr=(k,m)=>m?AL.filter(a=>a.m===m||(a.q||'').includes(m)):k==='TOUS'?AL:[...AL.filter(a=>a.k===k),...AL.filter(a=>a.k==='TOUS')];
const PV='#93d5ab',PJ='#ffd84f',PO='#ffab40',PR='#ec5b50',PG='#d8dee5';
const nv=(d,t)=>t?(d==null?-1:d>=85?0:d>=70?1:d>=40?2:3):(d==null?-1:d>=-5?0:d>=-15?1:d>=-25?2:3);
const PC=[PV,PJ,PO,PR], MOT=['normal','à surveiller','en baisse','alerte'], MOTT=['objectif atteint','proche','loin','critique'];
const niv=(il,s,u)=>u==='t'?nv(val(il,s,u),1):nv(dl(val(il,s,u),moy(il,u)));
const pc=n=>n<0?PG:PC[n];
const LG=t=>t?[[PV,'objectif, 85 % et plus'],[PJ,'proche, 70 à 85 %'],[PO,'loin, 40 à 70 %'],[PR,'critique, < 40 %']]:[[PV,'normal, −5 % et mieux'],[PJ,'à surveiller, −5 à −15 %'],[PO,'en baisse, −15 à −25 %'],[PR,'alerte, pire que −25 %']];
const et=l=>l.join(', ').replace(/, ([^,]*)$/,' et $1');
