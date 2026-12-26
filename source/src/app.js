{
// ---- where Zephras Isle sits on the world map ----
// Blizzard gives it no world-map position (it floats in Skywall), so it's placed here by hand: the center of the
// island in world-map units (the map is 3006 x 2004) and a size factor (1 = true scale, same yards as the continents).
// Move it by changing these numbers; the art, towns, docks, skyship paths and label all follow.
const ISLE_AT={x:1410,y:480,scale:1};
(()=>{const L=G.isleLocal;if(!L)return;const YD=0.06727*ISLE_AT.scale,sx=L.ydPerPx[0]*YD,sy=L.ydPerPx[1]*YD;
  const W=L.size[0]*sx,H=L.size[1]*sy,x0=ISLE_AT.x-W/2,y0=ISLE_AT.y-H/2;
  const P=([px,py])=>[+(x0+(px-L.crop[0])*sx).toFixed(1),+(y0+(py-L.crop[1])*sy).toFixed(1)];
  G.isle=[x0,y0,W,H];
  // its own minimap tiles (source/data-tools/zephras-minimap.py) are listed in the same zone-map pixels and move with it
  G.isleMini=(G.isleMini||[]).map(([f,px,py,w,h])=>[f,...P([px,py]),+(w*sx).toFixed(3),+(h*sy).toFixed(3)]);
  for(const n of G.nodes){const p=L.nodes[n[0]];if(p){const q=P(p);n[4]=q[0];n[5]=q[1]}}
  for(const r in L.sails){const pcs=G.sails[r];if(pcs)pcs[pcs.length-1]=L.sails[r].map(P)}
  G.skydocks=(G.skydocks||[]).concat(L.docks.map(([p,r])=>["b",...P(p),[r]]));
  for(const z of G.zones)if(z[0]=="Zephras Isle"){z[2]=x0;z[3]=y0;z[4]=W;z[5]=H}})();
const MW=G.W,MH=G.H;const slug=n=>n.toLowerCase().replace(/[^a-z]+/g,"-");
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/'/g,"&#39;").replace(/"/g,"&quot;");
// nodes: [id, name, zone, factions, x, y, new, druid]; id>0 flight master, -1..-99 dock, <=-100 inn town / city
const N={};for(const [id,name,zone,f,x,y,nw,dr] of G.nodes)N[id]={id,name,zone,f:new Set(f.split("")),x,y,isNew:nw,druid:dr,fp:id>0,dock:id<0&&id>-100,town:id<=-100};
// dungeon and raid entrances (positions from the OpenMap addon's Places.lua, MIT; converted with UiMapAssignment)
// [id, name, zone, raid, minLevel, maxLevel, x, y, newInForever]
const INST=[[-201,"Shadowfang Keep","Silverpine Forest",0,20,30,2087.2,681.1],[-202,"The Stockade","Stormwind City",0,24,32,2135.9,1254.9],[-203,"The Deadmines","Westfall",0,17,26,2079.8,1419.4],
 [-204,"Wailing Caverns","The Barrens",0,15,24,732.3,1043.4],[-205,"Razorfen Kraul","The Barrens",0,29,38,695.5,1291.8],[-206,"Blackfathom Deeps","Ashenvale",0,24,32,534.2,708.4],
 [-207,"Uldaman","Badlands",0,41,51,2391.7,1073.1],[-208,"Gnomeregan","Dun Morogh",0,29,38,2130.3,1012.8],[-209,"Sunken Temple","Swamp of Sorrows",0,50,60,2461.7,1349.6],
 [-210,"Razorfen Downs","The Barrens",0,37,46,754.2,1305.4],[-211,"Scarlet Monastery","Tirisfal Glades",0,30,46,2247.5,471],[-212,"Zul'Farrak","Tanaris",0,44,54,778,1447.9],
 [-213,"Lower Blackrock Spire","Blackrock Mountain",0,55,60,2275.9,1171.5],[-214,"Upper Blackrock Spire","Blackrock Mountain",0,59,60,2275.9,1171.5],[-217,"Blackrock Depths","Blackrock Mountain",0,52,60,2255.4,1148.3],
 [-219,"Scholomance","Western Plaguelands",0,58,60,2364.6,579.8],[-221,"Stratholme","Eastern Plaguelands",0,58,60,2420.2,437.4],[-222,"Maraudon","Desolace",0,46,55,388.4,1089],
 [-223,"Ragefire Chasm","Orgrimmar",0,13,18,880.6,871.4],[-224,"Dire Maul","Feralas",0,54,60,508.6,1254.8],
 [-227,"City of Dalaran","Alterac Mountains",0,28,35,2156.2,639.1,1],[-228,"The Drowned City","Stranglethorn Vale",0,35,42,2135,1496.3,1],[-229,"Blackmaw Hold","Azshara",0,55,60,934.9,710.4,1],
 [-230,"Alcaz Prison","Dustwallow Marsh",0,48,55,914.4,1162.3,1],[-231,"Excavation Site: Wetlands","Wetlands",0,26,33,2352.1,914.2,1],[-232,"Ruins of Lordaeron","Tirisfal Glades",0,15,22,2181,544.1,1],
 [-233,"Shaper's Terrace","Un'Goro Crater",0,58,60,667.8,1402.8,1],[-234,"Krol'dok Stronghold","Riverglades",0,40,47,2442.5,1181.6,1],[-235,"The Hall of Thanes","Ironforge",0,13,20,2255.7,989.8,1],
 [-236,"Hyjal Summit","Mount Hyjal",1,60,60,855.1,621.5,1],[-237,"The Barrow Deeps","Mount Hyjal",1,60,60,806.5,667.7,1],[-238,"The Barrow Deeps","Winterspring",1,60,60,842.3,571.1,1],
 [-215,"Molten Core","Blackrock Mountain",1,60,60,2275.9,1171.5],[-216,"Blackwing Lair","Blackrock Mountain",1,60,60,2275.9,1171.5],[-218,"Onyxia's Lair","Dustwallow Marsh",1,60,60,835.7,1311.5],
 [-220,"Zul'Gurub","Stranglethorn Vale",1,60,60,2275.3,1467],[-225,"Ruins of Ahn'Qiraj","Silithus",1,60,60,482.1,1536.6],[-226,"Temple of Ahn'Qiraj","Silithus",1,60,60,482.1,1536.6]];
for(const [id,name,zone,raid,a,b,x,y,nw] of INST)N[id]={id,name,zone,f:new Set(["A","H"]),x,y,isNew:nw?1:0,druid:0,fp:false,dock:false,town:false,inst:true,raid:!!raid,lv:a==b?`${a}`:`${a}–${b}`};
const INSTAT={};for(const o of Object.values(N))if(o.inst)(INSTAT[o.x+","+o.y]=INSTAT[o.x+","+o.y]||[]).push(o.id);
// level ranges are the game's own Group Finder levels (OpenMap Places.lua, build 1.60.1.70888); one range per spot
const INSTLV={},LV_FILL="#ffd96a";for(const [at,ids] of Object.entries(INSTAT)){const r=INST.filter(i=>ids.includes(i[0])),a=Math.min(...r.map(i=>i[4])),b=Math.max(...r.map(i=>i[5]));INSTLV[at]=a==b?`${a}`:`${a}–${b}`}
// boat docks and zeppelin towers (positions from the OpenMap addon's Places.lua); [kind b|z, x, y, routes]
const DOCKS=[["b", 841.6, 1060.4, ["Booty Bay - Ratchet"]], ["b", 2153.7, 1625.8, ["Booty Bay - Ratchet"]], ["z", 2177.3, 1503.8, ["Grom'gol - Orgrimmar", "Orgrimmar Zepplins"]], ["z", 894.5, 901.9, ["Grom'gol - Orgrimmar", "Orgrimmar Zepplins"]], ["b", 2232.3, 928.2, ["Menethil Ships", "Menethil - Southshore - Auberdine"]], ["b", 901.9, 1262.1, ["Menethil Ships"]], ["b", 515.8, 421.5, ["Rut'theran - Auberdine"]], ["b", 533.4, 551.3, ["Rut'theran - Auberdine", "Menethil - Southshore - Auberdine", "Stormwind - Auberdine"]], ["z", 2177.1, 526.8, ["Orgrimmar Zepplins"]], ["b", 364.2, 1274.2, ["Feathermoon - Feralas"]], ["b", 420.6, 1284.3, ["Feathermoon - Feralas"]], ["b", 2230.2, 739.7, ["Menethil - Southshore - Auberdine"]], ["b", 915.9, 1457.5, ["Steamwheedle Port - Powderfuse Port"]], ["b", 2583.1, 1219.2, ["Steamwheedle Port - Powderfuse Port"]], ["b", 2102.5, 1247.6, ["Stormwind - Auberdine"]]];
DOCKS.push(...(G.skydocks||[]));
// one dock icon per boat or zeppelin, not per town: Auberdine has three piers (Rut'theran, Stormwind, and the
// Menethil-Southshore loop), Menethil two (Theramore and the loop), and each zeppelin tower one platform per
// destination. Each is placed at that route's own pier, taken from where its path starts or ends
// where the map shows water (one pixel a map unit, from the map's own tiles), so boat icons never sit on land
let WATER=null;{const im=new Image();im.onload=()=>{const c=document.createElement("canvas");c.width=im.width;c.height=im.height;const x=c.getContext("2d");x.drawImage(im,0,0);
  const d=x.getImageData(0,0,im.width,im.height).data,w=new Uint8Array(im.width*im.height);for(let i=0;i<w.length;i++)w[i]=d[i*4]>127?1:0;WATER={w,W:im.width,H:im.height};if(typeof draw=="function")draw()};
  im.src="data:image/png;base64,"+G.water}
const wetAt=(x,y)=>{if(!WATER)return 1;const i=Math.floor(x),j=Math.floor(y);return i<0||j<0||i>=WATER.W||j>=WATER.H?1:WATER.w[j*WATER.W+i]};
// the share of a circle of radius r round x, y that is water
const wet=(x,y,r)=>{let n=wetAt(x,y);for(let a=0;a<12;a++){const an=a*Math.PI/6;n+=wetAt(x+Math.cos(an)*r,y+Math.sin(an)*r)+wetAt(x+Math.cos(an)*r*.5,y+Math.sin(an)*r*.5)}return n/25};
const PIERS=[];
for(const [kd,x,y,rs] of DOCKS){const groups=new Map();
  for(const t of G.trans){if(!rs.includes(t[1])||!t[5]||!t[5].length)continue;const ends=[[t[5][0],t[3]],[t[5][t[5].length-1],t[4]]];
    for(const [p,node] of ends){if(Math.hypot(p[0]-x,p[1]-y)>40)continue;
      const key=t[1]=="Menethil - Southshore - Auberdine"?t[1]:t[1]+":"+[t[3],t[4]].sort().join(">");const g=groups.get(key)||{route:t[1],pts:[],pairs:[],town:node};
      g.pts.push(p);if(!g.pairs.some(q=>q[0]==t[3]&&q[1]==t[4]))g.pairs.push([t[3],t[4]]);groups.set(key,g)}}
  if(!groups.size){PIERS.push({kd,x,y,route:rs[0],pairs:null,town:null,rs});continue}
  for(const g of groups.values())PIERS.push({kd,x:g.pts.reduce((a,p)=>a+p[0],0)/g.pts.length,y:g.pts.reduce((a,p)=>a+p[1],0)/g.pts.length,route:g.route,pairs:g.pairs,town:g.town,rs:[g.route]})}
const NEUT=(()=>{const m={};for(const o of Object.values(N))for(const f of o.f)(m[o.name]=m[o.name]||new Set).add(f);return new Set(Object.keys(m).filter(k=>m[k].size>1))})();
const facOf=o=>o.f.size>1||NEUT.has(o.name)?"B":[...o.f][0],FACN={A:"Alliance",H:"Horde",B:"Both factions"};
// Forever adds Teleport: Dalaran for mages at 50 (spell 1297659). The client files don't hold its landing point,
// so it lands at the Dalaran entrance above Hillsbrad.
// capital cities' flight paths (Rut'theran Village is Darnassus's): almost every character has them, so no backup route goes around them
const CAPITAL=new Set([2,6,27,11,22,23]);
const DALARAN=-227,GNOMER=-208,TRANSPONDER="Gnomeregan Teleporter";
const MAGE={A:{20:"Stormwind, Ironforge",30:"Darnassus"},H:{20:"Orgrimmar, Undercity",30:"Thunder Bluff"}};
function mageHint(){const m=ch.mage,t=MAGE[fac],h=$("mageHint");if(!m){h.hidden=true;return}
  const tele=[t[20],m>=30?t[30]:null,m>=50?"Dalaran":null].filter(Boolean).join(", ");
  h.innerHTML=`Teleports: ${tele}.`+(m>=40?` Portals${m>=50?"":` to ${t[20]}`} are for your party and don't change your own route.`:"")+(m<50?` Dalaran opens at 50.`:"");h.hidden=false}
const catOf=o=>o.inst?(o.raid?"R":"Dg"):o.druid?"Dr":facOf(o);
const CATN={A:"Alliance",H:"Horde",B:"Both",Dr:"Druid",Dg:"Dungeons",R:"Raids"},CATO={A:0,H:0,B:1,Dr:2,Dg:3,R:4};
const EDG=G.edges.filter(e=>N[e[0]]&&N[e[1]]);
const SPEED=30;const secs=e=>e[3]/SPEED;
const EDGE=new Map();for(const e of G.edges)EDGE.set(e[0]+">"+e[1],e);
const FLC={};
// ex: flight points the character hasn't learned. The game won't fly through them, or to them
function flights(ex){const key=fac+(ch.druid?"d":"")+(ex&&ex.size?":"+[...ex].sort().join(","):"");if(FLC[key])return FLC[key];const out=[];
  const ids=Object.values(N).filter(o=>o.fp&&fly(o.id)&&!(ex&&ex.has(o.id))).map(o=>o.id),ok=new Set(ids);
  for(const a of ids){
    // shortest chains from a, by flight-path length (yards), over the faction's flight points
    const D={[a]:0},P={},done=new Set();
    for(;;){let u=null;for(const k in D)if(!done.has(+k)&&(u==null||D[k]<D[u]))u=+k;if(u==null)break;done.add(u);
      for(const e of G.edges)if(e[0]==u&&ok.has(e[1])){const nd=D[u]+e[3];if(D[e[1]]==null||nd<D[e[1]]){D[e[1]]=nd;P[e[1]]=u}}}
    for(const b of ids){if(a==b||D[b]==null)continue;let via=[];
      if(!EDGE.has(a+">"+b)){let c=P[b];while(c!=a){via.unshift(c);c=P[c]}}
      const seq=[a,...via,b];let t=0,cost=0;for(let i=0;i+1<seq.length;i++){const e=EDGE.get(seq[i]+">"+seq[i+1]);t+=secs(e);cost+=e[2]}
      out.push({a,b,t,cost,via})}}
  return FLC[key]=out}
const flightPts=l=>{const seq=[l.a,...(l.via||[]),l.b];const p=[];for(let i=0;i+1<seq.length;i++){const e=EDGE.get(seq[i]+">"+seq[i+1]);if(e)p.push(...e[4])}return p};
const fmtT=t=>fmtTot(t);
// one way of writing times everywhere: "45 sec", "2 min 27 sec", and whole minutes from 10 min up
// times in whole minutes, like the game's own estimates; under a minute reads "<1 min"
const fmtTot=t=>t<30?"<1 min":`${Math.round(t/60)} min`;
// costs with the game's own coin icons (coin-gold/silver/copper-20x20); alt text keeps "1g 2s 3c" when copied
const COIN={g:["gold","g"],s:["silver","s"],c:["copper","c"]};
const coin=(n,k)=>`<span class="coin">${n}<img src="icons/coin-${COIN[k][0]}.png" alt="${COIN[k][1]}" title="${COIN[k][0]}"></span>`;
const money=c=>{const g=Math.floor(c/10000),s=Math.floor(c%10000/100),cp=c%100;return `<span class="money">${[g?coin(g,"g"):"",s?coin(s,"s"):"",cp||(!g&&!s)?coin(cp,"c"):""].filter(Boolean).join("")}</span>`};
const NEWR=new Set(["Menethil - Southshore - Auberdine","Steamwheedle Port - Powderfuse Port","Stormwind - Auberdine","Dalaran - Zephras Isle","Mulgore - Zephras Isle","Alterac Mountains - Zephras Isle","Mulgore - Zephras Isle"]);
const TR=G.trans.filter(t=>t[3]!=null&&t[4]!=null&&N[t[3]]&&N[t[4]]).map(t=>t.slice(0,5));TR.push(["Tram","Deeprun Tram","A",2,6],["Tram","Deeprun Tram","A",6,2]);
const LOOP="Menethil - Southshore - Auberdine";
let YPU=15;{const r=[];for(const e of G.edges){const p=e[4];let L=0;for(let k=2;k<p.length;k+=2)L+=Math.hypot(p[k]-p[k-2],p[k+1]-p[k-1]);if(L>20)r.push(e[3]/L)}r.sort((a,b)=>a-b);if(r.length)YPU=r[r.length>>1]}
const dist=(a,b)=>Math.hypot(N[a].x-N[b].x,N[a].y-N[b].y);
// "Run to" legs follow the roads, traced over the game's own minimap (source/data-tools/roads.py): from the start to the
// nearest road, along the roads, and off the road at the nearest point to the end. Run time is that length at 9 yd/s.
// Runs always keep to the roads, however far round they go. Places no road joins can only be run between when they're close.
const RUN_OFFROAD=25,RUN_ACCESS=40,RUN_MAX=15;
const RD=(()=>{const p=(G.roads||{p:[]}).p,e=(G.roads||{e:[]}).e,n=p.length/2,adj=Array.from({length:n},()=>[]);
  for(let i=0;i<e.length;i+=2){const a=e[i],b=e[i+1],w=Math.hypot(p[2*a]-p[2*b],p[2*a+1]-p[2*b+1]);adj[a].push(b,w);adj[b].push(a,w)}
  // the points on the roads near (x,y), one per stretch, nearest first: [distance, edge start, edge end, x, y].
  // Every stretch within 20 units of the nearest is tried, so a town between two roads leaves by the one that leads the right way
  const near=(x,y)=>{const c=[];for(let i=0;i<e.length;i+=2){const a=e[i],b=e[i+1],ax=p[2*a],ay=p[2*a+1],dx=p[2*b]-ax,dy=p[2*b+1]-ay,L=dx*dx+dy*dy||1;
    const t=Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/L)),qx=ax+t*dx,qy=ay+t*dy;c.push([Math.hypot(x-qx,y-qy),a,b,qx,qy])}
    c.sort((u,v)=>u[0]-v[0]);return c.filter(q=>q[0]<=c[0][0]+20).slice(0,8)};
  // leaving the road costs OFF times its length when choosing the way, so a run follows a road (or a traced way in) as
  // far as it goes rather than cutting across to another road nearby; the time is still the true length
  const OFF=4,plen=q=>{let L=0;for(let i=1;i<q.length;i++)L+=Math.hypot(q[i][0]-q[i-1][0],q[i][1]-q[i-1][1]);return L};
  // where two traced roads meet a little off each other, the way can run a few units past the junction and straight
  // back (a V); cut those corners (a turn sharper than 70 degrees with an arm under 4 units)
  const trim=q=>{for(let k=0;k<4;k++){let cut=false;for(let i=2;i<q.length-2;i++){const a=q[i-1],b=q[i],c=q[i+1],ux=a[0]-b[0],uy=a[1]-b[1],vx=c[0]-b[0],vy=c[1]-b[1],lu=Math.hypot(ux,uy),lv=Math.hypot(vx,vy);
      if(lu&&lv&&Math.min(lu,lv)<4&&(ux*vx+uy*vy)/(lu*lv)>0.342){q.splice(i,1);i--;cut=true}}if(!cut)break}return q};
  const cache=new Map();
  const path=(A,B)=>{const SS=near(A.x,A.y),TT=near(B.x,B.y);if(!SS.length||!TT.length)return null;
    const P=(i,j)=>Math.hypot(p[2*i]-j[3],p[2*i+1]-j[4]);let best=Infinity,res=null;
    // both ends on the same stretch of road
    for(const S of SS)for(const T of TT)if((S[1]==T[1]&&S[2]==T[2])||(S[1]==T[2]&&S[2]==T[1])){const L=OFF*S[0]+Math.hypot(S[3]-T[3],S[4]-T[4])+OFF*T[0];
      if(L<best){best=L;res={pts:[[A.x,A.y],[S[3],S[4]],[T[3],T[4]],[B.x,B.y]],len:L}}}
    const d=new Float64Array(n).fill(Infinity),prev=new Int32Array(n).fill(-1),from=new Map(),h=[];
    const push=(v,k)=>{h.push([k,v]);let i=h.length-1;while(i){const q=(i-1)>>1;if(h[q][0]<=h[i][0])break;[h[q],h[i]]=[h[i],h[q]];i=q}};
    const pop=()=>{const top=h[0],last=h.pop();if(h.length){h[0]=last;let i=0;for(;;){const l=2*i+1,r=l+1;let m=i;if(l<h.length&&h[l][0]<h[m][0])m=l;if(r<h.length&&h[r][0]<h[m][0])m=r;if(m==i)break;[h[m],h[i]]=[h[i],h[m]];i=m}}return top};
    for(const S of SS)for(const v of [S[1],S[2]]){const k=OFF*S[0]+P(v,S);if(k<d[v]){d[v]=k;from.set(v,S);push(v,k)}}
    const goal=new Map();for(const T of TT)for(const v of [T[1],T[2]]){const k=P(v,T)+OFF*T[0];if(!goal.has(v)||k<goal.get(v)[0])goal.set(v,[k,T])}
    let end=-1;
    while(h.length){const [k,u]=pop();if(k>d[u])continue;if(k>=best)break;if(goal.has(u)&&k+goal.get(u)[0]<best){best=k+goal.get(u)[0];end=u}
      const a=adj[u];for(let i=0;i<a.length;i+=2){const v=a[i],nk=k+a[i+1];if(nk<d[v]){d[v]=nk;prev[v]=u;push(v,nk)}}}
    if(end<0)return res&&{pts:res.pts,len:plen(res.pts)};const ids=[];let u=end;for(;prev[u]>=0;u=prev[u])ids.unshift(u);ids.unshift(u);
    const S=from.get(u),T=goal.get(end)[1];
    const pts=trim([[A.x,A.y],[S[3],S[4]],...ids.map(i=>[p[2*i],p[2*i+1]]),[T[3],T[4]],[B.x,B.y]]);return {pts,len:plen(pts)}};
  return (a,b)=>{const k=a+">"+b;if(cache.has(k))return cache.get(k);const A=N[a],B=N[b],s=Math.hypot(A.x-B.x,A.y-B.y);
    // no road joins them: a short hop is a straight line; a longer one (across the sea, between road networks that
    // never meet) can't be run at all
    // (and a place whose nearest road is further than RUN_ACCESS can't be run to or from by road: it's across water or
    // cliffs; the ways in that leave the road are traced as roads too. Places with no road for 150 units round, where
    // the game has no minimap, are run between in a straight line)
    let r=s<6?null:path(A,B);
    if(r){const p=r.pts,n=p.length,a0=Math.hypot(p[1][0]-p[0][0],p[1][1]-p[0][1]),a1=Math.hypot(p[n-1][0]-p[n-2][0],p[n-1][1]-p[n-2][1]);
      if(a0>150&&a1>150)r={pts:[[A.x,A.y],[B.x,B.y]],len:s};else if(Math.max(a0,a1)>RUN_ACCESS)r={pts:r.pts,len:Infinity}}
    r=r?{...r,road:r.len<Infinity&&r.pts.length>2}:{pts:[[A.x,A.y],[B.x,B.y]],len:s<RUN_OFFROAD?s:Infinity,road:s<6};
    // a run of more than RUN_MAX minutes is never offered: anyone would fly, ride or take a boat instead
    if(r.len*YPU/9>RUN_MAX*60)r={...r,len:Infinity};
    cache.set(k,r);cache.set(b+">"+a,{...r,pts:[...r.pts].reverse()});return r}})();
