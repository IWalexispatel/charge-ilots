// Écran principal et projection : état, puis valeurs injectées dans accueil.html et projection.html.
class Accueil extends Ecran {
state={k:'TOUS',m:null,s:SL,p:null,u:'g',tri:true,all:false,al:false,yr:false,q:'',po:false};
componentDidMount(){this.ctr()}
ctr(){const e=RACINE.getElementById('frise');if(e&&e.scrollWidth>e.clientWidth){const y=this.state.yr||this.state.s<A0,n=W1-(y?W0:A0)+1,i=this.state.s-(y?W0:A0);e.scrollLeft=e.scrollWidth*i/n-e.clientWidth/2}}
go(o,d){return()=>{this.setState({...o,q:''});setTimeout(()=>{this.ctr();if(d&&window.innerWidth<900){const e=RACINE.getElementById('detail');e&&e.scrollIntoView()}},60)}}
renderVals(){
const S=this.state,{s,u}=S,il=IL.find(i=>i.k===S.k),M=S.m&&D.m.find(m=>m[0]+m[1]===S.m),G=(o,d)=>this.go(o,d),T=IL[0],t=u==='t';
const pa=pv(T,s,'g')||s+1,p=S.p&&S.p!==s?S.p:pa,yr=S.yr||s<A0||A0<=W0,W=yr?R(W0,W1):R(A0,W1);
const ser=M?W.map(q=>t?mt(M,q):mg(M,q)):W.map(q=>val(il,q,u)),ok=ser.filter(x=>x!=null);
let a;if(M){const z=R(Math.max(S0,MW0),SL).filter(q=>!vide(q)&&(!t||mt(M,q)!=null)).map(q=>(t?mt(M,q):mg(M,q))||0);a=z.length?z.reduce((x,y)=>x+y,0)/z.length:0}else a=moy(il,u);
const mx=Math.max(a||0,...ok,.001),H=178;
const wk=W.map((q,i)=>{const v=ser[i],on=q===s,cp=q===p,e=v==null;return{al:'S'+q+' : '+(e?(M?(q<MW0?'détail disponible depuis S'+MW0:vide(q)?'sans saisie':'aucune garnie'):nul(il,q,u)):M?f(v,t?1:0):fu(v,u)),v:e||(yr&&!on&&!cp)?'':yr&&cp&&Math.abs(s-p)<3?'':M?f(v,t?1:0):f(v,ud(u)),vc:on?'#a8431b':'#14202e',h:e?'9px':Math.max(1,88*v/mx)+'%',c:on&&!e?'#c1562f':cp&&!e?'#ffffff':e?'transparent':'#b9c3ce',b:e?'1.5px dashed '+(on?'#c1562f':'#a3afbc'):cp?'2.5px solid #c1562f':'0',l:yr?(on||(q%5===0&&Math.abs(q-s)>2)?'S'+q:''):'S'+q,fw:on||cp?700:400,lc:on?'#a8431b':cp?'#14202e':'#54616f',pick:G({s:q,p:null})}});
let ls=IL.slice(1).map(i=>{const v=val(i,s,u),b=moy(i,u);return{i,v,e:dl(v,b),r:t?v:dl(v,b)}});
const pro=ls.filter(x=>x.r!=null&&niv(x.i,s,u)>=(t?3:1)).sort((x,y)=>x.r-y.r);
if(S.tri)ls.sort((x,y)=>(x.r??1e9)-(y.r??1e9));
const tv=val(T,s,u),te=dl(tv,moy(T,u));ls=[{i:T,v:tv,e:te},...ls];
const list=ls.map(({i,v,e})=>{const on=S.k===i.k,c=pc(niv(i,s,u)),ho=(!t&&petit(i,s))||v==null;return{n:i.n,v:t?pts(v,i.tm):f(v,ud(u)),vz:t?'13px':'19px',d:v==null?(at(i.g,s)&&!at(i.o,s)&&!t?'non saisi':'—'):t?f(v)+' %':sg(e),on,bg:on?'#14202e':'transparent',fg:on?'#ffffff':'#14202e',pb:ho?'transparent':c,pc:v==null?'transparent':c,pf:ho&&on?'#ffffff':'#14202e',t:t?f(gpo(i,s)):tx(i,s).replace(' %',''),tc:!t&&at(i.t,s)!=null&&at(i.t,s)<40?PR:'transparent',pick:G({k:i.k,m:null,all:false,al:false},1)}});
const v=val(il,s,u),x=at(il.d,s),y=at(il.d,p),A=q=>at(il.o,q)||null;
const To=q=>at(T.o,q)||null,tt=at(T.t,s),tp=at(T.t,p),gg=dl(at(T.g,s),at(T.g,p));
const gv=t?gpo(T,s):tv,gu=t?'g':u,ge=dl(gv,moy(T,gu));
const kp=[{l:UN.find(z=>z[0]===gu)[1]+', atelier',v:gv==null?'NA':f(gv,ud(gu)),d:gv==null?nul(T,s,gu).toLowerCase():sg(ge)+' vs moy.',c:gv==null?'#e4e9ee':pc(niv(T,s,gu))},{l:'TRS atelier',v:tt==null?'NA':tx(T,s),d:tt==null?'non relevé':'objectif 85 %',c:tt==null?'#e4e9ee':pc(niv(T,s,'t'))},{l:'Garnies',v:n0(at(T.g,s)),d:gg==null?'—':sg(gg)+' vs S'+p,c:'#e4e9ee'},{l:'Opérateurs / prévus',v:n0(To(s)),d:To(s)?'sur '+n0(at(T.v,s)):'non saisis',c:'#e4e9ee'}];
let tb,big,h1,why;
if(M){const X0=q=>q<MW0||vide(q),Z=q=>X0(q)?null:mg(M,q)||0,g=Z(s),h=Z(p);big=g==null?'—':t?(mt(M,s)==null?'NA':f(mt(M,s))):n0(g);h1='Machine '+M[1]+', îlot '+nom(M[0]);
why=(s<MW0?'Le détail par machine existe depuis S'+MW0+'.':vide(s)?'S'+s+' : semaine sans saisie.':(g?g+(g>1?' garnies':' garnie'):'Aucune garnie')+' en S'+s+(h==null?'.':', '+h+' en S'+p+'.'))+(BLK.includes(M[1])?' Compteur horaire bloqué : pas de TRS.':'');
const rk=(q,z)=>z?MA(M[0]).filter(m=>(mg(m,q)||0)>z).length+1+' / '+MA(M[0]).length:'—';
tb=[{l:'Garnies',a:n0(g),b:n0(h),d:dn(g,h)},{l:'TRS',a:mt(M,s)==null?'NA':(at(il.e,s)?'≈ ':'')+f(mt(M,s)),b:mt(M,p)==null?'NA':(at(il.e,p)?'≈ ':'')+f(mt(M,p)),d:pts(mt(M,s),mt(M,p))},{l:'Rang dans l’îlot',a:rk(s,g),b:rk(p,h),d:''},{l:'Fuseaux',a:n0(M[2]),b:'',d:''},{l:'Canette',a:M[3]||'—',b:'',d:''}]}
else{big=v==null?'NA':f(v,ud(u));h1=il.n+' : '+min1(verdict(il,s,p,u));why=pourquoi(il,s,p,u)+tend(il,s,u);
if(v==null&&at(il.g,s))why=n0(at(il.g,s))+' garnies saisies, mais '+(u!=='g'&&u!=='k'?'les compteurs ne sont pas relevés':'pas les opérateurs')+' : le calcul est impossible.'+(s>SL?' Dernière semaine complète : S'+SL+'.':'');
const vb=val(il,p,u);tb=[{l:'Garnies',a:n0(at(il.g,s)),b:n0(at(il.g,p)),d:dn(at(il.g,s),at(il.g,p))},{l:'Opérateurs',a:n0(A(s)),b:n0(A(p)),d:dn(A(s),A(p))},{l:'Postes ouverts',a:n0(at(il.p,s)),b:n0(at(il.p,p)),d:dn(at(il.p,s),at(il.p,p))},...(t?[{l:'Opérateurs prévus',a:n0(at(il.v,s)||null),b:n0(at(il.v,p)||null),d:dn(at(il.v,s)||null,at(il.v,p)||null)}]:[{l:'TRS',a:tx(il,s).replace(' %',''),b:tx(il,p).replace(' %',''),d:pts(at(il.t,s),at(il.t,p))}])]}
const mm=Math.max(1,...(x||[0]).slice(0,6),...(y||[0]).slice(0,6)),dd=['lun.','mar.','mer.','jeu.','ven.','sam.'].map((n,i)=>({n,a:x?n0(x[i]):'',ha:x?130*x[i]/mm+'px':'0px',b:'',hb:y?130*y[i]/mm+'px':'0px'}));
const ma=mD(S.k,s,p).sort((q,r)=>q.d-r.d),lo=ma.filter(z=>z.d<0).length,sh=S.all?ma:ma.slice(0,5).filter(z=>z.d<0);
const al=alr(S.k,M&&M[1]),nq=norm(S.q.trim());
const res=nq?[...IL.filter(i=>norm(i.n).includes(nq)).map(i=>({n:i.n,t:'îlot',pick:G({k:i.k,m:null},1)})),...D.m.filter(m=>norm(m[1]).includes(nq)).sort((x,y)=>norm(y[1]).startsWith(nq)-norm(x[1]).startsWith(nq)).slice(0,6).map(m=>({n:m[1],t:nom(m[0]),pick:G({k:m[0],m:m[0]+m[1]},1)}))].slice(0,7):[];
return{logo:LOGO,src:'Données jusqu’à S'+W1+(SL<W1?' (dernière semaine complète : S'+SL+')':'')+', extraites le '+D.extrait,docs:()=>aller('documents',{s,p:S.p,k:S.k,m:S.m,u}),projeter:()=>aller('projection',{s,u,k:S.k}),plus:[{n:'Analyses détaillées',d:'TRS, machines, heures, kg/h, année',go:()=>aller('analyses')},...(D.verrou?[{n:'Se déconnecter',d:'Redemande le mot de passe',go:()=>window.__api.quitter()}]:[])],togP:()=>this.setState({po:!S.po}),po:S.po,keyQ:e=>{if(e.key==='Enter'&&res.length)res[0].pick();if(e.key==='Escape')this.setState({q:''})},us:UN.map(([k,n])=>({n,on:k===u,bg:k===u?'#b84a1f':'transparent',pick:G({u:k})})),q:S.q,typeQ:e=>this.setState({q:e.target.value}),has:!!nq,res,none:!res.length,
s,p,range:rng(s),back:G({s:s-1}),next:G({s:s+1}),noB:s<=W0,noN:s>=W1,setP:e=>this.setState({p:+e.target.value===pa?null:+e.target.value}),pv:String(p),opts:R(W0,W1).filter(q=>q!==s&&at(T.o,q)).reverse().map(q=>({v:String(q),n:'S'+q+(q===pa&&q<s?' (précédente)':'')})),
kp,rgL:t?'Îlots sous 40 % de TRS':'Îlots à regarder',rg:pro.slice(0,pro.length>6?5:6).map(z=>({n:z.i.n+(pro.length>2?'':' '+(t?f(z.v)+' %':sg(z.e)))+(!t&&petit(z.i,s)&&pro.length<4?', petit effectif':''),b:pc(niv(z.i,s,u)),c:!t&&petit(z.i,s)?'transparent':pc(niv(z.i,s,u)),pick:G({k:z.i.k,m:null,all:false,al:false},1)})),rg0:!pro.length||pro.length>6,rgT:pro.length>6?'+ '+(pro.length-5):tv==null?'Pas de calcul possible en S'+s:'Aucun cette semaine',
tri:()=>this.setState({tri:!S.tri}),triL:S.tri?'Tri : à regarder':'Tri : habituel',e1:t?'vs moy.':'S'+s,eh:t?'TRS S'+s:'vs moyenne',e3:t?'garnies/opé':'TRS',note:(t?'Couleur selon le niveau de TRS, objectif 85 %.':'Couleur selon l’écart à la moyenne '+REF+'. Point rouge : TRS sous 40 %. Contour seul : moins de 4 opérateurs.')+' ≈ : TRS estimé, relevé toutes les deux semaines.',list,leg:LG(t).map(([c,n])=>({c,n})),
big,bd:M||v==null||val(il,p,u)==null?'':t?pts(v,val(il,p,u)):sg(dl(v,val(il,p,u))),bp:M?'':fu(val(il,p,u),u),bz:big.length>4?'58px':'76px',h1,why,isM:!!M,isI:!M,ilN:il.n,up:G({m:null}),ct:M?(t?'TRS par semaine':'Garnies par semaine'):cap(t?'TRS par semaine':ul(u)+', par semaine'),av:M?(t&&!ok.length?'NA':f(a)):fu(a,u),wk,ab:88*(a||0)/mx+'%',gp:yr?'2px':'9px',mw:yr?'900px':'640px',yl:A0<=W0||s<A0?'':S.yr?'Depuis S'+A0:'Toute l’année',togY:()=>{this.setState({yr:!S.yr});setTimeout(()=>this.ctr(),60)},
tb,dd,mh:S.all?'Garnies par machine':lo?'Machines en baisse':'Machines',mn:!ma.length?(s<MW0||p<MW0?'Détail depuis S'+MW0:'Pas de détail'):S.all?ma.length+' machines':lo?(lo>5?'5 plus fortes sur '+lo:lo+' en garnies'):'Aucune en baisse',ml:sh.map(z=>({n:z.m[1],i:S.k==='TOUS'?nom(z.m[0]):'',a:z.a,b:z.b,d:dn(z.a,z.b),pick:G({k:S.k==='TOUS'?z.m[0]:S.k,m:z.m[0]+z.m[1]},1)})),mxh:'218px',more:()=>this.setState({all:!S.all}),moreL:!ma.length?'':S.all?'Réduire':'Voir les '+ma.length,
na:al.length,ao:S.al,togA:()=>this.setState({al:!S.al}),aL:al.length?(S.al?'Fermer':'Ouvrir'):'',a0:S.al?'':al.length?al[0].t:'Rien à signaler',als:al.map(z=>({...z,pick:z.m&&D.m.some(m=>m[1]===z.m)?G({k:z.k,m:z.k+z.m},1):G({k:z.k,m:null},1)}))};
}
}
class Projection extends Ecran {
state={k:null,s:SL,u:'g',z:1};
taille(){const w=window.innerWidth,h=window.innerHeight,z=Math.min(w/1920,h/1080);this.setState({z:z>.2?z:1})}
componentDidMount(){this.taille();this.rs=()=>this.taille();window.addEventListener('resize',this.rs)}
componentWillUnmount(){window.removeEventListener('resize',this.rs)}
renderVals(){
const S=this.state,{s,u}=S,t=u==='t',T=IL[0],G=o=>()=>this.setState(o),w0=Math.max(W0,s-7),W=R(w0,Math.max(s,w0+1));
const sc=IL.slice(1).map(i=>({i,e:t?at(i.t,s):dl(val(i,s,u),moy(i,u))})).filter(x=>x.e!=null&&!petit(x.i,s)).sort((a,b)=>a.e-b.e),bad=sc.filter(x=>niv(x.i,s,u)>=(t?3:1)),rel=IL.slice(1).filter(i=>at(i.t,s)!=null).length;
const k=S.k||(sc.length?sc[0].i.k:'ELE'),il=IL.find(i=>i.k===k),p=pv(T,s,'g')||s+1,tv=val(T,s,u);
const rows=IL.slice(1).map(i=>{const vs=W.map(q=>val(i,q,u)),mx=Math.max(.01,...vs.map(v=>v||0)),v=val(i,s,u),c=pc(niv(i,s,u)),ho=(!t&&petit(i,s))||v==null,on=i.k===k;return{n:i.n,on,bg:on&&tv!=null?'#f7f9fa':'transparent',ol:on?'4px solid #14202e':'0 solid transparent',pick:G({k:i.k}),v:v==null?'—':f(v,ud(u)),vz:'46px',d:v==null?(at(i.g,s)&&!at(i.o,s)&&!t?'non saisi':'—'):t?f(v)+' %':sg(dl(v,moy(i,u))),pb:v==null?'transparent':ho?'#b4bfca':c,pc:v==null?'transparent':ho?'#b4bfca':c,w:W.map((q,j)=>({h:vs[j]==null?'3px':Math.max(6,100*vs[j]/mx)+'%',c:q===s?(v==null?'#a9b5c1':'#14202e'):'#9dabb8'}))}});
return{s,w0,rows,z:S.z,hd:'S'+s+' : '+(tv==null?nul(T,s,u).toLowerCase():!bad.length?(t?'aucun îlot sous 40 %':'aucun îlot à regarder'):bad.length>3?bad.length+' îlots sur 9 '+(t?'sous 40 % de TRS':'à regarder'):et(bad.map(x=>x.i.n))+(t?' sous 40 %':' à regarder')),hs:tv==null?(s>SL?'Dernière semaine complète : S'+SL:''):'Atelier : '+(t?tx(T,s)+' de TRS, objectif 85 %'+(rel<9?', '+rel+' îlots relevés sur 9':''):f(tv,ud(u))+' '+ul(u)+', '+sg(dl(tv,moy(T,u)))+' vs moyenne'),
back:G({s:s-1}),next:G({s:s+1}),noB:s<=W0,noN:s>=W1,sw:G({u:t?'g':'t'}),swL:t?'Voir garnies / opé':'Voir le TRS',logo:LOGO,quitter:()=>aller('accueil',{s,u,k:S.k||'TOUS'}),c1:'',c2:t?'TRS':'vs moyenne',vals:!t,ps:t?'36px':'28px',
h2:tv==null?'':il.n+' : '+min1(verdict(il,s,p,u)),why:tv==null?'':pourquoi(il,s,p,u),leg:tv==null?[]:(t?LG(t):[...LG(t),['#b4bfca','moins de 4 opérateurs']]).map(([c,n])=>({c,n:n.split(',')[0]}))};
}
}
