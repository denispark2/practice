const fs=require("fs");const j=JSON.parse(fs.readFileSync("m.json"));const N={};for(const e of j.elements)if(e.type=="node")N[e.id]=[e.lat,e.lon];
const K=Math.cos(35.149*Math.PI/180)*111320,L=110940;const xy=p=>[(p[1]-126.9193)*K,(p[0]-35.1475)*L];const D=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const G={};const P={};const add=(a,b,w)=>{(G[a]=G[a]||[]).push([b,w]);(G[b]=G[b]||[]).push([a,w])};
// 광장 면(관계)의 테두리도 걸을 수 있음
const W={};for(const e of j.elements)if(e.type=='way')W[e.id]=e;
const walk=[];for(const e of Object.values(W)){const t=e.tags||{};if(t.highway&&!/motorway|trunk|construction|proposed/.test(t.highway)&&t.foot!='no'&&t.access!='private')walk.push(e.nodes)}
const sq=j.elements.find(e=>e.type=='relation'&&e.id==19102230);const rings=sq.members.filter(m=>m.type=='way'&&W[m.ref]);for(const m of rings)walk.push(W[m.ref].nodes);
for(const n of walk)for(let i=0;i<n.length;i++){if(!N[n[i]])continue;P[n[i]]=xy(N[n[i]]);if(i&&N[n[i-1]])add(n[i-1],n[i],D(xy(N[n[i-1]]),xy(N[n[i]])))}
const outer=[...new Set(rings.filter(m=>m.role=='outer').flatMap(m=>W[m.ref].nodes))];
P.PL=xy([35.1475,126.91935]);for(const n of outer)if(P[n])add('PL',n,D(P.PL,P[n]));
for(const n of outer)if(P[n])for(const k in P)if(k!=n&&k!="PL"&&D(P[n],P[k])<25)add(n,k,D(P[n],P[k]));
// 끊긴 보행로 잇기(12m 안)
{const ks=Object.keys(P);for(let i=0;i<ks.length;i++)for(let k=i+1;k<ks.length;k++){const d=D(P[ks[i]],P[ks[k]]);if(d<12)add(ks[i],ks[k],d*1.05)}}
// 가장 큰 연결 덩어리만
const seen={};let best=[];for(const s in G)if(!seen[s]){const q=[s];seen[s]=1;for(let i=0;i<q.length;i++)for(const[b]of G[q[i]])if(!seen[b]){seen[b]=1;q.push(String(b))}if(q.length>best.length)best=q}
const big=new Set(best.map(String));console.log('연결',best.length,'/',Object.keys(G).length,'광장',big.has('PL'),outer.length);
const near=p=>{let b,m=1e9;for(const n of big){const d=D(P[n],p);if(d<m){m=d;b=n}}return[b,m]};
function path(s,t){const d={[s]:0},pr={},done={};const q=[[0,s]];while(q.length){let k=0;for(let i=1;i<q.length;i++)if(q[i][0]<q[k][0])k=i;const[x,u]=q.splice(k,1)[0];if(done[u])continue;done[u]=1;if(u==t)break;for(const[v,w]of G[u])if(d[v]==null||x+w<d[v]){d[v]=x+w;pr[v]=u;q.push([x+w,String(v)])}}const r=[t];while(r[0]!=s)r.unshift(String(pr[r[0]]));return[d[t],r.map(n=>P[n])]}
const ST={고향보쌈칼국수:[35.1486125,126.922142,388,7],백미옥:[35.148115,126.9143032,687,11],송경솥밥:[35.150318,126.9254923,779,13],박순자녹두집:[35.151877,126.9163923,813,13],산수쌈밥:[35.1528788,126.9242274,905,15]};
const kid=xy([35.1456462,126.9196587]);const[kn,km]=near(kid);const out={kid,plaza:P.PL};const[l0,p0]=path(kn,'PL');out.leg=[kid,...p0];console.log('어린이문화원→광장',Math.round(l0+km),'m');
out.st={};for(const s in ST){const p=xy(ST[s]);const[n,m]=near(p);const[l,r]=path('PL',n);out.st[s]={p,r:[...r,p],m:Math.round(l+m)};const[a]=path(kn,n);console.log(s,'OSM',Math.round(l+m),'네이버',ST[s][2],'| 어린이문화원 바로',Math.round(a+m+km))}
for(const q of ["leg"])console.log(q,out.leg.map(p=>p.map(Math.round)+"").join(" "));for(const k in out.st)console.log(k,out.st[k].r.map(p=>p.map(Math.round)+"").join(" "));fs.writeFileSync('route.json',JSON.stringify(out));