const runT=(a,b)=>RD(a,b).len*YPU/9;
// choosing which nearby place to run from or to: by the real run (along the roads where they join)
const runC=runT;
// the k places (of list) nearest to id: the 5 nearest in a straight line, best by run first
const near2=(id,list,k=2)=>list.filter(h=>h.id!=id).map(h=>[h,dist(id,h.id)]).sort((a,b)=>a[1]-b[1]).slice(0,5).map(x=>x[0]).filter(h=>runC(id,h.id)<Infinity).sort((a,b)=>runC(id,a.id)-runC(id,b.id)).slice(0,k);
const uniq=new Map();for(const [a,b] of EDG){const k=a<b?a+"~"+b:b+"~"+a;if(!uniq.has(k))uniq.set(k,[Math.min(a,b),Math.max(a,b)])}
const lines=[...uniq.values()];
const findNode=(name,f)=>Object.values(N).find(o=>o.name==name&&o.f.has(f)&&!o.druid);

// ---- state (remembered in this browser) ----
let fac="A",ch={hearth:{A:null,H:null},mage:0,druid:false,gadget:false,ever:false,gnome:false};
try{fac=localStorage.getItem("fmf-fac")||"A";const c=JSON.parse(localStorage.getItem("fmf-char")||"null");if(c)ch={...ch,...c,hearth:{...ch.hearth,...(c.hearth||{})}}}catch(e){}
const save=()=>{try{localStorage.setItem("fmf-fac",fac);localStorage.setItem("fmf-char",JSON.stringify(ch))}catch(e){}};
let from=null,to=null,routes=[],ri=0,popId=null,tipKey=null,tipRaf=0;
let vias=[];/* stops on the way, in order (null: a stop row not filled in yet) */
// flight points the player said they don't have, for this trip only ("Not learned?" in the directions).
// They're cleared when the trip changes. You still learn a flight point by talking to its flight master, so the place
// you start from always counts as learned, and a destination you don't have is reached on foot from a nearby one
let avoid=new Set(),avoidKey="",nlOpen=false;/* nlOpen: the "Not learned?" links are showing */
// items with a cooldown the player says they can't use right now ("On cooldown?" on the step), also for this trip only
const COOL=["Hearthstone","Ultrasafe Transporter: Gadgetzan","Dimensional Ripper - Everlook"];let cool=new Set();
const tripKey=()=>[from,to,...vias].filter(v=>v!=null).sort((a,b)=>a-b).join(",");
const noFrom=s=>{if(!s||!s.size)return null;const r=new Set(s);r.delete(from);return r.size?r:null};
// Nighthaven's flight master is druid-only, but anyone can go there: it is shown and routed to (on foot from Moonglade) when picked
const vis=id=>{const o=N[id];return !!o&&o.f.has(fac)&&(!o.druid||ch.druid||o.id==from||o.id==to)};
const fly=id=>vis(id)&&(!N[id].druid||ch.druid);
const tUse=t=>t[2].includes(fac);

// ---- icons ----
// each icon's viewBox is shifted so the drawing sits dead center (measured with getBBox), so it centers in the step chips
const IC={
 fly:'<svg viewBox="-0.15 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21.5 12c0-.8-.7-1.5-1.5-1.5h-5.2L10 3H8l2.6 7.5H5.4L3.8 8.5H2.2l1 3.5-1 3.5h1.6l1.6-2h5.2L8 21h2l4.8-7.5H20c.8 0 1.5-.7 1.5-1.5z"/></svg>',
 Boat:'<svg viewBox="-1 0.49 24 24" fill="currentColor" aria-hidden="true"><path d="M11 2h2v3l5 2-5 2v4h7l-3 5H7l-4-5h8V2zM2 20c2 1.3 4 1.3 6 0 2 1.3 4 1.3 6 0 2 1.3 4 1.3 6 0v2c-2 1.3-4 1.3-6 0-2 1.3-4 1.3-6 0-2 1.3-4 1.3-6 0z"/></svg>',
 Zeppelin:'<svg viewBox="0 -1 24 24" fill="currentColor" aria-hidden="true"><ellipse cx="12" cy="9" rx="10" ry="5"/><path d="M8 15h8l-1 3H9z"/></svg>',
 Tram:'<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 3h12a2 2 0 012 2v10a3 3 0 01-3 3l2 3h-2.5l-2-3h-5l-2 3H5l2-3a3 3 0 01-3-3V5a2 2 0 012-2zm0 3v5h12V6zm2 8a1 1 0 100 2 1 1 0 000-2zm8 0a1 1 0 100 2 1 1 0 000-2z"/></svg>',
 walk:'<svg viewBox="0 0.25 24 24" fill="currentColor" aria-hidden="true"><circle cx="13" cy="4" r="2"/><path d="M10 8l3-1 3 3 3 1-.5 2-4-1-1.5-1.5-1 4 3 3v5h-2v-4l-3-2.5-1.5 6.5H6l2.3-10.5L7 11v3H5V10z"/></svg>',
 tele:'<svg viewBox="0.35 -1 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2l1.8 5.2L19 9l-5.2 1.8L12 16l-1.8-5.2L5 9l5.2-1.8zM19 14l.9 2.1L22 17l-2.1.9L19 20l-.9-2.1L16 17l2.1-.9zM5 15l.7 1.6L7.3 17l-1.6.7L5 19.3l-.7-1.6L2.7 17l1.6-.4z"/></svg>',
 hearth:'<img class="hsi" src="icons/hearthstone.png" alt="" width="20" height="20">'};/* the game's own hearthstone icon (INV_Misc_Rune_01) */
// a leg's kind for its colored chip in the steps: fly, boat, zeppelin, tram, walk (runs and portals), tele, hearth
const kindOf=l=>l.kind=="ride"?(IC[l.label]?l.label:"Boat").toLowerCase():l.kind=="tele"?(l.label=="Hearthstone"?"hearth":"tele"):l.kind;
const icon=l=>l.kind=="fly"?IC.fly:l.kind=="ride"?IC[l.label]||IC.Boat:l.kind=="walk"?IC.walk:l.label=="Hearthstone"?IC.hearth:IC.tele;

// ---- map drawing ----
const CAVE_BIG=100;  // map units squared: a cave lying over more ground than this is "big" (see the caves in draw())
const svg=$("map");const home={x:0,y:0,w:MW,h:MH};let vb={...home};
// the view stays on the parchment: dragging or zooming stops at its edges (if the view is ever wider or taller
// than the sheet, it's centered on it instead). Set KEEP_ON_MAP to false to allow dragging off the edge again
const KEEP_ON_MAP=true;
// keep one axis on the parchment: inside it while zoomed in; while zoomed out past it (tall phone screens), the parchment
// stays wholly in view but can sit anywhere, so a route can be framed above the bottom sheet
// pad: how much of the view the panel covers on the left, so the sheet's left edge can be pulled clear of it
const keepOn=(v,size,M,pad=0)=>size>=M?Math.min(0,Math.max(Math.min(M-size,-pad),v)):Math.max(-pad,Math.min(M-size,v));
const PANEL=392;  // the open panel's right edge on bigger screens: 12 in from the left, 380 wide (shell.html)
const panelPad=()=>innerWidth>700?PANEL*vb.w/innerWidth:0;
// on phones the bottom sheet covers the lower part of the map, so only the part above it has to stay on the parchment
let shownFrac=()=>1;
const clampVB=()=>{if(KEEP_ON_MAP){const f=shownFrac();vb.x=keepOn(vb.x,vb.w,MW,panelPad());vb.y=keepOn(vb.y,vb.h*f,MH)}};
// phones draw the map past the screen's edges (OX, OY pixels each side), so a one-finger drag slides over map that's
// already drawn instead of waiting for a redraw. vb is always the part on screen; the svg's own viewBox is widened
let OX=0,OY=0;
const screenBox=()=>{const r=svg.getBoundingClientRect();return{left:r.left+OX,top:r.top+OY,width:r.width-2*OX,height:r.height-2*OY}};
const fitBox=(v,r)=>{const k=Math.max(v.w/r.width,v.h/r.height);return{k,x:v.x-(r.width*k-v.w)/2,y:v.y-(r.height*k-v.h)/2}};
const applyVB=r=>{const b=fitBox(vb,r);svg.setAttribute("viewBox",`${b.x-OX*b.k} ${b.y-OY*b.k} ${(r.width+2*OX)*b.k} ${(r.height+2*OY)*b.k}`)};
const setVB=()=>{clampVB();applyVB(mapBox());artMove()};
// while a finger or wheel is moving the map, the drawn map is just slid and scaled as a picture (cheap for the phone's
// graphics chip); the real view is set and redrawn once the gesture ends
let live=null;
const mapBox=()=>live?live.r:screenBox();
let redrawT=0;
const liveStart=()=>{hideTip();clearTimeout(redrawT);if(!live){const r=screenBox();live={vb:{...vb},r,k0:fitBox(vb,r).k};svg.classList.add("moving")}};
const liveShow=()=>{if(live&&!live.raf)live.raf=requestAnimationFrame(liveFrame)};/* at most once a frame (two fingers send two moves) */
const liveFrame=()=>{if(!live)return;live.raf=0;clampVB();const r=live.r,a=fitBox(live.vb,r),b=fitBox(vb,r);
  // the svg's corner sits OX, OY off screen; S and (tx,ty) move what was drawn to where the new view wants it
  const S=a.k/b.k,tx=OX+(a.x-b.x)/b.k-OX*S,ty=OY+(a.y-b.y)/b.k-OY*S;
  // what was drawn when the gesture began covers the screen plus the margins. Only once a blank edge would show
  // (dragged past the margin, or zoomed out) is the real view set (no full redraw), at most a few times a second
  const gap=Math.max((tx-OX)/r.width,(ty-OY)/r.height,(r.width+OX-tx-(r.width+2*OX)*S)/r.width,(r.height+OY-ty-(r.height+2*OY)*S)/r.height);
  const now=performance.now();artMove();
  // while zooming out, only the base map is added for the edges coming into view: the finer tiles of every zoom passed
  // through on the way out (well over a hundred) would each be fetched, decoded and faded in, only to be dropped
  // when the gesture ends. The finer tiles already on screen stay, and the right ones for where the zoom stops load then
  if(now-(live.ta||0)>150){live.ta=now;const k=fitBox(vb,r).k;let A=artList(vb,k);if(k>live.k0*1.02)A=A.filter(a=>!a.sh&&ART_COARSE.test(a.src));artSync(A,true)}
  if(gap>.04&&now-(live.t||0)>200){
    live.t=now;live.vb={...vb};applyVB(r);svg.style.transform="";return}
  svg.style.transform=`translate3d(${tx}px,${ty}px,0) scale3d(${S},${S},1)`};/* 3D: kept on the graphics chip as one picture */
// the full redraw (labels, detailed tiles) waits a moment, so a quick run of drags and pinches doesn't stall between them
// (the view itself is set at once, so the map is in the right place meanwhile)
const liveEnd=()=>{if(!live)return;cancelAnimationFrame(live.raf);live=null;svg.style.transform="";svg.classList.remove("moving");setVB();placePop();
  clearTimeout(redrawT);redrawT=setTimeout(()=>{draw();placePop()},phone.matches?350:140)};/* phones: pinches come in quick runs */
// the route's marching dashes move this many screen pixels a second at every zoom level (the dash pattern is in map units, so its length is scaled by k)
const DASH_PX_S=16;
// the route line as a smooth curve through every point (centripetal Catmull-Rom, the kind of spline the game flies
// its flight paths on), so it bends instead of kinking. It passes through each point, and on a tight bend a piece of
// curve is flattened until it stays within SMOOTH_DEV map units of the straight lines, so a run keeps to its road
const SMOOTH_DEV=0.6;
function smoothD(P){const f=v=>v.toFixed(1);if(P.length<3)return "M"+P.map(q=>f(q[0])+","+f(q[1])).join("L");
  const near=(x,y,a,b)=>{const vx=b[0]-a[0],vy=b[1]-a[1],L=vx*vx+vy*vy||1,t=Math.max(0,Math.min(1,((x-a[0])*vx+(y-a[1])*vy)/L));return Math.hypot(x-a[0]-t*vx,y-a[1]-t*vy)};
  const tan=(a,b,c)=>{// the curve's direction at b, scaled for the piece from b to c (centripetal knots)
    const d1=Math.sqrt(Math.hypot(b[0]-a[0],b[1]-a[1]))||1e-6,d2=Math.sqrt(Math.hypot(c[0]-b[0],c[1]-b[1]))||1e-6;
    return [0,1].map(j=>((b[j]-a[j])/d1-(c[j]-a[j])/(d1+d2)+(c[j]-b[j])/d2)*d2/3)};
  let d=`M${f(P[0][0])},${f(P[0][1])}`;
  for(let i=0;i+1<P.length;i++){const p0=P[i-1],p1=P[i],p2=P[i+1],p3=P[i+2];
    const t1=p0?tan(p0,p1,p2):[0,0],t2=p3?tan(p3,p2,p1):[0,0];// t2 runs backwards from p2
    const segs=[[p0||p1,p1],[p1,p2],[p2,p3||p2]];
    for(const s of [1,.5,.25,0]){const c1=[p1[0]+t1[0]*s,p1[1]+t1[1]*s],c2=[p2[0]+t2[0]*s,p2[1]+t2[1]*s];let ok=true;
      for(let u=1;u<16&&ok;u++){const t=u/16,m=1-t,x=m*m*m*p1[0]+3*m*m*t*c1[0]+3*m*t*t*c2[0]+t*t*t*p2[0],y=m*m*m*p1[1]+3*m*m*t*c1[1]+3*m*t*t*c2[1]+t*t*t*p2[1];
        if(Math.min(...segs.map(([a,b])=>near(x,y,a,b)))>SMOOTH_DEV)ok=false}
      if(ok||!s){d+=s?`C${f(c1[0])},${f(c1[1])} ${f(c2[0])},${f(c2[1])} ${f(p2[0])},${f(p2[1])}`:`L${f(p2[0])},${f(p2[1])}`;break}}}
  return d}
const ptPairs=p=>{const o=[];for(let k=0;k+1<p.length;k+=2)o.push([p[k],p[k+1]]);return o};
const sailPts=route=>{const out=[];for(const pc of (G.sails[route]||[]))for(const q of pc)out.push(q);return out};
function curve(a,b){const mx=(a.x+b.x)/2,my=(a.y+b.y)/2,d=Math.hypot(a.x-b.x,a.y-b.y);return `M${a.x},${a.y}Q${mx},${my-Math.min(300,d*.15)} ${b.x},${b.y}`}
function sailD(route){const pcs=(G.sails[route]||[]).map(pc=>pc.slice());
  const stops=[...new Set(G.trans.filter(t=>t[1]==route).flatMap(t=>[t[3],t[4]]).filter(id=>id!=null&&N[id]))].map(id=>N[id]);
  for(const pc of pcs){if(!pc.length)continue;for(const end of [0,1]){const q=end?pc[pc.length-1]:pc[0];let best=null,bd=60;
    for(const o of stops){const dd=Math.hypot(o.x-q[0],o.y-q[1]);if(dd<bd){bd=dd;best=o}}
    if(best){if(end)pc.push([best.x,best.y]);else pc.unshift([best.x,best.y])}}}
  let d="";for(const o of stops){let bq=null,bd=130;for(const pc of pcs)for(let i=1;i<pc.length;i++){const [ax,ay]=pc[i-1],[bx,by]=pc[i];const vx=bx-ax,vy=by-ay,L=vx*vx+vy*vy||1;
      const t=Math.max(0,Math.min(1,((o.x-ax)*vx+(o.y-ay)*vy)/L));const px=ax+t*vx,py=ay+t*vy;const dd=Math.hypot(o.x-px,o.y-py);if(dd<bd){bd=dd;bq=[px,py]}}
    if(bq&&bd>2)d+=`M${o.x},${o.y}L${bq[0]},${bq[1]}`}
  pcs.forEach((pc,i)=>{if(!pc.length)return;
    if(i&&pcs[i-1].length){const a=pcs[i-1][pcs[i-1].length-1],b=pc[0];d+=`M${a[0]},${a[1]}Q${(a[0]+b[0])/2},${(a[1]+b[1])/2-Math.min(260,Math.hypot(a[0]-b[0],a[1]-b[1])*.18)} ${b[0]},${b[1]}`}
    d+="M"+pc.map(q=>q[0]+","+q[1]).join("L")});return d}
function rideD(l){const a=N[l.a],b=N[l.b];const P=sailPts(l.route);if(P.length<2)return curve(a,b);
  const near=o=>{let bi=0,bd=1e9;P.forEach((q,i)=>{const d=Math.hypot(q[0]-o.x,q[1]-o.y);if(d<bd){bd=d;bi=i}});return bi};
  let ia=near(a),ib=near(b),seg;if(ia<=ib)seg=P.slice(ia,ib+1);else if(l.route==LOOP)seg=P.slice(ia).concat(P.slice(0,ib+1));else seg=P.slice(ib,ia+1).reverse();
  return "M"+[[a.x,a.y],...seg,[b.x,b.y]].map(q=>q[0]+","+q[1]).join("L")}
const legD=l=>{const a=N[l.a],b=N[l.b];return l.kind=="ride"?(l.label=="Tram"?`M${a.x},${a.y}L${b.x},${b.y}`:rideD(l)):l.kind=="fly"?smoothD(ptPairs(flightPts(l))):l.kind=="tele"?curve(a,b):l.kind=="walk"?smoothD(RD(l.a,l.b).pts):`M${a.x},${a.y}L${b.x},${b.y}`};
const inView=(x,y,w,h)=>{const m=Math.max(vb.w/Math.max(1,svg.clientWidth-2*OX),vb.h/Math.max(1,svg.clientHeight-2*OY)),mx=OX*m,my=OY*m;return !(x+w<vb.x-mx||x>vb.x+vb.w+mx||y+h<vb.y-my||y>vb.y+vb.h+my)};

// labels never overlap: route names first, then flight points, then dungeons and the isle, then zone names.
// A flight point's name tries the right, left, below and above its dot before it's hidden (hover still shows it)
// ---- tooltips: a game-style box (gold name, white details, green hint) when the mouse rests on a map point,
// boat or zeppelin. On a phone, tapping a boat or zeppelin shows its box; tapping a point opens its card ----
const TIPF={A:'<span class="tA">Alliance</span>',H:'<span class="tH">Horde</span>',B:'<span class="tB">Both factions</span>'};
// the faction crests (or the dungeon, raid, boat or zeppelin icon) on the right of the tooltip's banner, like the crests on the panel's banner
const CREST={A:'<img src="icons/crest-alliance.png" alt="">',H:'<img src="icons/crest-horde.png" alt="">'};
const tIco=f=>`<span class="tIc">${f=="B"?CREST.A+CREST.H:f.startsWith("<")?f:CREST[f]||""}</span>`;
const tTitle=(t,f)=>`<h4><span>${t}</span>${tIco(f)}</h4>`;
const zNm=id=>N[id].name+(/Zephras/.test(N[id].zone||"")?" (Zephras Isle)":"");
// what leaves a flight point besides flights: "2 boats · 1 zeppelin"
// (shared towns such as Booty Bay have a flight point per faction; the boat is tied to one of them, so match by name)
function rideCount(id){const by={},nm=N[id].name,at=i=>i==id||N[i]&&N[i].name==nm;for(const t of TR)if(tUse(t)&&(at(t[3])||at(t[4])))(by[t[0]]=by[t[0]]||new Set).add(t[1]);
  return Object.entries(by).map(([k,v])=>`${v.size} ${k.toLowerCase()}${v.size>1?"s":""}`)}
// the name, place and kind of a map point: shared by the hover box and the click card
function tipHead(id,card){const o=N[id],fc=facOf(o);let h=tTitle(esc(o.name),o.inst?`<img src="icons/${o.raid?"raid":"dungeon"}.png" alt="">`:fc)+`<div>${esc(o.zone)}</div>`;
  if(o.inst)h+=`<div>${o.raid?"Raid":"Dungeon"}</div><div class="tLv">Level ${o.lv}</div>`;
  else{const kind=o.druid?"druid flight point":o.fp?"flight point":o.dock?"dock":"town";
    h+=fc=="B"?`<div>${kind[0].toUpperCase()+kind.slice(1)} <span class="tg">·</span> ${TIPF.B}</div>`:`<div>${TIPF[fc]} ${kind}</div>`}
  if(o.isNew)h+=`<div class="tNew">New in Forever</div>`;
  if(!card&&!o.inst&&ch.hearth[fac]==id)h+=`<div class="tHs">Your hearthstone is set here</div>`;
  return h}
function nodeTip(id){const o=N[id];let h=tipHead(id);
  if(!o.inst){const n=EDG.filter(e=>e[0]==id&&fly(e[0])&&fly(e[1])).length,r=rideCount(id),parts=(n?[`${n} direct flight${n>1?"s":""}`]:[]).concat(r);
    if(parts.length)h+=`<div class="tSep"></div><div>${parts.join(" · ")}</div>`}
  return h+`<div class="tHint">Click to ${o.inst?"plan a route here":"start or end a trip here"}</div>`}
// a boat or zeppelin: where it goes, between which zones, and for whom. "Boat to Theramore"
function dockTip(d){const t0=TR.find(t=>t[1]==d.route),kind=t0?t0[0]:"Boat",fs=t0?t0[2]:"";
  const ico=`<img src="icons/${d.kd=="b"?"boat":"zeppelin"}-m.png" alt="">`;
  const ff=fs.includes("A")&&fs.includes("H")?"B":fs.includes("A")?"A":fs.includes("H")?"H":"",fl=ff?TIPF[ff]:"";
  let h;
  // the Menethil-Southshore-Auberdine boat sails a one-way loop: each pier names its next stop, then the rest of the way round
  if(d.route==LOOP){const ring=["Menethil Harbor","Southshore","Auberdine"],i=Math.max(0,ring.findIndex(n=>d.town!=null&&N[d.town].name==n)),
      r=[0,1,2,3].map(k=>ring[(i+k)%3]);
    h=tTitle(`${kind} to ${r[1]}`,ico)+`<div>${r.map(n=>`<span class="nw">${n}</span>`).join(" → ")}</div><div class="tg">Sails this loop in one direction only</div>`}
  else{const pairs=d.pairs||TR.filter(t=>t[1]==d.route).map(t=>[t[3],t[4]]),seen=[];
    for(const [a,b] of pairs){const k=[a,b].sort().join();if(!seen.some(q=>q.k==k))seen.push({k,a,b})}
    // the pier's own end: its town, or else whichever end is nearest it (skyship towers have no path to place them by)
    const ends=[...new Set(seen.flatMap(q=>[q.a,q.b]))],px=d.x0??d.x,py=d.y0??d.y,
      home=d.town??ends.reduce((m,i)=>m==null||Math.hypot(N[i].x-px,N[i].y-py)<Math.hypot(N[m].x-px,N[m].y-py)?i:m,null),
      others=ends.filter(i=>i!=home);
    h=tTitle(`${kind}${home!=null&&others.length?` to ${others.map(zNm).join(", ")}`:""}`,ico)+seen.map(q=>`<div>${zNm(q.a)} ↔ ${zNm(q.b)}</div>`).join("");
    if(seen.length==1&&N[seen[0].a].zone!=N[seen[0].b].zone)h+=`<div class="tg">${esc(N[seen[0].a].zone)} to ${esc(N[seen[0].b].zone)}</div>`}
  if(fl)h+=`<div>${fl}</div>`;if(NEWR.has(d.route))h+=`<div class="tNew">New in Forever</div>`;
  return h}
let PIER_SHOWN=[];
let PIER_BOXES=[];
// points every st map units along a route line, read from its path data (M, L, C and Q, as legD writes them) and
// kept only inside box. The browser's own getPointAtLength walks the path from its start on every call, which on the
// smooth curves took a third of a second each redraw right in close (st is tiny there)
function linePts(d,st,box){const t=d.match(/[MLCQ]|-?\d*\.?\d+(?:e[-+]?\d+)?/g)||[],out=[];let i=0,c="M",x=0,y=0,left=0;
  const keep=(px,py)=>{if(px>=box.x&&px<=box.x+box.w&&py>=box.y&&py<=box.y+box.h)out.push([px,py])};
  const line=(px,py)=>{const L=Math.hypot(px-x,py-y);let a=left;for(;a<=L;a+=st)keep(x+(px-x)*a/L,y+(py-y)*a/L);left=a-L;x=px;y=py};
  while(i<t.length){if(/[MLCQ]/.test(t[i]))c=t[i++];const v=[];const nv=c=="C"?6:c=="Q"?4:2;for(let j=0;j<nv;j++)v.push(+t[i++]);
    if(v.some(isNaN))break;
    if(c=="M"){x=v[0];y=v[1];left=0}else if(c=="L")line(v[0],v[1]);
    else{const P=[[x,y]];for(let j=0;j<nv;j+=2)P.push([v[j],v[j+1]]);let poly=0;for(let j=1;j<P.length;j++)poly+=Math.hypot(P[j][0]-P[j-1][0],P[j][1]-P[j-1][1]);
      const n=Math.min(512,Math.max(8,Math.ceil(poly/st)));
      for(let u=1;u<=n;u++){const q=u/n,r=1-q;let px,py;
        if(c=="C"){px=r*r*r*P[0][0]+3*r*r*q*P[1][0]+3*r*q*q*P[2][0]+q*q*q*P[3][0];py=r*r*r*P[0][1]+3*r*r*q*P[1][1]+3*r*q*q*P[2][1]+q*q*q*P[3][1]}
        else{px=r*r*P[0][0]+2*r*q*P[1][0]+q*q*P[2][0];py=r*r*P[0][1]+2*r*q*P[1][1]+q*q*P[2][1]}
        line(px,py)}}}
  return out}
// a dashed line's path cut to the part near box (M, L, C and Q, as legD and sailD write them). The browser dashes
// a whole path every time it paints it, however little of it is on screen: right in close a boat route thousands of
// map units long is hundreds of thousands of tiny dashes, and zooming out from there stalled the map for most of a
// second as they were painted again and again. Long curves are traced as short straight pieces first
function cutD(d,box){const t=d.match(/[MLCQ]|-?\d*\.?\d+(?:e[-+]?\d+)?/g)||[];let i=0,c="M",x=0,y=0,o="",pen=false;
  const x0=box.x,y0=box.y,x1=box.x+box.w,y1=box.y+box.h,big=Math.max(box.w,box.h)/8,f=v=>+v.toFixed(2);
  const seg=(ax,ay,bx,by)=>{let u0=0,u1=1;const dx=bx-ax,dy=by-ay;/* Liang-Barsky clip of one straight piece */
    for(const [p,q] of [[-dx,ax-x0],[dx,x1-ax],[-dy,ay-y0],[dy,y1-ay]]){if(!p){if(q<0)return pen=false;continue}const r=q/p;
      if(p<0){if(r>u1)return pen=false;if(r>u0)u0=r}else{if(r<u0)return pen=false;if(r<u1)u1=r}}
    if(!pen||u0>0)o+=`M${f(ax+u0*dx)},${f(ay+u0*dy)}`;o+=`L${f(ax+u1*dx)},${f(ay+u1*dy)}`;pen=u1>=1};
  while(i<t.length){if(/[MLCQ]/.test(t[i]))c=t[i++];const v=[];const nv=c=="C"?6:c=="Q"?4:2;for(let j=0;j<nv;j++)v.push(+t[i++]);
    if(v.some(isNaN))break;
    if(c=="M"){x=v[0];y=v[1];pen=false;continue}
    const P=[[x,y]];for(let j=0;j<nv;j+=2)P.push([v[j],v[j+1]]);const [ex,ey]=P[P.length-1];
    const xs=P.map(q=>q[0]),ys=P.map(q=>q[1]);
    if(Math.max(...xs)<x0||Math.min(...xs)>x1||Math.max(...ys)<y0||Math.min(...ys)>y1){pen=false}
    else if(c=="L")seg(x,y,ex,ey);
    else{let poly=0;for(let j=1;j<P.length;j++)poly+=Math.hypot(P[j][0]-P[j-1][0],P[j][1]-P[j-1][1]);
      const inside=Math.min(...xs)>=x0&&Math.max(...xs)<=x1&&Math.min(...ys)>=y0&&Math.max(...ys)<=y1;
      if(inside||poly<big){if(!pen)o+=`M${x},${y}`;o+=c+v.join(" ").replace(/(\S+) (\S+)/g,"$1,$2");pen=true}
      else{const n=Math.min(256,Math.max(8,Math.ceil(poly/big*4)));let px=x,py=y;
        for(let u=1;u<=n;u++){const q=u/n,r=1-q;let qx,qy;
          if(c=="C"){qx=r*r*r*P[0][0]+3*r*r*q*P[1][0]+3*r*q*q*P[2][0]+q*q*q*P[3][0];qy=r*r*r*P[0][1]+3*r*r*q*P[1][1]+3*r*q*q*P[2][1]+q*q*q*P[3][1]}
          else{qx=r*r*P[0][0]+2*r*q*P[1][0]+q*q*P[2][0];qy=r*r*P[0][1]+2*r*q*P[1][1]+q*q*P[2][1]}
          seg(px,py,qx,qy);px=qx;py=qy}}}
    x=ex;y=ey}
  return o}
function declutter(k){
  const placed=[],hit=b=>placed.some(p=>b.x<p.x+p.w&&b.x+b.w>p.x&&b.y<p.y+p.h&&b.y+b.h>p.y);
  // every marker on the map is in the way too
  for(const id in N){const o=N[id];if(!vis(id)||(o.town&&o.id!=from&&o.id!=to))continue;const m=(o.inst?9:6)*k;placed.push({x:o.x-m,y:o.y-m,w:2*m,h:2*m,id:o.id})}
  // and so is the route line: names move off it rather than sit underneath
  // (points every 10 screen pixels along it, near the view only: see linePts)
  const lineBits=[],m=5*k,near={x:vb.x-vb.w,y:vb.y-vb.h,w:3*vb.w,h:3*vb.h};
  for(const pth of svg.querySelectorAll("path.rline"))for(const [x,y] of linePts(pth.getAttribute("d"),10*k,near))lineBits.push({x:x-m,y:y-m,w:2*m,h:2*m})
  // boat and zeppelin icons are in the way too
  placed.push(...PIER_BOXES.map(b=>({...b,pier:true})));
  const labels=[...svg.querySelectorAll("text.lb")].sort((a,b)=>a.dataset.p-b.dataset.p),pad=2.5*k;
  for(const t of labels){const p=+t.dataset.p;
    // a zone name can sit anywhere inside its zone: the middle first, then up, down, left, right and the corners
    const zspots=t.dataset.zr?(([x,y,w,h])=>{const cx=x+w/2,cy=y+h/2,o=[];for(const [dx,dy] of [[0,0],[0,-.25],[0,.25],[-.22,0],[.22,0],[-.2,-.22],[.2,-.22],[-.2,.22],[.2,.22],[0,-.38],[0,.38]])o.push([cx+dx*w,cy+dy*h,"middle"]);return o})(t.dataset.zr.split(",").map(Number)):null;
    const spots=zspots||(t.dataset.fp?(([x,y,r])=>[[x+r+4*k,y+4*k,"start"],[x-r-4*k,y+4*k,"end"],[x,y+r+13*k,"middle"],[x,y-r-5*k,"middle"]])(t.dataset.fp.split(",").map(Number)):[null]);
    const own=t.dataset.fp?t.dataset.fp.split(",").map(Number):t.dataset.own?t.dataset.own.split(",").map(Number):null;let ok=false;
    // a flight point's name may sit over a boat icon as a last resort, rather than be hidden
    for(const pass of p==1?[0,1]:[0]){if(ok)break;for(const sp of spots){if(sp){t.setAttribute("x",sp[0]);t.setAttribute("y",sp[1]);t.setAttribute("text-anchor",sp[2])}
      const bb=t.getBBox(),b={x:bb.x-pad,y:bb.y-pad,w:bb.width+2*pad,h:bb.height+2*pad};
      const clash=placed.some(q=>!(pass&&q.pier)&&!(own&&Math.abs(q.x+q.w/2-own[0])<.01&&Math.abs(q.y+q.h/2-own[1])<.01)&&b.x<q.x+q.w&&b.x+b.w>q.x&&b.y<q.y+q.h&&b.y+b.h>q.y);
      const onLine=p>0&&lineBits.some(q=>b.x<q.x+q.w&&b.x+b.w>q.x&&b.y<q.y+q.h&&b.y+b.h>q.y);
      if(p==0||(!clash&&!onLine)){placed.push(b);ok=true;break}}}
    if(!ok){if(spots[0]){t.setAttribute("x",spots[0][0]);t.setAttribute("y",spots[0][1]);t.setAttribute("text-anchor",spots[0][2])}
      t.style.display="none";const g=t.parentNode;if(!t.classList.contains("lvl")&&g&&g.classList&&g.classList.contains("n")&&!g.querySelector("title")){const ti=document.createElementNS("http://www.w3.org/2000/svg","title");ti.textContent=t.textContent;g.appendChild(ti)}}}
}
// the seas: [x, y, letter size (map units), name]
const BT=512;/* baked tile size, in map units */
// the map's pictures, on their own layer under the svg (the way OpenMap holds its map): each picture is placed once,
// in the pixels of the view it was placed for (artF), and a pan or zoom only moves and scales the whole layer, so the
// graphics chip slides finished pictures. Pictures coming into view are added one by one and those far off it
// dropped; only once a zoom has ended are they all placed again, at the new scale, so they stay sharp
const art=$("art"),artEls=new Map();let artF=null;
const viewO=(v,r)=>{const b=fitBox(v,r);return{x0:b.x-OX*b.k,y0:b.y-OY*b.k,k:b.k}};
const artPlace=(el,a)=>{const st=el.style;st.left=(a.x-artF.x0)/artF.k+"px";st.top=(a.y-artF.y0)/artF.k+"px";st.width=a.w/artF.k+"px";st.height=a.h/artF.k+"px";
  if(a.sh)st.borderRadius=a.rx/artF.k+"px"};
const artMove=()=>{if(!artF)return;const o=viewO(vb,mapBox()),S=artF.k/o.k;
  art.style.transform=`translate3d(${(artF.x0-o.x0)/o.k-OX}px,${(artF.y0-o.y0)/o.k-OY}px,0) scale(${S})`};/* the layer's corner sits OX, OY off screen, as the svg's does */
// layers bottom to top, by file: a picture keeps its place in the stack however many others come and go (a change of
// stacking would repaint the whole layer)
const ART_Z=["tv/sea","tv/d","tv/mael","tv/clouds","tvm","tvc","caves","isle","zephras"];
// the big pictures (px pixels wide) also come as copies of a half, a quarter ... (lv of them, name@2.webp ...:
// source/data-tools/newmap/pyramid.py). Each is shown from the smallest copy that still has at least as many pixels
// as the screen gives it, like a map library's zoom levels: the browser then never has to decode a 1024-pixel tile
// (or the 3072-pixel Maelstrom) again just to draw it a couple of hundred pixels wide after a zoom out
const artSrc=(a,k)=>{if(!a.lv)return a.src;const need=a.w/k*(window.devicePixelRatio||1);let d=1;
  while(d<2**a.lv&&a.px/(d*2)>=need)d*=2;return d>1?a.src.replace(/\.webp$/,`@${d}.webp`):a.src};
const artDiv=src=>{const m=/@(\d+)\.webp$/.exec(src);return m?+m[1]:1};
const ART_COARSE=/^(tv\/|isle-baked)/;
const artZ=a=>ART_Z.findIndex(p=>a.src.startsWith(p));
// while the page opens, every land tile first shows its smallest copy (all 54 together are about 630 KB) and swaps to the
// one that fits the screen as soon as that has loaded, so a slow connection shows the whole map in a few seconds instead
// of tile by tile. Land on screen is fetched first; the Maelstrom, the clouds and what's off screen wait their turn
let opening=true;
const artPrio=a=>a.x+a.w<vb.x||a.x>vb.x+vb.w||a.y+a.h<vb.y||a.y>vb.y+vb.h||/^tv\/(sea|mael|clouds)/.test(a.src)?"low":a.src.startsWith("tv/d")?"high":"auto";
// swap a picture to another of its copies: the one up stays until the new one is decoded
const artSwap=(el,want)=>{el._want=want;const im=new Image();if(opening)im.fetchPriority=artPrio(el._a);im.src=want;
  im.decode().then(()=>{if(el._want===want&&el.isConnected)el.src=want},()=>{if(el._want===want)el._want=el.getAttribute("src")})};
function artSync(A,moving){const o=viewO(vb,mapBox());
  if(!moving&&(!artF||Math.abs(artF.k/o.k-1)>1e-9)){artF=o;for(const [key,el] of artEls)artPlace(el,el._a)}
  const keep=new Set();for(const a of A){const key=a.sh?"sh"+a.rx:a.src+"@"+a.x+","+a.y;keep.add(key);let el=artEls.get(key);
    if(!el){el=document.createElement(a.sh?"div":"img");el._a=a;artPlace(el,a);el.style.zIndex=artZ(a);
      if(a.sh)art.appendChild(el);
      // a new picture goes in only once decoded (so drawing it never waits on decoding), then fades in over the
      // ones under it, as OpenMap's do, instead of popping in
      // (tiles that come in at the edges while the map is moving just appear: a fade for each, mid-gesture, cost
      // the map several frames a zoom)
      else{el.alt="";el.draggable=false;const fit=artSrc(a,o.k),small=opening&&a.src.startsWith("tv/d")&&artDiv(fit)<2**a.lv;
        if(opening)el.fetchPriority=artPrio(a);
        el._small=small;el.src=el._want=small?a.src.replace(/\.webp$/,`@${2**a.lv}.webp`):fit;el.style.opacity=0;const show=()=>{if(!el.isConnected)return;
          if(live){el.style.opacity=el._a.op;return}
          el.style.willChange="opacity";el.style.transition="opacity .25s";requestAnimationFrame(()=>{el.style.opacity=el._a.op;
            setTimeout(()=>{el.style.transition="";el.style.willChange=""},300)})};
        art.appendChild(el);el.decode().then(show,show).then(()=>{if(!el._small)return;el._small=false;
          if(el.isConnected){const want=artSrc(el._a,viewO(vb,mapBox()).k);if(want!==el._want)artSwap(el,want)}})}
      artEls.set(key,el)}
    else if(!moving){el._a=a;artPlace(el,a);if(!a.sh&&!el.style.transition)el.style.opacity=a.op}
}
  // a picture another copy now fits better (each one still up, on screen or just off it): the old copy stays up until
  // the new one is decoded, then is swapped. Mid-gesture, only to a smaller copy: the bigger ones come once the map stops
  for(const el of artEls.values()){if(el._a.sh||!el._want||el._small)continue;const want=artSrc(el._a,o.k);
    if(want!==el._want&&(!moving||artDiv(want)>artDiv(el._want)))artSwap(el,want)}
  // pictures off the view are let go only once well away from it (not on every small pan)
  if(!moving){warm();const far=artKeys(artList(vb,o.k,1));for(const [key,el] of artEls)if(!keep.has(key)&&!far.has(key)){el.remove();artEls.delete(key)}}
  artMove()}
// once the map has been still for a moment (and the page has finished loading), fetch ahead what a pan of a
// screen, and the next zoom in on what's on screen, would show (as OpenMap loads its next layer's files a little
// before it hands over), so arriving there shows finished pictures. Nearest first, about WARM_KB a stop (by each
// kind of file's usual size); none on a data-saving or slow connection
const WARM_KB=3000,WARM_SZ={tv:600,tvm:50,tvc:170,zephras:130,caves:130};
let warmT=0;const warmed=new Set();
function warm(){clearTimeout(warmT);warmT=setTimeout(()=>{if(live)return;if(document.readyState!="complete"){addEventListener("load",warm,{once:true});return}
    // (the sharp copies of the opening view come first)
    if(opening&&[...artEls.values()].some(e=>e._want&&(e._small||e._want!==e.getAttribute("src")))){warm();return}opening=false;
    const c=navigator.connection;if(c&&(c.saveData||/(^|-)(2g|3g)$/.test(c.effectiveType||"")))return;
    const k=fitBox(vb,mapBox()).k,cx=vb.x+vb.w/2,cy=vb.y+vb.h/2,have=new Set([...artEls.values()].map(e=>e._want||e._a.src));
    const deeper=(window.devicePixelRatio||1)/k<12;/* at minimap level already: nothing finer to fetch, all of it goes to pans */
    const want=[...artList(vb,k,1).map(a=>({...a,src:artSrc(a,k)})),...(deeper?artList(vb,k/2.5,.5).map(a=>({...a,src:artSrc(a,k/2.5)})):[])].filter(a=>a.src&&!have.has(a.src)&&!warmed.has(a.src));
    const d=a=>Math.hypot(a.x+a.w/2-cx,a.y+a.h/2-cy);want.sort((a,b)=>d(a)-d(b));let kb=0;
    for(const a of want){if(warmed.has(a.src))continue;const sz=WARM_SZ[a.src.split("/")[0]]||500;if(kb+sz>WARM_KB)break;kb+=sz;
      warmed.add(a.src);const im=new Image();im.fetchPriority="low";im.src=a.src}},700)}
const artKeys=A=>new Set(A.map(a=>a.sh?"sh"+a.rx:a.src+"@"+a.x+","+a.y));
// the map's pictures for view v at k map units a screen pixel, bottom to top. They go on their own layer (#art,
// see artSync), not in the svg: the svg is redrawn whole, the pictures only move
function artList(v,k,more=0){const A=[];const inV=(x,y,w,h)=>{const m=k,mx=OX*m+more*v.w,my=OY*m+more*v.h;return !(x+w<v.x-mx||x>v.x+v.w+mx||y+h<v.y-my||y>v.y+v.h+my)};
  // the map: the game's minimap terrain for the whole world, repainted (relief shading from the game's terrain heights,
  // real coasts, lakes and rivers from its water, a dark sea with lit shallows) into 1024-pixel tiles at 3 pixels a
  // map unit, lossless (source/data-tools/newmap/)
  // past the sheet's edges the open sea goes on (source/data-tools/newmap/surround.py has the same numbers)
  if(v.x<0||v.y<0||v.x+v.w>MW||v.y+v.h>MH)A.push({src:"tv/sea.webp",x:-1800,y:-1000,w:6600,h:4000,op:1,px:3300,lv:2});
  {const U=1024/3;for(let r=0;r*U<MH;r++)for(let c=0;c*U<MW;c++){const w=Math.min(U,MW-c*U),h=Math.min(U,MH-r*U);
    if(inV(c*U,r*U,w,h))A.push({src:`tv/d_${r}_${c}.webp`,x:c*U,y:r*U,w:w+0.4,h:h+0.4,op:1,px:1024*(w+0.4)/U,lv:3})}}
  // the Maelstrom turns (two layers spinning at different speeds, by CSS) and, zoomed out, clouds drift over the sea
  {const MX=1491,MY=1020;if(inV(MX-260,MY-260,520,520)){A.push({src:"tv/maelstrom1.webp",x:MX-260,y:MY-260,w:520,h:520,op:1,px:3072,lv:4});
    A.push({src:"tv/maelstrom2.webp",x:MX-130,y:MY-130,w:260,h:260,op:.9,px:1536,lv:3})}}
  {const cop=Math.max(0,Math.min(.32,(k-0.9)/2.5));if(cop>0.02)A.push({src:"tv/clouds.webp",x:-60,y:-40,w:MW+120,h:MH+80,op:cop,px:1503,lv:2})}
  // closer in, one tile per game map tile: a 256-pixel one, then the game's own 512-pixel minimap tile toned to the
  // repainted map, with the game's shorelines, piers, bridges and ships drawn in (lossless); only tiles on screen load
  const mq=(window.devicePixelRatio||1)/k,mop=mq>9?Math.min(1,(mq-9)/3):0;
  {const vop=mq>3.2?Math.min(1,(mq-3.2)/1.2):0,cop=mq>7.5?Math.min(1,(mq-7.5)/2):0;
    if(vop>0)for(const t of G.tvt)if(inV(t[3],t[4],t[5],t[6])){const n=t[0]+"_"+t[1]+"_"+t[2]+".webp";
      if(cop<1)A.push({src:"tvm/"+n,x:t[3],y:t[4],w:t[5]+0.2,h:t[6]+0.2,op:vop});
      if(cop>0)A.push({src:"tvc/"+n,x:t[3],y:t[4],w:t[5]+0.2,h:t[6]+0.2,op:cop})}}
  // caves, mines and tunnels as the game's minimap draws them inside (Stonewrought Pass, the Timbermaw tunnel ...),
  // over the ground above them, at the same zoom (source/data-tools/caves.py). Tunnels and small caves show with the
  // minimap; a big cave lies over a lot of ground (a town, a gorge), so it comes up only as it fills the view, the
  // way the game shows it once you're inside: from a view 4 times its size to 1.8 times. Ironforge and the Undercity
  // come in the same way, the city inside over the mountain or ruins the minimap shows above it
  if(mop>0&&G.caves)for(const t of G.caves)if(inV(t[1],t[2],t[3],t[4])){
    const fill=Math.min(v.w/t[3],v.h/t[4]),big=t[5]>CAVE_BIG;
    const op=mop*(big?Math.min(1,Math.max(0,(4-fill)/2.2)):1);
    if(op>0.01)A.push({src:t[0],x:t[1],y:t[2],w:t[3],h:t[4],op})}
  // Zephras Isle floats in Skywall (the plane of air); Blizzard gives it no place on Azeroth, so it is drawn in the open sky north of the Maelstrom, at true scale
  // (from its own game minimap; its halo and drop shadow are baked into the picture: source/data-tools/newmap/islebake2.py)
  if(G.isle){const [ix,iy,iw,ih]=G.isle;A.push({src:"isle-baked.webp",x:ix-.3*iw,y:iy-.3*ih,w:1.6*iw,h:1.7*ih,op:1,px:2194,lv:3})}
  // and its own minimap over it, at the same zoom as the continents' (the island has a minimap of its own, Map 2991)
  if(mop>0&&G.isleMini)for(const t of G.isleMini)if(inV(t[1],t[2],t[3],t[4]))A.push({src:t[0],x:t[1],y:t[2],w:t[3]+0.2,h:t[4]+0.2,op:mop});
  return A}
let TVLN=null;
function draw(){
  const pw=(svg.clientWidth-2*OX)||900,ph=(svg.clientHeight-2*OY)||600;const k=Math.max(vb.w/pw,vb.h/ph);
  const route=routes[ri];const onRoute=new Set(route?route.nodes:[]);
  artSync(artList(vb,k),false);let s="";
  if(G.isle){const [ix,iy,iw,ih]=G.isle;s+=`<text class="lb" data-p="2" x="${ix+iw/2}" y="${iy+ih+16*k}" text-anchor="middle" font-style="italic" font-size="${10.5*k}" fill="#eef3f8" stroke="#1b1208" stroke-width="${2.6*k}" opacity=".95">${k>=1.9?"Zephras Isle · ":""}Skywall, plane of air</text>`}
  if(k<1.9){s+=`<g text-anchor="middle" font-style="italic" stroke-width="${2.6*k}">`;
    for(const z of G.zones)s+=`<text class="lb" data-p="3" data-zr="${z[2]},${z[3]},${z[4]},${z[5]}" x="${z[2]+z[4]/2}" y="${z[3]+z[5]/2}" font-size="${11*k}" fill="${z[6]?"#ffd36b":"#f3ead7"}" opacity=".9">${esc(z[0])}${z[1]?` <tspan font-size="${10*k}">${z[1]}</tspan>`:""}</text>`;s+=`</g>`}
  // place names inside the zones, from the game's own areas (each subzone's biggest patch of ground, named at the point
  // farthest inside it: source/data-tools/newmap/labels.py), bigger places first as you zoom in. A name a flight point
  // already shows is left out, except on Zephras Isle (marked 1), whose flight points have no markers
  if(k<0.9){if(!TVLN)TVLN=new Set(Object.values(N).map(o=>o.name));
    s+=`<g text-anchor="middle" class="tvl" stroke-width="${2.4*k}">`;
    for(const l of G.tvl){if(!l[4]&&TVLN.has(l[0]))continue;if(l[1]<vb.x-20*k||l[1]>vb.x+vb.w+20*k||l[2]<vb.y-10*k||l[2]>vb.y+vb.h+10*k)continue;
      if(l[3]<(k>0.45?70:k>0.25?24:k>0.12?8:4))continue;
      s+=`<text class="lb" data-p="4" x="${l[1]}" y="${l[2]}" font-size="${8.5*k}" fill="#e2d9c2" opacity=".78">${esc(l[0])}</text>`}
    s+=`</g>`}
  const dim=route?.35:1;
  // dashed lines are drawn only near the view (two screens each way, so a drag or a zoom out still has them): see cutD
  const CB={x:vb.x-2*vb.w,y:vb.y-2*vb.h,w:5*vb.w,h:5*vb.h};
  s+=`<g stroke-linecap="round">`;
  for(const [a,b] of lines){if(!fly(a)||!fly(b))continue;const nw=N[a].isNew||N[b].isNew;
    if(N[a].druid||N[b].druid){const d=cutD(`M${N[a].x},${N[a].y}L${N[b].x},${N[b].y}`,CB);if(d)s+=`<path d="${d}" stroke="${nw?"#ffcf4a":"#1d1408"}" stroke-opacity="${(nw?.95:.6)*dim}" stroke-width="${(nw?1.8:1.3)*k}" stroke-dasharray="${2*k} ${4*k}"/>`;continue}
    s+=`<line x1="${N[a].x}" y1="${N[a].y}" x2="${N[b].x}" y2="${N[b].y}" stroke="${nw?"#ffcf4a":"#1d1408"}" stroke-opacity="${(nw?.95:.6)*dim}" stroke-width="${(nw?1.8:1.3)*k}"/>`}
  {const seen=new Set();for(const t of TR){if(!tUse(t)||seen.has(t[1]))continue;seen.add(t[1]);
    const d=t[0]=="Tram"?`M${N[2].x},${N[2].y}L${N[6].x},${N[6].y}`:cutD(sailD(t[1]),CB);if(!d)continue;
    s+=`<path d="${d}" fill="none" stroke="${NEWR.has(t[1])?"#ffcf4a":"#f3ead7"}" stroke-opacity="${.85*dim}" stroke-width="${1.5*k}" stroke-dasharray="${1.5*k} ${4*k}"/>`}}
  for(const [a,b] of G.walks){if(!vis(a)||!vis(b))continue;const d=cutD(legD({a,b,kind:"walk"}),CB);if(d)s+=`<path fill="none" d="${d}" stroke="#f3ead7" stroke-opacity="${.6*dim}" stroke-width="${1.1*k}" stroke-dasharray="${1*k} ${3*k}"/>`}
  s+=`</g>`;
  if(route&&route.legs.length){s+=`<g fill="none" stroke-linecap="round" stroke-linejoin="round">`;
    for(const l of route.legs){const d=cutD(legD(l),CB);if(!d)continue;const tele=l.kind=="tele";const dash=l.kind=="fly"?[14*k,4*k]:[6*k,6*k];
      s+=`<path d="${d}" stroke="#1b1208" stroke-width="${8*k}" stroke-opacity="${tele?.35:.7}"/><path class="rline" d="${d}" stroke="${tele?"#b98cff":l.kind=="walk"?"#e8413a":"var(--route)"}" stroke-width="${4*k}" stroke-dasharray="${dash.join(" ")}" style="--dash:${-(dash[0]+dash[1])}px;animation-duration:${(dash[0]+dash[1])/k/DASH_PX_S}s"/>`}
    s+=`</g>`}
  // the game's own boat and zeppelin icons at each dock and tower; bigger for the ones this route uses
  {const used=new Set(route?route.legs.filter(l=>l.kind=="ride").map(l=>l.route):[]);
    // a soft light glow that follows each icon's own outline (no circle), so it stands off the parchment
    // (the soft cream glow is baked into the icon: source/data-tools/bake-sprites.js)
    s+=`<g style="pointer-events:none">`;
    // boats and zeppelins use the game icons trimmed to their artwork, so both show at the same size even fully
    // zoomed out
    const ic=34*k,R=ic/2,legs=route?route.legs.filter(l=>l.kind=="ride"):[];
    const ds=PIERS.filter(d=>d.pairs?d.pairs.some(([a,b])=>TR.some(t=>t[1]==d.route&&t[3]==a&&t[4]==b&&tUse(t))):d.rs.some(r=>TR.some(t=>t[1]==r&&tUse(t)))).map(d=>({...d,x0:d.x,y0:d.y}));
    // zoomed out, piers sit almost on their town's marker and on each other: spread them out so each boat and
    // zeppelin shows on its own, just beside the town
    {const obs=Object.values(N).filter(o=>vis(o.id)||o.inst),need=R+9*k,gap=ic*.95;
     for(let it=0;it<24;it++){let moved=false;
       for(const d of ds)for(const o of obs){const m=need+(o.inst?3*k:0),dx=d.x-o.x,dy=d.y-o.y,dd=Math.hypot(dx,dy);if(dd<m){const ux=dd>.01?dx/dd:-.7,uy=dd>.01?dy/dd:.7;d.x=o.x+ux*m;d.y=o.y+uy*m;moved=true}}
       for(let i=0;i<ds.length;i++)for(let q=i+1;q<ds.length;q++){const a=ds[i],b=ds[q],dx=b.x-a.x,dy=b.y-a.y,dd=Math.hypot(dx,dy);if(dd<gap){const ux=dd>.01?dx/dd:Math.cos(i+q),uy=dd>.01?dy/dd:Math.sin(i+q),push=(gap-dd)/2;a.x-=ux*push;a.y-=uy*push;b.x+=ux*push;b.y+=uy*push;moved=true}}
       if(!moved)break}
     // a boat icon pushed onto land (or a pier right at the shore) moves to the nearest open water, staying clear of
     // town markers and other icons; skyships dock at towers on land, so they stay put
     if(WATER)for(const d of ds){if(d.kd!="b"||/Zephras/.test(d.route))continue;const r=R*1.05;if(wet(d.x,d.y,r)>=.92)continue;
       let best=null;
       for(let st=.2;st<=6&&!best;st+=.2){let bd=1e9;
         for(let a=0;a<32;a++){const an=a*Math.PI/16,x=d.x+Math.cos(an)*st*R,y=d.y+Math.sin(an)*st*R;
           if(wet(x,y,r)<.92||obs.some(o=>Math.hypot(x-o.x,y-o.y)<need*.85)||ds.some(e=>e!==d&&Math.hypot(x-e.x,y-e.y)<gap*.8))continue;
           const dd=Math.hypot(x-d.x0,y-d.y0);if(dd<bd){bd=dd;best=[x,y]}}}
       if(best){d.x=best[0];d.y=best[1]}}}
    PIER_SHOWN=ds;PIER_BOXES=ds.map(d=>({x:d.x-R*.8,y:d.y-R*.8,w:R*1.6,h:R*1.6}));
    for(const [di,d] of ds.entries()){const on=legs.some(l=>l.route==d.route&&(!d.pairs||d.pairs.some(([a,b])=>(l.a==a&&l.b==b)||(l.a==b&&l.b==a))||d.route==LOOP&&(l.a==d.town||l.b==d.town)));
      s+=`<g data-d="${di}" style="pointer-events:auto;cursor:help"><image href="icons/${d.kd=="b"?"boat":"zeppelin"}-glow.png" x="${d.x-ic*.9}" y="${d.y-ic*.9}" width="${ic*1.8}" height="${ic*1.8}" opacity="${route&&!on?.85:1}"/></g>`}
    s+=`</g>`}
  s+=`<g>`;
  // an entrance to both a dungeon and a raid (Blackrock Mountain) shows one icon, split half dungeon, half raid,
  // drawn once: by the one on the route if any (so it's drawn large), else the first shown
  const emId=i=>onRoute.has(i)||i==from||i==to||i==popId||vias.includes(i),iconBy={};
  for(const [at,ids] of Object.entries(INSTAT)){const sh=ids.filter(i=>vis(i));iconBy[at]=sh.find(emId)??sh[0]}
  for(const id in N){const o=N[id];if(!vis(id))continue;const em=onRoute.has(o.id)||o.id==from||o.id==to||o.id==popId||vias.includes(o.id);
    const isH=ch.hearth[fac]==o.id;if(o.town&&!em&&!isH)continue;
    if(o.inst){const sz=(em?40:27)*k,ic=o.raid?"icons/raid.png":"icons/dungeon.png";
      // entrances that share a spot (Blackrock Mountain, Ahn'Qiraj) stack their names; names flip left when a flight point's name sits to the right
      const mates=INSTAT[o.x+","+o.y],mixed=mates.some(m=>N[m].raid)&&mates.some(m=>!N[m].raid),row=mates.indexOf(o.id)-(mates.length-1)/2,left=Object.values(N).some(n=>!n.inst&&vis(n.id)&&n.x>o.x&&n.x-o.x<70&&Math.abs(n.y-o.y)<8);
      const tx=left?o.x-sz*.34-3*k:o.x+sz*.34+3*k,ty=o.y+4*k+row*19.5*k,anchor=left?' text-anchor="end"':"";
      // the level range sits under the icon, as on the game's map (it gives way to flight point names when crowded); where entrances share a spot, each name beside it
      // carries its own range, and with the names hidden one range for all of them sits under the icon
      const named=em||k<0.9,lvTag=mates.find(m=>vis(m))!=o.id||mates.length>1&&named?"":`<text class="lb lvl" data-p="${em?0:1.5}" x="${o.x}" y="${o.y+sz*.5+8.5*k}" text-anchor="middle" font-size="${(em?11.5:10)*k}" font-weight="700" fill="${LV_FILL}" stroke-width="${2.8*k}">${INSTLV[o.x+","+o.y]}</text>`;
      s+=`<g class="n" data-n="${o.id}" style="cursor:pointer">${em?`<circle cx="${o.x}" cy="${o.y}" r="${sz*.36}" fill="none" stroke="var(--route)" stroke-width="${2.4*k}"/>`:""}${mixed&&iconBy[o.x+","+o.y]!=o.id?"":`<image href="${mixed?"icons/dungeon-raid.png":ic}" x="${o.x-sz/2}" y="${o.y-sz/2}" width="${sz}" height="${sz}"/>`}<circle cx="${o.x}" cy="${o.y}" r="${12*k}" fill="transparent"/>${lvTag}${em||k<0.9?`<text class="lb" data-p="${em?0:2}"${mates.length>1?` data-own="${o.x},${o.y}"`:""} x="${tx}" y="${ty}"${anchor} font-size="${(em?13.5:11)*k}" font-weight="${em?700:500}" fill="#fff" stroke-width="${3*k}">${esc(o.name)}${mates.length>1?` <tspan fill="${LV_FILL}" font-weight="700" font-size="${(em?12:10)*k}">${o.lv}</tspan>`:""}</text>`:""}</g>`;continue}
    const r=(em?6.5:5)*k;
    const fill=`var(--${facOf(o)})`;
    const shape=o.dock?`<circle cx="${o.x}" cy="${o.y}" r="${(em?9:6)*k}" fill="transparent" stroke="${em?"var(--route)":"none"}" stroke-width="${2.4*k}"/>`:o.fp?`<circle cx="${o.x}" cy="${o.y}" r="${r}" fill="${fill}" stroke="${em?"var(--route)":facOf(o)=="B"?"var(--Bline)":"#fff"}" stroke-width="${(em?2.6:facOf(o)=="B"?1.8:1.4)*k}"/>`:`<rect x="${o.x-r}" y="${o.y-r}" width="${2*r}" height="${2*r}" rx="${(o.town?r:1.5*k)}" fill="#f3ead7" stroke="${em?"var(--route)":"#1b1208"}" stroke-width="${1.6*k}"/>`;
    const ring=o.isNew?`<circle cx="${o.x}" cy="${o.y}" r="${r+3*k}" fill="none" stroke="#ffcf4a" stroke-width="${2*k}"/>`:"";
    const showL=k<2||em;
    const hb=isH?`<g transform="translate(${o.x-r-4*k},${o.y-r-4*k}) scale(${k})"><circle r="8" fill="#3a2a12" stroke="#ffcf4a" stroke-width="1.4"/><path d="M0-4.6L-4.4-.8V4h3.1V1.2h2.6V4h3.1V-.8z" fill="#ffcf4a"/></g>`:"";
    s+=`<g class="n" data-n="${o.id}" style="cursor:pointer">${ring}${shape}${hb}<circle cx="${o.x}" cy="${o.y}" r="${13*k}" fill="transparent"/>${showL?`<text class="lb" data-p="${em?0:1}" data-fp="${o.x},${o.y},${r}" x="${o.x+r+4*k}" y="${o.y+4*k}" font-size="${(em?13.5:12)*k}" font-weight="${em?700:500}" fill="#fff" stroke-width="${3*k}">${esc(o.name)}</text>`:""}</g>`}
  // the start and destination match the panel: a hollow ring at the start, a red pin standing on the destination
  if(from!=null&&N[from]&&vis(from)){const o=N[from];s+=`<g style="pointer-events:none"><circle cx="${o.x}" cy="${o.y}" r="${11*k}" fill="none" stroke="#fff" stroke-width="${5.5*k}"/><circle cx="${o.x}" cy="${o.y}" r="${11*k}" fill="none" stroke="#1b1208" stroke-width="${3*k}"/></g>`}
  for(const v of vias)if(v!=null&&N[v]&&vis(v)&&v!=from&&v!=to){const o=N[v];s+=`<circle style="pointer-events:none" cx="${o.x}" cy="${o.y}" r="${8*k}" fill="#fff" stroke="#1b1208" stroke-width="${3*k}"/>`}
  if(to!=null&&N[to]&&vis(to)){const o=N[to],ps=1.9*k;s+=`<g style="pointer-events:none" transform="translate(${o.x-7*ps},${o.y-18*ps}) scale(${ps})"><path d="M7 0a7 7 0 017 7c0 5-7 11-7 11S0 12 0 7a7 7 0 017-7zm0 4a3 3 0 100 6 3 3 0 000-6z" fill="#d9412b" stroke="#fff" stroke-width="1.2" paint-order="stroke"/></g>`}
  svg.innerHTML=s+`</g>`;
  declutter(k);
  placePop();
}

// ---- routing ----
// The cheaper route weighs fare against time. It's searched at a few exchange rates (1 silver saved worth 1 extra
// minute, then 2, 4 and 8 silver a minute: CHEAP_W is sec per copper) and the one that saves the most while still
// being worth it is shown. Worth it means all of: it saves at least 1 silver (CHEAP_MIN) and a fifth of the fare
// (CHEAP_PART); it adds at most 5 min (CHEAP_MAXT) and at most half the trip again (CHEAP_TPART); and it saves at
// least 1 silver for every extra minute. So it never sends you far out of your way for pocket change.
// The other way round: a route within half a minute of the fastest (NEAR) that costs at least 1 silver less is the fastest. Nobody
// pays more for a few seconds, and those seconds are inside what the time estimates can tell apart.
const CHEAP_W=[0.6,0.3,0.15,0.075],CHEAP_MIN=100,CHEAP_PART=0.2,CHEAP_MAXT=300,CHEAP_TPART=0.5,NEAR=30;
// Landing to book again partway (say at Menethil Harbor on the way from Ironforge to Southshore) means coming down,
// finding the flight master and taking off again, and paying for two flights. It's only the fastest way when it beats
// flying straight on by at least half a minute; under that, the one booking wins.
const REBOOK=30;
const rebooks=r=>r.legs.filter((l,i)=>l.kind=="fly"&&i>0&&r.legs[i-1].kind=="fly"&&!r.legs[i-1].stopEnd).length;
// The hearthstone and the engineers' devices are gone for an hour or more once used, so one is only worth it when it
// beats going without by at least a minute. (A mage's or druid's teleports are ready again at once.)
const STONE=60,STONES=new Set(["Hearthstone","Ultrasafe Transporter: Gadgetzan","Dimensional Ripper - Everlook"]);
const stones=r=>r.legs.filter(l=>l.kind=="tele"&&STONES.has(l.label)).length;
const wt=r=>r.total+rebooks(r)*REBOOK+stones(r)*STONE;
// whether a cheaper route c is worth showing next to the fastest f (see CHEAP_W above)
const worthIt=(c,f)=>{const save=f.fare-c.fare,dt=Math.max(0,wt(c)-wt(f));return save>=CHEAP_MIN&&save>=f.fare*CHEAP_PART&&dt<=CHEAP_MAXT&&dt<=f.total*CHEAP_TPART&&save/100>=dt/60};
function graph(opt){const g={},ex=noFrom(opt.ex);const add=(a,b,c,kind,label,cost,extra)=>{if(!(c<Infinity)||(opt.ban&&opt.ban.has(a+">"+b)))return;(g[a]||(g[a]=[])).push({b,c:opt.cheap?c+(cost||0)*opt.cheap:c,kind,label,cost,...extra})};
  // whole flights, booked the way the game books them (confirmed against routes recorded in game):
  // a direct flight if one exists, otherwise the shortest chain by flight-path length.
  // Landing and booking again is a separate step, so the planner can still choose it when that's faster.
  for(const f of flights(ex))add(f.a,f.b,f.t+8,"fly","",f.cost,{t:f.t+8,via:f.via})/* the 8 sec covers taking off, landing and booking */
  // a dock tied to one faction's flight master in a shared town (Booty Bay) is used from this faction's flight master there
  const rv=id=>{if(vis(id))return id;const o=N[id];if(!NEUT.has(o.name))return null;const s=Object.values(N).find(n=>n.name==o.name&&vis(n.id));return s?s.id:null};
  if(opt.ride)for(const t of TR)if(tUse(t)){const a=rv(t[3]),b=rv(t[4]);if(a==null||b==null)continue;const tt=300;/* the tram counts the walk from each flight master and the wait too, like the boats: about 5 min door to door */add(a,b,tt,"ride",t[0],0,{route:t[1],t:tt})}
  const walk=(a,b,tt,label)=>{if(!vis(a)||!vis(b))return;const c=tt??runT(a,b),w=tt??runC(a,b);add(a,b,w,"walk",label||"",0,{t:c});add(b,a,w,"walk",label||"",0,{t:c})};
  for(const [a,b] of G.walks)walk(a,b);
  for(const [a,b] of G.towns)walk(a,b,a==-104?60:null,a==-104?"portal":"");
  const hubs=Object.values(N).filter(o=>!o.inst&&fly(o.id));
  if(opt.tele&&ch.mage>=50&&from!=DALARAN)near2(DALARAN,hubs).forEach(h=>{const c=runT(DALARAN,h.id);add(DALARAN,h.id,runC(DALARAN,h.id),"walk","",0,{t:c})});
  // an entrance is only ever the start or the end of a route, reached from its two nearest travel points
  for(const o of Object.values(N))if(o.inst&&(o.id==from||o.id==to))near2(o.id,hubs).forEach(h=>{const c=runT(o.id,h.id),w=runC(o.id,h.id);o.id==to?add(h.id,o.id,w,"walk","",0,{t:c}):add(o.id,h.id,w,"walk","",0,{t:c})});
  // a destination whose flight point you don't have: fly to one of the two nearest you do have and run the rest
  if(ex&&ex.has(to)&&N[to].fp){const ns=hubs.filter(h=>h.id!=to&&!ex.has(h.id)&&LAND[h.id]==LAND[to]);near2(to,ns).forEach(h=>{const c=runT(h.id,to);add(h.id,to,runC(h.id,to),"walk","",0,{t:c})})}
  {const nh=Object.values(N).find(o=>o.druid&&o.f.has(fac)),mg=findNode("Moonglade",fac);if(nh&&mg)walk(nh.id,mg.id,20)}
  // Horde with the Goblin Transponder: Scooty's two-way teleporter, Booty Bay <-> the Gnomeregan entrance
  if(fac=="H"&&ch.gnome){const bb=findNode("Booty Bay","H");if(bb){add(bb.id,GNOMER,20,"tele",TRANSPONDER,0,{t:20});add(GNOMER,bb.id,20,"tele",TRANSPONDER,0,{t:20})}}
  if(opt.tele&&from!=null){const T=(id,label)=>{if(id!=null&&vis(id)&&id!=from&&!(opt.used&&opt.used.has(label)))add(from,id,10+(STONES.has(label)?STONE:0),"tele",label,0,{t:10})};
    const h=ch.hearth[fac];if(h!=null&&N[h])T(h,"Hearthstone");
    if(ch.mage>=20){if(fac=="A"){T(2,"Teleport: Stormwind");T(6,"Teleport: Ironforge")}else{T(23,"Teleport: Orgrimmar");T(11,"Teleport: Undercity")}}
    if(ch.mage>=30){if(fac=="A")T(-104,"Teleport: Darnassus");else T(22,"Teleport: Thunder Bluff")}
    if(ch.mage>=50)T(DALARAN,"Teleport: Dalaran");
    if(ch.druid){const nh=Object.values(N).find(o=>o.druid&&o.f.has(fac));if(nh)T(nh.id,"Teleport: Moonglade")}
    if(ch.gadget){const n=findNode("Gadgetzan",fac);if(n)T(n.id,"Ultrasafe Transporter: Gadgetzan")}
    if(ch.ever){const n=findNode("Everlook",fac);if(n)T(n.id,"Dimensional Ripper - Everlook")}}
  return g}
// when leaving out a flight point cuts the destination off from the flight network (no flight point you have flies
// there any more), run in from the two nearest places you can still reach. Only used when there's no other way
// Every place you can't get to any more is joined, on foot, to the nearest place you can (a flight point you don't have
// counts too, since its boat or zeppelin may be the way on), and the fastest of those is taken.
// You only ever run on the same landmass: LAND groups places joined by flight paths or on foot, so never across the sea
// (a pier with nothing else around it, like the Feralas coast ferry, belongs to the land its boat sails to)
const LAND={};{const up=x=>LAND[x]==null||LAND[x]==x?(LAND[x]=x):(LAND[x]=up(LAND[x]));for(const [a,b] of [...G.edges,...G.walks,...G.towns])LAND[up(a)]=up(b);for(const id in N)up(+id);
  const size={};for(const id in N)size[up(+id)]=(size[up(+id)]||0)+1;for(const t of TR)for(const [a,b] of [[t[3],t[4]],[t[4],t[3]]])if(size[up(a)]==1&&size[up(b)]>1)LAND[up(a)]=up(b);for(const id in N)up(+id)}
function runIn(g,ex){const seen=new Set([from]),q=[from];while(q.length){const u=q.pop();for(const e of g[u]||[])if(!seen.has(e.b)){seen.add(e.b);q.push(e.b)}}
  const hubs=Object.values(N).filter(o=>!o.inst&&fly(o.id)&&!ex.has(o.id)&&seen.has(o.id));
  for(const o of Object.values(N)){if(seen.has(o.id)||(o.inst&&o.id!=to)||!vis(o.id))continue;
    const h=(near2(o.id,hubs.filter(s=>LAND[s.id]==LAND[o.id]),1)[0]||{}).id;
    if(h!=null){const c=runT(h,o.id);(g[h]||(g[h]=[])).push({b:o.id,c:runC(h,o.id),kind:"walk",label:"",cost:0,t:c})}}}
const route=o=>{const g=graph(o);let r=dijkstra(g);const ex=noFrom(o.ex);
  if(!r&&ex){runIn(g,ex);r=dijkstra(g)}return r};
function dijkstra(g){const k0=from+":0",d={[k0]:0},prev={},done=new Set();let end=null;
  // a state is a place plus whether you got there by flight: booking straight on from a flight means landing first,
  // which costs REBOOK on top (search weight only, the times shown stay the same)
  while(true){let u=null;for(const k in d)if(!done.has(k)&&(u==null||d[k]<d[u]))u=k;if(u==null)break;const [n,fl]=u.split(":");if(+n==to){end=u;break}done.add(u);
    for(const e of g[n]||[]){const v=e.b+":"+(e.kind=="fly"?1:0),nd=d[u]+e.c+(fl=="1"&&e.kind=="fly"?REBOOK:0);if(d[v]==null||nd<d[v]){d[v]=nd;prev[v]={u,e}}}}
  if(end==null)return null;
  const legs=[];let c=end;while(c!=k0){const p=prev[c],a=+p.u.split(":")[0];legs.unshift({a,b:+c.split(":")[0],kind:p.e.kind,label:p.e.label,cost:p.e.cost||0,t:p.e.t||0,via:p.e.via||[],route:p.e.route});c=p.u}
  return {nodes:[from,...legs.map(l=>l.b)],legs,w:d[end]/* what the search weighed */,total:legs.reduce((s,l)=>s+l.t,0),fare:legs.reduce((s,l)=>s+l.cost,0)}}
// a trip with stops: the fastest whole trip through the stops, in the order given. A teleport or the hearthstone is used
// at most once a trip (they have cooldowns), so each goes to the leg where it saves the most, not to the first one it
// helps; Scooty's teleporter can be used any time
function solveChain(all){const pts=all.filter((p,i)=>i==0||p!=all[i-1]);if(pts.length<2)return;
  const f0=from,t0=to,n=pts.length-1,memo=new Map();
  // the fastest way for leg i without the teleports in `used` (r.once: the one it spends; teleports are only ever cast
  // where a leg starts, so there's never more than one)
  const leg=(i,used)=>{const k=i+"|"+[...used].sort().join("|");if(!memo.has(k)){from=pts[i];to=pts[i+1];const r=route({tele:1,ride:1,used,ex:avoid});
    if(r)r.once=(r.legs.find(l=>l.kind=="tele"&&l.label!=TRANSPONDER)||{}).label;memo.set(k,r)}return memo.get(k)};
  // least[i]: the quickest legs i to the end could be if every teleport were still there for each of them. Trying a
  // leg's fastest way first, then its next fastest without that teleport, a branch stops once it can't beat the best
  const first=pts.slice(1).map((_,i)=>leg(i,cool)),least=Array(n+1).fill(0);
  for(let i=n-1;i>=0;i--)least[i]=least[i+1]+(first[i]?first[i].w:Infinity);
  let best=null,bestW=Infinity;
  const go=(i,used,w,rs)=>{if(i==n){if(w<bestW){bestW=w;best=rs}return}
    for(let out=used;;){const r=leg(i,out);if(!r||w+r.w+least[i+1]>=bestW)return;
      go(i+1,r.once?new Set([...used,r.once]):used,w+r.w,[...rs,r]);if(!r.once)return;out=new Set([...out,r.once])}};
  go(0,cool,0,[]);from=f0;to=t0;
  if(!best){routes=[{none:1,nodes:[],legs:[]}];return}
  const legs=[],nodes=[pts[0]];
  best.forEach((r,i)=>{if(i<n-1&&r.legs.length)r.legs[r.legs.length-1].stopEnd=1;legs.push(...r.legs);nodes.push(...r.nodes.slice(1))});
  routes=[{nodes,legs,total:legs.reduce((s,l)=>s+l.t,0),fare:legs.reduce((s,l)=>s+l.cost,0),w:bestW,stops:pts.slice(1,-1)}]}
function solve(){routes=[];ri=0;const vs=vias.filter(v=>v!=null);if(vs.length&&from!=null&&to!=null){solveChain([from,...vs,to]);return}
  if(from==null||to==null||from==to)return;
  const cands=[];const sig=r=>r.legs.map(l=>l.kind[0]+[l.a,...(l.via||[]),l.b].join(">")).join("|");
  const AV=avoid.size?avoid:null,tryOpt=o=>{const r=route({...o,ex:AV,used:cool});if(r){if(AV)r.ex=noFrom(AV);cands.push(r)}};
  tryOpt({tele:1,ride:1});tryOpt({tele:0,ride:1});tryOpt({tele:1,ride:0});tryOpt({tele:0,ride:0});
  if(cands[0])for(const l of cands[0].legs.slice(0,3))tryOpt({tele:1,ride:1,ban:new Set([l.a+">"+l.b])});
  cands.sort((a,b)=>Math.abs(wt(a)-wt(b))<=1?a.fare-b.fare:wt(a)-wt(b));
  // cheaper ways, one search per exchange rate (often all the same route)
  const cheaps=[];if(cands[0])for(const k of CHEAP_W){const c=route({tele:1,ride:1,ex:AV,used:cool,cheap:k});if(c&&!cheaps.some(p=>sig(p)==sig(c))){if(AV)c.ex=noFrom(AV);cheaps.push(c)}}
  // a cheaper route about as quick as the fastest (within NEAR) takes its place
  let best=cands[0];if(best){const tie=[...cands,...cheaps].filter(c=>c.fare<=best.fare-CHEAP_MIN&&c.total<=best.total+NEAR&&wt(c)<=wt(best)+NEAR).sort((a,b)=>a.fare-b.fare||wt(a)-wt(b))[0];if(tie)best=tie}
  if(best)routes.push(best);
  // then the best route for a character missing a flight path the fastest one relies on (stops and landings along
  // the way, not where you start or end), one each, in the order you'd reach them
  if(best){const need=[];for(const l of best.legs)if(l.kind=="fly")for(const id of [...(l.via||[]),l.b])if(id!=from&&id!=to&&N[id].fp&&!CAPITAL.has(id)&&!need.includes(id))need.push(id);
    for(const id of need){if(routes.length>=3)break;const ex=new Set([...avoid,id]),r=dijkstra(graph({tele:1,ride:1,ex,used:cool}));
      if(r&&!routes.some(p=>sig(p)==sig(r))){r.ex=noFrom(ex);r.why=`If you don't have ${N[id].name}`;routes.push(r)}}}
  // the cheaper way worth taking that saves the most, second in the list
  if(best){const c=cheaps.filter(c=>worthIt(c,best)).sort((a,b)=>a.fare-b.fare||a.total-b.total)[0];
    if(c){const k=routes.findIndex(p=>sig(p)==sig(c));
      // already listed (often an "If you don't have" backup): that one becomes the cheaper card, moved up to second
      const r=k>0?routes.splice(k,1)[0]:k<0?c:null;if(r){if(AV&&!r.ex)r.ex=noFrom(AV);r.cheap=best.fare-r.fare;routes.splice(1,0,r);routes.length=Math.min(routes.length,3)}}}
  // and the plain booking, the one the game makes if you just pick the destination, if there's room
  const one=fly(from)&&fly(to)&&flights(noFrom(avoid)||undefined).find(f=>f.a==from&&f.b==to);
  const plain=one&&{nodes:[from,...one.via,to],legs:[{a:from,b:to,kind:"fly",label:"",cost:one.cost,t:one.t+8,via:one.via}],total:one.t+8,fare:one.cost,ex:noFrom(avoid)};
  if(plain&&routes.length<3&&!routes.some(p=>sig(p)==sig(plain)))routes.push(plain);
  // the fastest is also the cheapest (often the hearthstone, which is free) when every other way shown costs at least
  // 1 silver more (CHEAP_MIN; any amount more if it's free) and the cheaper-route search found nothing for less: then it
  // wears both badges
  if(best&&routes.length>1&&routes.every((r,i)=>i==0||r.fare>=best.fare+(best.fare?CHEAP_MIN:1))&&cheaps.every(c=>c.fare>=best.fare))best.cheapest=1;
  if(!routes.length)routes=[{none:1,nodes:[],legs:[]}]}
// each flight leg is one booking with the stops the game will fly; a booking right after another means landing first
function steps(r){return r.legs.map((l,i)=>({...l,via:l.via||[],rebook:l.kind=="fly"&&i>0&&r.legs[i-1].kind=="fly"&&!r.legs[i-1].stopEnd}))}

// ---- card ----
function renderRoutes(){const box=$("routes");
  if(from==null||to==null){box.innerHTML=`<p class="empty">${from==null?"Choose where you're starting, or "+(phone.matches?"tap":"click")+" a flight point on the map.":"Now choose a destination."}</p>`;return}
  if(!routes.length){box.innerHTML=`<p class="empty">You're already there.</p>`;return}
  // flight points left out of this trip, each with a ✕ to put it back
  // and items on cooldown, the same way
  const X=`<svg viewBox="0 0 12 12" width="10" height="10" aria-hidden="true"><path d="M2 2l8 8M10 2l-8 8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`;
  const chips=(avoid.size?`<div class="avoid" role="group" aria-label="Flight points left out of this trip"><span class="avl">Not learned:</span>${[...avoid].map(id=>`<button class="chip" data-un="${id}" aria-label="I have ${esc(N[id].name)} after all"><span>${esc(N[id].name)}</span>${X}</button>`).join("")}</div>`:"")+
    (cool.size?`<div class="avoid" role="group" aria-label="Left out of this trip: on cooldown"><span class="avl">On cooldown:</span>${[...cool].map(l=>`<button class="chip" data-uc="${esc(l)}" aria-label="${esc(l)} is ready after all"><span>${esc(l.split(/: | - /)[0])}</span>${X}</button>`).join("")}</div>`:"");
  const wire=()=>{box.querySelectorAll("[data-nl]").forEach(b=>b.onclick=e=>{e.stopPropagation();nlOpen=!nlOpen;renderRoutes();const t=box.querySelector("[data-nl]");if(t)t.focus({preventScroll:true})});
  box.querySelectorAll("[data-no],[data-un],[data-cd],[data-uc]").forEach(b=>b.onclick=e=>{e.stopPropagation();const d=b.dataset,add=d.no!=null||d.cd!=null;
      if(d.no!=null)avoid.add(+d.no);else if(d.un!=null)avoid.delete(+d.un);else if(d.cd!=null)cool.add(d.cd);else cool.delete(d.uc);update(true);
      // keep the keyboard where it was: on the new chip, or back on the panel after one is removed
      const f=add?box.querySelector(d.no!=null?`[data-un="${d.no}"]`:`[data-uc="${CSS.escape(d.cd)}"]`):box.querySelector("[data-un],[data-uc]")||box.querySelector("[data-no],[data-cd]");if(f)f.focus({preventScroll:true})})};
  if(routes[0].none){box.innerHTML=chips+`<p class="empty">No route found between these two${avoid.size?" without "+[...avoid].map(id=>esc(N[id].name)).join(", "):""}.</p>`;wire();return}
  const nm=id=>esc(N[id].name);
  // a destination with its zone, as the game names it: "Booty Bay, Stranglethorn"
  const nz=id=>{const o=N[id];return `<b>${esc(o.name)}</b>${o.zone&&o.zone!=o.name?`<span class="dz">, ${esc(o.zone)}</span>`:""}`};
  const rebooks=r=>steps(r).some(s=>s.rebook);
  // colored badges tell the fastest and the cheaper way apart at a glance: a clock in the faction's color, a coin in green.
  // A fastest route that's also the cheapest wears both, the coin one saying "Cheapest" (nothing cheaper to save against)
  const CLK=`<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.3" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M8 4.5V8l2.4 1.6" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round"/></svg>`;
  const why=routes.map((r,i)=>i==0?(routes.length>1?(r.cheapest?`<span class="badges"><span class="badge fast">${CLK}Fastest</span><span class="badge cheap"><img src="icons/coin-silver.png" alt="">Cheapest</span></span>`:`<span class="badge fast">${CLK}Fastest</span>`):""):r.cheap?`<span class="badge cheap"><img src="icons/coin-silver.png" alt="">Cheaper</span><span class="saves">saves ${money(r.cheap)}</span>`:r.why||(r.legs.length==1&&r.legs[0].kind=="fly"&&!(r.legs[0].via||[]).length&&routes.some(rebooks)?"one flight":""));
  box.innerHTML=routes.map((r,i)=>{const st=steps(r);
    // Google Maps-style row: main way of travel, a name, why you'd pick it, then time and cost on the right
    // name a route by its stops that the other routes don't share, so two options never read the same
    const shared=id=>routes.length>1&&routes.every(o=>o.nodes.includes(id)),own=r.nodes.slice(1,-1).filter(id=>!shared(id));
    const mid=(own.length?own:r.nodes.slice(1,-1)).map(nm),main=st.reduce((m,s)=>s.t>m.t?s:m,st[0]);
    const name=r.stops?`Stops at ${r.stops.map(nm).join(", ")}`:mid.length?`via ${mid.slice(0,2).join(", ")}${mid.length>2?"…":""}`:main.kind=="fly"?(main.via&&main.via.length?`One flight, ${main.via.length} stop${main.via.length>1?"s":""}`:"Direct flight"):esc(main.label=="portal"?"Portal":main.label||"Ride");
    const sum=`<div class="rhead"><span class="rmode">${icon(main)}</span><div class="rt"><div class="rname">${name}</div>${why[i]?`<div class="rwhy">${why[i]}</div>`:""}</div><div class="rnum"><b>${fmtTot(r.total)}</b>${r.fare?`<small>${money(r.fare)}</small>`:routes.some(o=>o.fare)?`<small>Free</small>`:""}</div></div>`;
    const one=st.length==1;
    // "Not learned?" on each flight point the trip flies to or through (not the start: you learn it there)
    const no=id=>id!=from&&N[id].fp&&!avoid.has(id)?`<button class="nofp" data-no="${id}" aria-label="I haven't learned ${esc(N[id].name)}">Not learned?</button>`:"";
    // the steps read from start to finish: the start with a ring, one number per step, the last number in the red
    // destination pin (like the From/To boxes and the map). A flight's stops fold into "via X, Y +N more";
    // "Not learned?" links stay hidden until "Haven't learned one of these?" is tapped (nlOpen), which also lists the stops.
    const n=st.length,more=v=>v.length?`<span class="vsum"> · via ${v.slice(0,2).map(nm).join(", ")}${v.length>2?` +${v.length-2} more`:""}</span>`:"";
    const badge=k=>k==n-1?`<span class="pin" aria-hidden="true"><b>${k+1}</b></span>`:`<span class="num">${k+1}</span>`;
    const show=i==ri&&!(one&&!(st[0].via||[]).length&&!(st[0].kind=="fly"&&no(st[0].b))&&!COOL.includes(st[0].label));
    const body=show?st.map((s,k)=>`<li>${badge(k)}<div><span class="sic k-${kindOf(s)}">${icon(s)}</span>${
      s.kind=="fly"?`Fly to ${nz(s.b)}${no(s.b)}${s.via.length?`<ul class="hops" aria-label="Flies through">${s.via.map(v=>`<li>${nm(v)}${no(v)}</li>`).join("")}</ul>`:""}<div class="t">${fmtT(s.t)}${s.rebook?" · new flight":""}${more(s.via)}</div>`:
      s.kind=="ride"?`${s.label} to ${nz(s.b)}<div class="t">5 min${s.route==LOOP?" · one-way loop":""}</div>`:
      s.kind=="tele"?(s.label==TRANSPONDER?`Teleporter to ${nz(s.b)}<div class="t">&lt;1 min</div>`:`${esc(s.label)}${s.label=="Hearthstone"?` to ${nz(s.b)}`:""}<div class="t">10 sec cast${COOL.includes(s.label)?` · <button class="nofp" data-cd="${esc(s.label)}" aria-label="${esc(s.label)} is on cooldown">On cooldown?</button>`:""}</div>`):
      `${s.label=="portal"?"Take the portal":"Run"} to ${nz(s.b)}<div class="t">${fmtT(s.t)}</div>`}</div></li>${s.stopEnd?`<li class="stopmark"><span class="smk"></span><div>Stop at ${nz(s.b)}</div></li>`:""}`).join(""):"";
    const nls=show&&/data-no=/.test(body);
    const list=show?`<ol class="steps${nls&&nlOpen?" nlopen":""}"><li class="start"><span class="ring"></span><div>${nz(from)}</div></li>${body}</ol>${nls?`<button class="nltog" data-nl aria-expanded="${nlOpen}">${nlOpen?"Done":"Haven’t learned one of these?"}</button>`:""}`:"";
    return `<div class="rcard" data-r="${i}" ${i==ri?'aria-current="true"':'role="button" tabindex="0"'}>${sum}${list}</div>`}).join("");
  if(chips)box.insertAdjacentHTML("afterbegin",chips);wire();
  box.querySelectorAll('.rcard[data-r]').forEach(el=>{const go=()=>{const i=+el.dataset.r;if(i!=ri){ri=i;renderRoutes();fitRoute();draw()}};el.onclick=go;el.onkeydown=e=>{if(e.key=="Enter"||e.key==" "){e.preventDefault();go()}}})}

function charSummary(){const hs=ch.hearth[fac],p=[];if(hs!=null&&N[hs]&&N[hs].f.has(fac))p.push("Hearth: "+N[hs].name);
  if(ch.mage)p.push("Mage "+ch.mage);if(ch.druid)p.push("Druid");if(ch.gadget)p.push("Gadgetzan");if(ch.ever)p.push("Everlook");if(ch.gnome&&fac=="H")p.push("Gnomeregan");
  $("charSum").textContent=p.length?p.join(" · "):"Hearthstone, class teleports, engineering";
  $("cpSum").textContent=p.filter(x=>!x.startsWith("Hearth:")).join(" · ")||"Mage, Druid, Engineering"+(fac=="H"?", quest teleporter":"")}
const hearthList=q=>{q=(q||"").trim().toLowerCase();const seen=new Set(),qt=tight(norm(q));akaOf=new Map();
  const nick=o=>{const k=nickOf(o,qt);if(k)akaOf.set(o.id,k.name);return k};
  return Object.values(N).filter(o=>(o.fp||o.town)&&o.f.has(fac)&&!o.druid&&o.id!=-110).sort((a,b)=>a.name.localeCompare(b.name))
   .filter(o=>!seen.has(o.name)&&seen.add(o.name)).filter(o=>!q||o.name.toLowerCase().includes(q)||o.zone.toLowerCase().includes(q)||nick(o))
   .sort((a,b)=>(facOf(a)=="B")-(facOf(b)=="B"))};
function fillHearth(){$("hLegend").innerHTML=`<span><i style="background:var(--${fac})"></i>${FACN[fac]} only</span><span><i class="fB"></i>Both factions</span>`}
function syncChar(){fillHearth();document.querySelectorAll('[data-m]').forEach(b=>b.setAttribute("aria-pressed",+b.dataset.m==ch.mage));mageHint();$("druid").checked=ch.druid;$("gnome").checked=ch.gnome;$("questTp").hidden=fac!="H";$("gadget").checked=ch.gadget;$("ever").checked=ch.ever;charSummary()}

// ---- search boxes ----
// the names players actually type for dungeons and raids. A search that matches one of these finds the instance,
// and the list shows which nickname matched. Spelling, case, spaces and apostrophes don't matter ("van cleef", "VanCleef")
const ALIAS={
  [-201]:["SFK","Shadowfang"],[-202]:["Stocks","Stockades","Stormwind Stockade"],[-203]:["VC","Van Cleef","VanCleef","DM","Deadmines"],
  [-204]:["WC"],[-205]:["RFK","Kraul"],[-206]:["BFD"],[-207]:["Uld","Ulda"],[-208]:["Gnomer","Gnome"],
  [-209]:["ST","Temple of Atal'Hakkar","Atal'Hakkar","Sunken"],[-210]:["RFD","Downs"],
  [-211]:["SM","SM GY","SM Lib","SM Arm","SM Cath","Scarlet","Graveyard","Library","Armory","Cathedral"],[-212]:["ZF","Zul Farrak"],
  [-213]:["LBRS","BRS","Blackrock Spire","Lower Spire"],[-214]:["UBRS","BRS","Blackrock Spire","Upper Spire","Rend"],
  [-217]:["BRD","Blackrock Depths","Emperor"],[-219]:["Scholo","Sholo","Scholomance"],[-221]:["Strat","Strath","Baron","Live Strat","UD Strat"],
  [-222]:["Mara","Princess"],[-223]:["RFC"],[-224]:["DM","DME","DMW","DMN","DM East","DM West","DM North","Tribute"],
  [-215]:["MC","Rag","Ragnaros"],[-216]:["BWL","Nef","Nefarian"],[-218]:["Ony","Onyxia"],[-220]:["ZG","Hakkar"],
  [-225]:["AQ20","AQ 20","RAQ","Ruins of AQ"],[-226]:["AQ40","AQ 40","TAQ","Temple of AQ","C'Thun"],
  [-236]:["Hyjal","Mount Hyjal raid"],[-237]:["Barrow Deeps","Barrow","Barrows"],[-238]:["Barrow Deeps","Barrow","Barrows"]};
// the same for cities, towns and zones, by name: only ones players commonly use, and each for one place alone (none is
// also a dungeon nickname above, so no ST for Stonetalon; and none that could be two places, such as DS for Darkshire or
// Darkshore). The route tests check that
const TOWNNICK={"Stormwind":["SW","Stormwind City"],"Ironforge":["IF"],"Darnassus":["Darn"],"Orgrimmar":["OG","Org"],"Thunder Bluff":["TB"],"Undercity":["UC"],
  "Booty Bay":["BB"],"Gadgetzan":["GZ","Gads","Gadget"],"Crossroads":["XR","Xroads","X-Roads"],"Southshore":["SS"],"Tarren Mill":["TM"],"Stonetalon Peak":["STP"]};
const ZONENICK=[[["Stranglethorn","Stranglethorn Vale"],["STV","Stranglethorn Vale"]],[["Eastern Plaguelands"],["EPL"]],[["Western Plaguelands"],["WPL"]],
  [["Swamp of Sorrows"],["SoS"]],[["Stonetalon Mountains"],["STM"]],[["Blackrock Mountain"],["BRM"]],
  // zones the game's flight list shortens: their full names work too
  [["Elwynn","Elwynn Forest"],["Elwynn Forest"]],[["Tirisfal","Tirisfal Glades"],["Tirisfal Glades"]],[["Hillsbrad"],["Hillsbrad Foothills"]],[["Redridge"],["Redridge Mountains"]],[["Arathi"],["Arathi Highlands"]]];
const norm=s=>s.toLowerCase().replace(/[’‘'`]/g,"").replace(/[^a-z0-9]+/g," ").trim(),tight=s=>s.replace(/ /g,"");
const ALIASN={};for(const id in ALIAS)ALIASN[id]=ALIAS[id].map(a=>[a,tight(norm(a))]);
// a place's own nicknames, then its zone's: [nickname, as typed]
const NICKN={};for(const id in N){const o=N[id],t=a=>[a,tight(norm(a))],z=ZONENICK.find(x=>x[0].includes(o.zone));NICKN[id]={town:o.inst?[]:(TOWNNICK[o.name]||[]).map(t),zone:z?z[1].map(t):[]}}
// the city or zone nickname a search matches: typed in full, or from its third letter on ("st" is Sunken Temple, not STV)
const nickOf=(o,qt)=>{const hit=l=>l.find(a=>a[1]==qt)||(qt.length>2&&l.find(a=>a[1].startsWith(qt)))||null,k=NICKN[o.id],a=hit(k.town)||hit(k.zone);
  return a&&{name:a[0],full:a[1]==qt}};
let akaOf=new Map(); // node id -> the nickname that matched in the last search (shown in the list)
// score: -1 a nickname typed in full, 0 the name starts with it, 1 inside the name or the start of a nickname, 2 the zone
const searchList=q=>{q=norm(q);const qt=tight(q),seen=new Set();akaOf=new Map();
  const sc=o=>{if(!q)return 0;const n=norm(o.name),z=norm(o.zone),al=ALIASN[o.id]||[];
    const inName=n.includes(q)||(qt.length>3&&tight(n).includes(qt)); // the nickname is only shown when the name itself doesn't match
    const full=al.find(a=>a[1]==qt);if(full){if(!inName)akaOf.set(o.id,full[0]);return -1}
    const own=NICKN[o.id].town.find(a=>a[1]==qt);if(own){if(!inName)akaOf.set(o.id,own[0]);return -1} // "org": Orgrimmar, whatever else has it in its name
    if(n.startsWith(q)||n.replace(/^the /,"").startsWith(q))return 0;if(inName)return 1;
    const part=qt.length>1&&al.find(a=>a[1].startsWith(qt));if(part){akaOf.set(o.id,part[0]);return 1}
    const nk=nickOf(o,qt),inZone=z.includes(q);if(nk){if(!inZone)akaOf.set(o.id,nk.name);return nk.full?-1:1}
    return inZone?2:9};
  const S={};for(const o of Object.values(N))if(o.f.has(fac))S[o.id]=sc(o);
  // a category holding a nickname typed in full ("st", "dm", "mc") moves to the top, so it isn't buried under towns
  const top=new Set(Object.keys(S).filter(id=>S[id]==-1).map(id=>catOf(N[id]))),co=o=>CATO[catOf(o)]-(top.has(catOf(o))?100:0);
  return Object.values(N).filter(o=>o.f.has(fac)&&S[o.id]<9).sort((a,b)=>co(a)-co(b)||S[a.id]-S[b.id]||a.name.localeCompare(b.name))
    .filter(o=>{const k=o.name+o.zone;if(seen.has(k))return false;seen.add(k);return true})};
// a search box with a dropdown. Opening it always shows the whole list (current choice marked); typing narrows it.
function combo(inp,ul,xb,set,cur,listFn=searchList,alwaysGroup=false){let items=[],act=0,mouseFocus=false;
  const li=(o,i,c)=>`<li role="option" id="${ul.id}-${i}" aria-selected="false" data-i="${i}" data-c="${catOf(o)}"${c?' class="cur"':""}><span class="nm">${o.inst?`<img class="ric" src="icons/${o.raid?"raid":"dungeon"}.png" alt="">`:""}${esc(o.name)}<span class="zn">, ${esc(o.zone)}</span>${akaOf.has(o.id)?`<span class="aka">“${esc(akaOf.get(o.id))}”</span>`:""}</span>${o.inst?`<small>${o.lv}</small>`:o.dock?"<small>dock</small>":""}</li>`;
  const mark=()=>ul.querySelectorAll("li[data-i]").forEach((li,i)=>li.setAttribute("aria-selected",i==act));
  const show=all=>{const q=all?"":inp.value;items=listFn(q);const c=cur(),grp=true;let h="",g=null;
    act=Math.max(0,items.findIndex(o=>c!=null&&(o.id==c||(o.name==N[c].name&&o.zone==N[c].zone))));if(q.trim())act=0;
    items.forEach((o,i)=>{const k=catOf(o);if(grp&&k!=g){g=k;h+=`<li class="gh" role="presentation">${k=="B"?"Both factions":CATN[k]}</li>`}h+=li(o,i,c!=null&&o.id==c)});
    if(!items.length)h=`<li class="empty" role="presentation">No match for “${esc(inp.value)}”</li>`;
    ul.innerHTML=h;ul.hidden=false;inp.setAttribute("aria-expanded","true");mark();
    const sel=ul.querySelector(`li[data-i="${act}"]`);ul.scrollTop=sel&&!q.trim()?Math.max(0,sel.offsetTop-ul.clientHeight/2+sel.offsetHeight/2):0};
  const hide=()=>{ul.hidden=true;inp.setAttribute("aria-expanded","false")};
  const pick=i=>{const o=items[i];if(!o)return;hide();inp.blur();set(o.id)};
  inp.addEventListener("mousedown",()=>{if(document.activeElement!=inp)mouseFocus=true});
  inp.addEventListener("mouseup",e=>{if(mouseFocus){e.preventDefault();mouseFocus=false}}); // keep the text selected so typing replaces it
  inp.addEventListener("focus",()=>{inp.select();show(true)});inp.addEventListener("input",()=>show(false));
  inp.addEventListener("click",()=>{if(ul.hidden)show(true)});
  inp.addEventListener("keydown",e=>{if(ul.hidden&&e.key=="ArrowDown"){show(true);return}
    if((e.key=="ArrowDown"||e.key=="ArrowUp")&&items.length){e.preventDefault();act=(act+(e.key=="ArrowDown"?1:-1)+items.length)%items.length;mark();ul.querySelector(`li[data-i="${act}"]`).scrollIntoView({block:"nearest"})}
    else if(e.key=="Enter"){e.preventDefault();pick(act)}else if(e.key=="Escape"){hide();inp.blur()}});
  ul.addEventListener("mousedown",e=>{e.preventDefault();const li=e.target.closest("li[data-i]");if(li)pick(+li.dataset.i)});
  inp.addEventListener("blur",()=>setTimeout(()=>{hide();syncInputs()},120));
  // X just clears the field; the list opens when you click into it
  xb.onclick=()=>{hide();inp.blur();inp.value="";set(null)}}
function syncInputs(){$("stops").querySelectorAll(".stop.via input").forEach((inp,i)=>{const v=vias[i];if(document.activeElement!=inp)inp.value=v!=null&&N[v]?N[v].name:"";const fd=inp.parentNode;if(v!=null&&N[v])fd.dataset.f=catOf(N[v]);else delete fd.dataset.f});const hs=ch.hearth[fac],hv=hs!=null&&N[hs]&&N[hs].f.has(fac)?hs:null;
  [["fromIn","xFrom",from],["toIn","xTo",to],["hearthIn","xHearth",hv]].forEach(([i,x,v])=>{const inp=$(i);if(document.activeElement!=inp)inp.value=v!=null?N[v].name:""; // never overwrite what's being typed
$(x).hidden=v==null;
    const fd=inp.parentNode;if(v!=null){fd.dataset.f=catOf(N[v]);fd.title=CATN[catOf(N[v])]}else{delete fd.dataset.f;fd.removeAttribute("title")}})}
const setFrom=id=>{from=id;popId=null;sheet("peek");update(true)},
  // a place picked in the search box is the destination; the panel opens and asks where you're starting
  setTo=id=>{const was=document.body.classList.contains("search");to=id;popId=null;sheet("peek");update(true);if(was&&to!=null&&from==null){fit([to]);draw();setTimeout(()=>$("fromIn").focus(),140)}};
// stop rows between From and To ("Add stop"), visited in order
function renderVias(){const box=$("stops"),toRow=$("toIn").closest(".stop");box.querySelectorAll(".stop.via").forEach(r=>r.remove());
  vias.forEach((v,i)=>{const row=document.createElement("div");row.className="stop via";
    row.innerHTML=`<button class="grip" aria-label="Reorder (drag, or use arrow keys)"><svg viewBox="0 0 10 16" fill="currentColor"><circle cx="2" cy="2" r="1.6"/><circle cx="8" cy="2" r="1.6"/><circle cx="2" cy="8" r="1.6"/><circle cx="8" cy="8" r="1.6"/><circle cx="2" cy="14" r="1.6"/><circle cx="8" cy="14" r="1.6"/></svg></button><span class="slot"><i class="vo"></i></span><div class="field via"><input placeholder="Choose a stop" autocomplete="off" role="combobox" aria-label="Stop ${i+1}" aria-expanded="false" aria-controls="sgV${i}"><button class="x" aria-label="Remove stop">×</button><ul class="sugg" id="sgV${i}" role="listbox" hidden></ul></div>`;
    box.insertBefore(row,toRow);const inp=row.querySelector("input");inp.value=v!=null&&N[v]?N[v].name:"";
    combo(inp,row.querySelector("ul"),row.querySelector(".x"),id=>setVia(i,id),()=>vias[i])});
  box.classList.toggle("hasvia",vias.length>0)}
function setVia(i,id){popId=null;if(id==null){vias.splice(i,1);renderVias()}else vias[i]=id;update(true)}
$("addStop").onclick=()=>{if(vias.length>=3)return;vias.push(null);renderVias();update(false);const ins=$("stops").querySelectorAll(".stop.via input");ins[ins.length-1].focus()};
combo($("fromIn"),$("sgFrom"),$("xFrom"),setFrom,()=>from);combo($("toIn"),$("sgTo"),$("xTo"),setTo,()=>to);
const setHearth=id=>{ch.hearth[fac]=id;save();update(true)};
combo($("hearthIn"),$("sgHearth"),$("xHearth"),setHearth,()=>ch.hearth[fac],hearthList,true);

// ---- popover for a clicked point ----
function openPop(id){popId=id;hideTip();const o=N[id];const out=EDG.filter(e=>e[0]==id&&fly(e[0])&&fly(e[1])).sort((a,b)=>secs(a)-secs(b));
  const canH=(o.fp||o.town)&&o.f.has(fac)&&!o.druid,isH=ch.hearth[fac]==id,r=o.inst?[]:rideCount(id);
  $("pop").innerHTML=`${tipHead(id,1)}
   <div class="row"><button class="btn" id="pFrom">Start here</button><button class="btn pri" id="pTo">Go here</button></div>
   ${canH?`<button class="linkbtn hset" id="pHearth">${isH?"✓ Your hearthstone is set here":"Set my hearthstone here"}</button>`:""}
   ${out.length?`<details><summary>Direct flights (${out.length})</summary><table>${out.map(e=>`<tr><td>${esc(N[e[1]].name)}</td><td class="n">${fmtT(secs(e))}</td><td class="n">${money(e[2])}</td></tr>`).join("")}</table></details>`:""}
   ${r.length?`<div class="tg pRide">Also ${r.join(" · ")} from here</div>`:""}`;
  $("pop").hidden=false;$("pFrom").onclick=()=>setFrom(id);$("pTo").onclick=()=>setTo(id);if(canH)$("pHearth").onclick=()=>{setHearth(isH?null:id);openPop(id)};draw()}
function closePop(){if(popId!=null){popId=null;$("pop").hidden=true;draw()}}
function placePop(){if(popId==null)return;const o=N[popId],p=$("pop");const m=svg.getScreenCTM();if(!m)return;const pt=svg.createSVGPoint();pt.x=o.x;pt.y=o.y;const sp=pt.matrixTransform(m);
  let x=sp.x+14,y=sp.y+14;const w=p.offsetWidth||260,h=p.offsetHeight||140;if(x+w>innerWidth-8)x=sp.x-w-14;if(y+h>innerHeight-8)y=sp.y-h-14;p.style.left=Math.max(8,x)+"px";p.style.top=Math.max(8,y)+"px"}

// ---- view ----
const fit=ids=>{const r=screenBox();const xs=ids.map(n=>N[n].x),ys=ids.map(n=>N[n].y);
  const card=document.querySelector(".card").getBoundingClientRect();const narrow=innerWidth<=700;
  let x0=Math.min(...xs)-120,x1=Math.max(...xs)+120,y0=Math.min(...ys)-90,y1=Math.max(...ys)+90;let w=Math.max(x1-x0,500),h=Math.max(y1-y0,340);
  // leave room for the card
  const freeW=narrow?r.width-56:r.width-card.right-16,freeH=narrow?r.height-sheetH():r.height;/* (phones: clear of the zoom buttons) */
  const asp=freeW/freeH||1.4;if(w/h<asp)w=h*asp;else h=w/asp;const sc=w/freeW;const W2=r.width*sc,H2=r.height*sc;
  const cx=(x0+x1)/2,cy=(y0+y1)/2;const fcx=narrow?freeW/2:card.right+16+freeW/2,fcy=narrow?(r.height-sheetH())/2:r.height/2;
  vb={x:cx-fcx*sc,y:cy-fcy*sc,w:W2,h:H2};setVB();fitW=vb.w};/* a route can need more room than the starting view */
const fitRoute=()=>{const r=routes[ri];if(r&&r.nodes&&r.nodes.length)fit(r.nodes)};
// the starting view fits the land and its flight points (not the whole parchment and its frame), and it's as far
// out as zooming goes
let homeW=MW,fitW=0;const maxW=()=>Math.max(homeW,fitW);
const FILL=true;
const homeView=()=>{const r=screenBox();const wide=document.body.classList.contains("search")&&innerWidth>700;const narrow=innerWidth<=700;
  // with room for it, both continents open to the right of the panel, also while it's still the small search box: it
  // grows into the panel once a place is chosen, and the land is already clear of it. The sea goes on past the sheet there
  const beside=!narrow&&innerWidth>=1200&&r.height<=r.width*1.1;
  const card=beside?{right:PANEL}:wide?{right:-8}:document.querySelector(".card").getBoundingClientRect();
  // phones and upright tablets open on your faction's home continent (Alliance: Eastern Kingdoms, Horde: Kalimdor),
  // and the map always fills the screen; bigger screens show all the land
  // (Zephras Isle lies in the sky over the middle of the sheet, so it's left out of a continent's fit: it pulled the
  // Horde view off Kalimdor)
  const onIsle=o=>G.isle&&o.x>=G.isle[0]&&o.x<=G.isle[0]+G.isle[2]&&o.y>=G.isle[1]&&o.y<=G.isle[1]+G.isle[3];
  const half=o=>!onIsle(o)&&(fac=="A"?o.x>MW/2:o.x<MW/2);
  // tablets held upright too: their whole-land view is mostly the empty sea between the continents
  const tall=!narrow&&r.height>r.width*1.1;
  const pts=Object.values(N).filter(o=>(!narrow&&!tall)||!FILL||half(o));let x0=Math.min(...pts.map(o=>o.x)),x1=Math.max(...pts.map(o=>o.x)),y0=Math.min(...pts.map(o=>o.y)),y1=Math.max(...pts.map(o=>o.y));
  const m=60;x0-=m;x1+=m;y0-=m;y1+=m;
  if(beside){x0=Math.min(x0,315);x1=Math.max(x1,2715);y0=Math.min(y0,200);y1=Math.max(y1,1735)}/* coast to coast, with the islets off Lordaeron */
  const cw=x1-x0,chh=y1-y0;
  const pad=narrow?12:28;const freeW=(narrow?r.width:r.width-card.right-8)-pad*2,freeH=(narrow?r.height-sheetH():r.height)-pad*2;
  // fit the land, but never so far out that the desk shows past the parchment's edge: on squarer or smaller
  // screens that means trimming a little off the sides rather than showing the whole sheet
  // (on phones the whole land is shown even if that means some desk above and below the parchment)
  const fitS=Math.max(cw/freeW,chh/freeH),sc=beside||narrow&&!FILL?fitS:Math.min(fitS,MW/r.width,MH/r.height);const fcx=narrow?r.width/2:card.right+8+pad+freeW/2,fcy=narrow?(r.height-sheetH())/2:r.height/2+(beside?Math.min(37,Math.max(0,(r.height-chh/sc)/2-8)):0);/* (a little lower where there's room: the search box is at the top) */
  const w=r.width*sc,h=r.height*sc;let x=(x0+x1)/2-fcx*sc,y=(y0+y1)/2-fcy*sc;
  vb={x,y,w,h};setVB();homeW=vb.w;fitW=0};

// ---- phone layout: the panel is a bottom sheet. Pulled down ("peek") it shows From/To and the chosen route; pulled up
// ("full") it shows the steps, the other options and your character; pushed all the way down ("down") only the banner
// shows. Drag the banner, or tap it (down -> peek -> full -> peek), to switch.
const card=document.querySelector(".card"),phone=matchMedia("(max-width:700px)");
let sheetMode="peek",peekH=0;
const sheetH=()=>sheetMode=="full"?peekH:card.getBoundingClientRect().height;
shownFrac=()=>phone.matches?Math.max(.3,1-sheetH()/(mapBox().height||innerHeight)):1;
function measurePeek(){if(phone.matches&&sheetMode=="peek")peekH=card.getBoundingClientRect().height}
function sheet(m){sheetMode=m;const on=phone.matches;card.classList.toggle("peek",on&&m=="peek");card.classList.toggle("full",on&&m=="full");card.classList.toggle("down",on&&m=="down");
  document.body.classList.toggle("sheetfull",on&&m=="full");card.style.height="";if(on&&m=="peek")card.scrollTop=0;measurePeek()}
function syncSheet(){const ok=from!=null&&to!=null&&from!=to&&routes.length&&!routes[0].none,n=ok?routes.length-1:0;
  $("sheetMore").textContent=ok?(n?`Steps and ${n} more option${n>1?"s":""}`:"Steps and travel extras"):"Your character and travel extras";measurePeek()}

// the About table's name for a boat or zeppelin line: "Booty Bay - Ratchet" -> "Booty Bay ↔ Ratchet". The game's own
// names for a few lines don't say where they go ("Menethil Ships", "Orgrimmar Zepplins"), so those list their ends
const tName=r=>{if(r.includes(" - ")||!G.trans.some(t=>t[1]==r))return r.replace(/ - /g," ↔ ");const seen=[];
  for(const t of G.trans)if(t[1]==r&&N[t[3]]&&N[t[4]]){const s=[t[3],t[4]].map(id=>N[id].name).sort().join(" ↔ ");if(!seen.includes(s))seen.push(s)}
  return seen.join(", ")};
function renderStatic(){
  $("legend").innerHTML=`<span><i style="background:var(--${fac})"></i>${fac=="A"?"Alliance":"Horde"}</span><span><i class="fB"></i>Both factions</span><span><img class="lic" src="icons/dungeon.png" alt="">Dungeon</span><span><img class="lic" src="icons/raid.png" alt="">Raid</span><span><svg class="lnew" width="30" height="12" viewBox="0 0 30 12" aria-hidden="true"><line x1="1" y1="6" x2="21" y2="6" stroke="var(--new)" stroke-width="2.4" stroke-linecap="round"/><circle cx="23" cy="6" r="4.2" fill="#3a2a12" stroke="var(--new)" stroke-width="2"/></svg>New in Forever</span><span><img class="lic" src="icons/boat-m.png" alt="">Boat</span><span><img class="lic" src="icons/zeppelin-m.png" alt="">Zeppelin</span>`;
  const rows=[],seen=new Set();for(const t of [...G.trans,["Tram","Deeprun Tram","A"]]){if(seen.has(t[1]))continue;seen.add(t[1]);rows.push(t)}
  $("ttable").innerHTML=rows.map(t=>`<tr><td>${t[0]}${NEWR.has(t[1])?` <span class="badge" style="background:var(--new);color:#1b1b1b">New</span>`:""}</td><td>${esc(tName(t[1]))}${t[1]==LOOP?" (one-way loop: Menethil → Southshore → Auberdine → Menethil)":""}${t[0]=="Skyship"?" (Zephras Isle floats in Skywall; it's drawn north of the Maelstrom)":""}</td><td>${t[2]=="AH"?"Both":t[2]=="A"?"Alliance":"Horde"}</td></tr>`).join("")}
// a link names a place by its name; a dungeon or raid with more than one entrance (The Barrow Deeps) adds its zone
const lname=id=>{const o=N[id],b=slug(o.name).replace(/^-|-$/g,"");return o.inst&&Object.values(N).some(m=>m.inst&&m.id!=id&&m.name==o.name)?b+"-"+slug(o.zone).replace(/^-|-$/g,""):b};
const linkFor=()=>{const p=new URLSearchParams({f:fac});const sl=lname;if(from!=null)p.set("from",sl(from));if(to!=null)p.set("to",sl(to));vias.forEach(v=>{if(v!=null)p.append("via",sl(v))});avoid.forEach(v=>p.append("avoid",sl(v)));cool.forEach(l=>p.append("cd",slug(l).replace(/^-|-$/g,"")));return p.toString()};
const syncLink=()=>{const has=from!=null||to!=null;$("shareRow").hidden=!(from!=null&&to!=null);
  try{history.replaceState(null,"",has?"?"+linkFor():location.pathname)}catch(e){}};
// bigger screens open on one search box; it becomes the directions panel once a start or destination is chosen
const searchMode=()=>{const on=!phone.matches&&from==null&&to==null&&!vias.length;document.body.classList.toggle("search",on);
  $("toIn").placeholder=on?"Search a place or dungeon":"Choose destination";return on};
function update(refit){
  document.documentElement.dataset.fac=fac;searchMode();
  $("fA").setAttribute("aria-pressed",fac=="A");$("fH").setAttribute("aria-pressed",fac=="H");
  if(from!=null&&!vis(from))from=null;if(to!=null&&!vis(to))to=null;vias=vias.map(v=>v!=null&&!vis(v)?null:v);
  {const k=fac+tripKey();if(k!=avoidKey){avoid.clear();cool.clear();nlOpen=false;avoidKey=k}}
  $("addRow").hidden=!(from!=null&&to!=null&&vias.length<3);
  syncInputs();solve();renderRoutes();syncChar();renderStatic();
  if(popId!=null&&!vis(popId))closePop();
  syncSheet();
  if(refit)fitRoute();
  if(popId==null)$("pop").hidden=true;syncLink();draw()}

// ---- events ----
const pickFac=f=>{if(f==fac)return;fac=f;save();homeView();update(false)};/* switching faction shows the whole world */
// closing directions goes back to the search box and the whole world
$("closeDir").onclick=()=>{from=to=null;vias=[];renderVias();popId=null;searchMode();homeView();update(false)};
$("shareBtn").onclick=async()=>{const url=location.origin+location.pathname+"?"+linkFor(),lab=$("shareBtn").querySelector("span");
  let ok=false;try{await navigator.clipboard.writeText(url);ok=true}catch(e){try{const t=document.createElement("textarea");t.value=url;document.body.appendChild(t);t.select();ok=document.execCommand("copy");t.remove()}catch(e2){}}
  lab.textContent=ok?"Link copied":"Copy failed: "+url;setTimeout(()=>lab.textContent="Copy link to this route",2200)};
$("fA").onclick=()=>pickFac("A");$("fH").onclick=()=>pickFac("H");
const swapEnds=()=>{[from,to]=[to,from];if(vias.length){vias.reverse();renderVias()}sheet("peek");update(true)};
$("swap").onclick=swapEnds;
// drag to reorder (Google Maps style): drag any row (start, stops, destination) by its handle; the others make room.
// Arrow keys on a handle move that row up or down
(()=>{const box=$("stops");let st=null;
  const rowsNow=()=>[...box.querySelectorAll(".stop")];
  const move=(i,j)=>{if(i==j)return;const a=[from,...vias,to];const [x]=a.splice(i,1);a.splice(j,0,x);
    from=a[0];to=a[a.length-1];vias=a.slice(1,-1);renderVias();sheet("peek");update(true)};
  box.addEventListener("pointerdown",e=>{const g=e.target.closest(".grip");if(!g||e.button)return;e.preventDefault();
    const rows=rowsNow(),row=g.closest(".stop"),i=rows.indexOf(row);g.setPointerCapture(e.pointerId);
    st={row,rows,i,j:i,y0:e.clientY,step:rows[1].offsetTop-rows[0].offsetTop};row.classList.add("dragging");box.classList.add("dragging")});
  box.addEventListener("pointermove",e=>{if(!st)return;const n=st.rows.length;
    const dy=Math.max(-st.i*st.step-8,Math.min((n-1-st.i)*st.step+8,e.clientY-st.y0));st.row.style.transform=`translateY(${dy}px)`;
    const j=st.j=Math.max(0,Math.min(n-1,st.i+Math.round(dy/st.step)));
    st.rows.forEach((r,k)=>{if(r==st.row)return;const s=j>st.i&&k>st.i&&k<=j?-st.step:j<st.i&&k<st.i&&k>=j?st.step:0;r.style.transform=s?`translateY(${s}px)`:""})});
  const end=()=>{if(!st)return;const s=st;st=null;box.classList.remove("dragging");s.row.classList.remove("dragging");
    if(s.j==s.i){s.rows.forEach(r=>r.style.transform="");return}
    s.row.style.transform=`translateY(${(s.j-s.i)*s.step}px)`;
    setTimeout(()=>{box.classList.add("snap");s.rows.forEach(r=>r.style.transform="");move(s.i,s.j);
      requestAnimationFrame(()=>requestAnimationFrame(()=>box.classList.remove("snap")))},180)};
  box.addEventListener("pointerup",end);box.addEventListener("pointercancel",end);
  box.addEventListener("keydown",e=>{const g=e.target.closest(".grip");if(!g)return;const rows=rowsNow(),i=rows.indexOf(g.closest(".stop"));
    const j=e.key=="ArrowDown"?i+1:e.key=="ArrowUp"?i-1:-1;if(j<0||j>=rows.length)return;e.preventDefault();move(i,j);rowsNow()[j].querySelector(".grip").focus()})})();

document.querySelectorAll('[data-m]').forEach(b=>b.onclick=()=>{ch.mage=+b.dataset.m;save();update(true)});
$("druid").onchange=e=>{ch.druid=e.target.checked;save();update(true)};$("gnome").onchange=e=>{ch.gnome=e.target.checked;save();update(true)};$("gadget").onchange=e=>{ch.gadget=e.target.checked;save();update(true)};$("ever").onchange=e=>{ch.ever=e.target.checked;save();update(true)};
$("aboutBtn").onclick=()=>{$("about").hidden=false;$("aboutX").focus()};$("aboutX").onclick=()=>{$("about").hidden=true};
$("about").onclick=e=>{if(e.target.id=="about")$("about").hidden=true};
addEventListener("keydown",e=>{if(e.key=="Escape"){$("about").hidden=true;closePop()}});
let drag=null,moved=false,pinch=null;const touches=new Map();
const toSvg=(cx,cy)=>{const r=mapBox();const k=Math.max(vb.w/r.width,vb.h/r.height);const ox=(r.width*k-vb.w)/2,oy=(r.height*k-vb.h)/2;return[vb.x+(cx-r.left)*k-ox,vb.y+(cy-r.top)*k-oy,k]};
// the closest zoom: a view this many map units wide (about 520 yards, one minimap tile)
const MINW=35;
const zoomTo=(f,cx,cy)=>{const [x,y]=toSvg(cx,cy);const nw=Math.min(maxW(),Math.max(MINW,vb.w*f));const s=nw/vb.w;vb={x:x-(x-vb.x)*s,y:y-(y-vb.y)*s,w:nw,h:vb.h*s}};
const zoomAt=(f,cx,cy)=>{hideTip();zoomTo(f,cx,cy);setVB();draw()};
let wheelT=0;
svg.addEventListener("wheel",e=>{e.preventDefault();hideTip();liveStart();zoomTo(e.deltaY>0?1.15:1/1.15,e.clientX,e.clientY);liveShow();clearTimeout(wheelT);wheelT=setTimeout(liveEnd,180)},{passive:false});
// two fingers pinch to zoom around the point between them (and pan as they move)
const pinchAt=()=>{const [a,b]=[...touches.values()];return{d:Math.hypot(a.x-b.x,a.y-b.y)||1,x:(a.x+b.x)/2,y:(a.y+b.y)/2}};
// the tooltip box: shown beside the mouse (or the tapped icon on a phone), kept on screen
function showTip(key,html,x,y){const t=$("tip");if(tipKey!==key){t.innerHTML=html;tipKey=key}t.hidden=false;
  // (on a phone, kept above the sheet)
  const w=t.offsetWidth,h=t.offsetHeight,bot=phone.matches?Math.min(innerHeight,card.getBoundingClientRect().top):innerHeight;
  let l=x+16,tp=y+18;if(l+w>innerWidth-8)l=x-w-12;if(tp+h>bot-8)tp=y-h-12;
  t.style.left=Math.max(8,l)+"px";t.style.top=Math.max(8,tp)+"px"}
function hideTip(){if(tipKey!==null){tipKey=null;$("tip").hidden=true}}
function hoverAt(x,y){const t=document.elementFromPoint(x,y),g=t&&svg.contains(t)&&t.closest(".n,[data-d]");
  if(!g){hideTip();return}
  if(g.dataset.n!=null){const id=+g.dataset.n;if(id==popId||!N[id]){hideTip();return}showTip("n"+id,nodeTip(id),x,y)}
  else{const d=PIER_SHOWN[+g.dataset.d];if(!d){hideTip();return}showTip("d"+g.dataset.d,dockTip(d),x,y)}}
svg.addEventListener("pointerleave",e=>{if(e.pointerType=="mouse")hideTip()});
svg.addEventListener("pointerdown",e=>{hideTip();touches.set(e.pointerId,{x:e.clientX,y:e.clientY});svg.setPointerCapture(e.pointerId);
  if(touches.size==2){const m=pinchAt();const [x,y,k]=toSvg(m.x,m.y);pinch={d:m.d,x,y,k,vb:{...vb}};drag=null;moved=true;liveStart();return}
  if(touches.size>2)return;drag={x:e.clientX,y:e.clientY,vx:vb.x,vy:vb.y};moved=false});
svg.addEventListener("pointermove",e=>{
  if(e.pointerType=="mouse"&&!drag&&!pinch){const x=e.clientX,y=e.clientY;cancelAnimationFrame(tipRaf);tipRaf=requestAnimationFrame(()=>hoverAt(x,y))}
  if(touches.has(e.pointerId))touches.set(e.pointerId,{x:e.clientX,y:e.clientY});
  if(pinch&&touches.size>=2){const m=pinchAt(),r=mapBox();const nw=Math.min(maxW(),Math.max(MINW,pinch.vb.w*pinch.d/m.d)),s=nw/pinch.vb.w,k=pinch.k*s;
    vb={x:pinch.x-(m.x-r.left)*k,y:pinch.y-(m.y-r.top)*k,w:nw,h:pinch.vb.h*s};liveShow();return}
  if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4){moved=true;svg.classList.add("drag")}
  if(moved){liveStart();const [, ,k]=toSvg(0,0);vb.x=drag.vx-dx*k;vb.y=drag.vy-dy*k;liveShow()}});
const lift=e=>{touches.delete(e.pointerId);if(pinch){if(touches.size<2){pinch=null;drag=null;svg.classList.remove("drag");liveEnd()}return true}return false};
svg.addEventListener("pointercancel",e=>{lift(e);drag=null;svg.classList.remove("drag");liveEnd()});
svg.addEventListener("pointerup",e=>{if(lift(e)||(moved&&!drag))return;svg.classList.remove("drag");const wasDrag=moved;drag=null;if(wasDrag){liveEnd();return}
  const t=document.elementFromPoint(e.clientX,e.clientY);const g=t&&t.closest(".n");
  if(g){openPop(+g.dataset.n);return}
  // on a phone there's no hover: tapping a boat or zeppelin shows its box until the next tap
  const dk=t&&t.closest("[data-d]");closePop();
  if(dk&&e.pointerType!="mouse"&&PIER_SHOWN[+dk.dataset.d]){const r=dk.getBoundingClientRect();showTip("d"+dk.dataset.d,dockTip(PIER_SHOWN[+dk.dataset.d]),r.left+r.width*.7,r.top+r.height*.7)}
  else if(e.pointerType=="mouse")hoverAt(e.clientX,e.clientY)});
const center=()=>{const r=screenBox();return[r.left+r.width/2,r.top+r.height/2]};
$("zin").onclick=()=>zoomAt(1/1.4,...center());$("zout").onclick=()=>zoomAt(1.4,...center());$("zre").onclick=()=>{homeView();draw()};
const ro=new ResizeObserver(()=>draw());ro.observe(svg);
// shareable links: ?f=A&from=stormwind&to=ratchet opens that route. Names are matched within the faction
const fromLink=(()=>{try{const q=new URLSearchParams(location.search);const f=q.get("f");if(f!="A"&&f!="H")return false;
  const find=v=>{if(!v)return null;const c=Object.values(N).filter(o=>o.f.has(f)&&(lname(o.id)==v||slug(o.name).replace(/^-|-$/g,"")==v));return c.length?(c.find(o=>lname(o.id)==v)||c[0]).id:null};
  const a=find(q.get("from")),b=find(q.get("to"));if(a==null&&b==null)return false;fac=f;from=a;to=b;vias=q.getAll("via").map(find).filter(v=>v!=null).slice(0,3);
  avoid=new Set(q.getAll("avoid").map(find).filter(v=>v!=null&&N[v].fp));cool=new Set(q.getAll("cd").map(v=>COOL.find(l=>slug(l).replace(/^-|-$/g,"")==v)).filter(Boolean));avoidKey=fac+tripKey();return true}catch(e){return false}})();
$("cpTog").onclick=()=>{const t=$("cpTog");t.setAttribute("aria-expanded",t.getAttribute("aria-expanded")!="true")};
{const head=card.querySelector(".head");let s0=null,glideT=0;
  // (with the notch and home bar kept clear: the sheet stops below the status bar and its header stays above the home bar)
  const probe=document.createElement("div");probe.style.cssText="position:fixed;visibility:hidden;pointer-events:none;padding:var(--sat) 0 var(--sab)";document.body.append(probe);
  const safe=k=>parseFloat(getComputedStyle(probe)["padding-"+k])||0;
  const fullH=()=>innerHeight-64-safe("top"),headH=()=>head.offsetHeight+safe("bottom");
  // while it moves, the sheet is laid out once at full height and slid up and down (no layout on every frame)
  const lift=()=>{const h=card.getBoundingClientRect().height;clearTimeout(glideT);card.style.transition="";
    card.classList.remove("peek","down");card.classList.add("dragging");card.style.height=fullH()+"px";slide(h);return h};
  const slide=h=>{card.style.transform=`translateY(${fullH()-h}px)`};
  const glide=(m,from)=>{const h=from??lift(),to=m=="full"?fullH():m=="down"?headH():peekH;if(from==null)void card.offsetHeight;
    card.style.transition="transform .22s cubic-bezier(.2,.8,.2,1)";slide(to);
    glideT=setTimeout(()=>{card.style.transition="";card.style.transform="";card.classList.remove("dragging");sheet(m)},230)};
  head.addEventListener("pointerdown",e=>{if(!phone.matches||e.button||e.target.closest("button"))return;
    s0={y:e.clientY,h:card.getBoundingClientRect().height,moved:false};head.setPointerCapture(e.pointerId)});
  head.addEventListener("pointermove",e=>{if(!s0)return;const dy=e.clientY-s0.y;if(!s0.moved&&Math.abs(dy)<6)return;
    if(!s0.moved){s0.moved=true;s0.h=lift()}
    s0.cur=Math.max(headH(),Math.min(fullH(),s0.h-dy));slide(s0.cur)});
  const end=()=>{if(!s0)return;const st=s0;s0=null;
    if(!st.moved){glide(sheetMode=="peek"?"full":"peek");return}
    // settle on the nearest of the three heights
    const h=st.cur??st.h;glide(h>(peekH+fullH())/2?"full":h<(headH()+peekH)/2?"down":"peek",h)};
  head.addEventListener("pointerup",end);head.addEventListener("pointercancel",end);
  // with no route yet the button reads "Your character and travel extras": open those options too, not just the sheet
  $("sheetMore").onclick=()=>{if(!(from!=null&&to!=null&&from!=to&&routes.length&&!routes[0].none))openChar(true);glide("full")};
  $("routes").addEventListener("click",()=>{if(phone.matches&&sheetMode=="peek")sheet("full")});
  ["fromIn","toIn","hearthIn"].forEach(i=>$(i).addEventListener("focus",()=>{if(phone.matches&&sheetMode=="peek")sheet("full")}));
  const openChar=open=>{$("charTog").parentNode.classList.toggle("open",open);$("charTog").setAttribute("aria-expanded",open)};
  $("charTog").onclick=()=>openChar(!$("charTog").parentNode.classList.contains("open"));
  phone.addEventListener("change",()=>{margins();sheet("peek");searchMode();homeView();draw()})}
// the margins: large enough for most drags, small enough for a phone's graphics memory. Desktop has them too:
// without them, every drag past a few pixels re-set the view (and repainted the whole map) five times a second
const margins=()=>{OX=Math.round(innerWidth*(phone.matches?.4:.3));OY=Math.round(innerHeight*.3);
  Object.assign(svg.style,{left:-OX+"px",top:-OY+"px",width:`calc(100% + ${2*OX}px)`,height:`calc(100% + ${2*OY}px)`})};
margins();addEventListener("resize",()=>{const o=[OX,OY];margins();if(o[0]!=OX||o[1]!=OY){setVB();draw()}});
renderVias();sheet("peek");searchMode();homeView();
// a shared link opens zoomed to its route, clear of the panel, as if the places had been picked by hand
update(fromLink&&from!=null&&to!=null);
}
