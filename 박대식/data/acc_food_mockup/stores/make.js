// 신희연 가게데이터(11.30~12.14) 133곳 + 좌표 + 걷는 길 → stores.json
// node data/acc_food_mockup/stores/make.js <팀 저장소 폴더>   (llm_local에서 실행)
const fs=require('fs'),H=__dirname+'/',T=process.argv[2]+'/신희연/',norm=s=>s.replace(/\s/g,'');
const PL=JSON.parse(fs.readFileSync(T+'project/tour-app/Data.gs','utf8').match(/var PLACES = (\[[\s\S]*?\]);\s*(\n|$)/)[1]);
const rec={};for(const b of fs.readFileSync(T+'research/storelist(출처).md','utf8').split(/<a id="p\d+"><\/a>/).slice(1)){const id=(b.match(/장소 ID: `(\d+)`/)||[])[1],c=b.match(/목적지 좌표: 위도 ([\d.]+), 경도 ([\d.]+)/),w=b.match(/추천 도보: (\d+)분 \/ ([\d,.]+)(k?m)/);if(id&&c)rec[id]={c:[+c[1],+c[2]],m:w&&(w[3]=='km'?Math.round(parseFloat(w[2])*1000):+w[2].replace(',',''))}}
const nv=JSON.parse(fs.readFileSync(H+'좌표_네이버장소_2026-12-15.json'));
const dir=T+'맛집추천/가게데이터/',parse=l=>{const o=[];let q=0,c='';for(const h of l){if(h=='"')q=!q;else if(h==','&&!q){o.push(c);c=''}else c+=h}o.push(c);return o};
const rows=fs.readFileSync(dir+fs.readdirSync(dir).find(f=>/stores/.test(f)),'utf8').replace(/^\uFEFF/,'').split(/\r?\n/).filter(Boolean).slice(1).map(parse);
// 2026-12-15에 더해진 25곳은 도보가 직선거리 추정치 (README). 1부 8곳은 추정 아님
const OLD=['행복담','목하식당','유미타코','소쿱','테넌트커피','코다','반가사유','오늘의샤브'];
// ── 걷는 길 (osm/route2.js와 같은 방법) ──
const j=JSON.parse(fs.readFileSync(H+'../osm/m.json'));const N={},W={};for(const e of j.elements){if(e.type=='node')N[e.id]=[e.lat,e.lon];if(e.type=='way')W[e.id]=e}
const K=Math.cos(35.149*Math.PI/180)*111320,L=110940,xy=p=>[(p[1]-126.9193)*K,(p[0]-35.1475)*L],D=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const G={},P={},add=(a,b,w)=>{(G[a]=G[a]||[]).push([b,w]);(G[b]=G[b]||[]).push([a,w])};
const walk=[];for(const e of Object.values(W)){const t=e.tags||{};if(t.highway&&!/motorway|trunk|construction|proposed/.test(t.highway)&&t.foot!='no'&&t.access!='private')walk.push(e.nodes)}
const sq=j.elements.find(e=>e.type=='relation'&&e.id==19102230),rings=sq.members.filter(m=>m.type=='way'&&W[m.ref]);for(const m of rings)walk.push(W[m.ref].nodes);
const BB=1700;for(const n of walk)for(let i=0;i<n.length;i++){if(!N[n[i]])continue;const p=xy(N[n[i]]);if(Math.hypot(...p)>BB)continue;P[n[i]]=p;if(i&&P[n[i-1]])add(n[i-1],n[i],D(P[n[i-1]],p))}
const outer=[...new Set(rings.filter(m=>m.role=='outer').flatMap(m=>W[m.ref].nodes))];P.PL=xy([35.1475,126.91935]);for(const n of outer)if(P[n])add('PL',n,D(P.PL,P[n]));
const ks=Object.keys(P);for(const n of outer)if(P[n])for(const k of ks)if(k!=n&&k!='PL'&&D(P[n],P[k])<25)add(n,k,D(P[n],P[k]));
for(let i=0;i<ks.length;i++)for(let k=i+1;k<ks.length;k++){const d=D(P[ks[i]],P[ks[k]]);if(d<12)add(ks[i],ks[k],d*1.05)}
const dist={PL:0},prev={},done={},q=[[0,'PL']];while(q.length){let k=0;for(let i=1;i<q.length;i++)if(q[i][0]<q[k][0])k=i;const[x,u]=q[k];q[k]=q[q.length-1];q.pop();if(done[u])continue;done[u]=1;for(const[v,w]of G[u]||[])if(dist[v]==null||x+w<dist[v]){dist[v]=x+w;prev[v]=u;q.push([x+w,String(v)])}}
const simp=(a,e)=>{if(a.length<3)return a;let m=0,k=0;const[s,t]=[a[0],a[a.length-1]],l=D(s,t)||1;a.forEach((p,i)=>{const d=Math.abs((t[0]-s[0])*(s[1]-p[1])-(s[0]-p[0])*(t[1]-s[1]))/l;if(d>m&&i&&i<a.length-1){m=d;k=i}});return m>e?[...simp(a.slice(0,k+1),e).slice(0,-1),...simp(a.slice(k),e)]:[s,t]};
const ll=p=>[+(126.9193+p[0]/K).toFixed(5),+(35.1475+p[1]/L).toFixed(5)];
// 주소 끝에 붙은 가게 이름은 뺌
const clean=(a,n)=>{for(const w of [n,n.split(' ')[0]])if(a.endsWith(w)&&a.length>w.length)a=a.slice(0,-w.length);return a.replace(/[\s,.]+$/,'')};
const out=rows.map(r=>{const p=PL.find(p=>norm(p.name)==norm(r[1]));if(!p)throw Error('장소 없음 '+r[1]);const x=rec[p.id],c=x?x.c:nv[p.id].c,t=xy(c);let b,m=1e9;for(const n in dist){const d=D(P[n],t);if(d<m){m=d;b=n}}
  const way=[];for(let n=b;n;n=prev[n])way.unshift(P[n]);way.push(t);
  return{id:p.id,n:r[1],k:r[3],ad:clean(r[4].replace(/^광주 /,''),r[1]),min:+r[7],est:/^venue/.test(r[0])&&!OLD.includes(r[1])?1:0,m:x&&x.m||0,ty:p.type||'',tg:p.primaryTags||[],r:simp(way,2).map(ll),osm:Math.round(dist[b]+m),gap:Math.round(m)}});
console.log(out.length,'곳 · 길 끝이 가게에서 먼 곳',out.filter(o=>o.gap>40).map(o=>o.n+o.gap));
const e=out.filter(o=>o.m).map(o=>[(o.osm/o.m),o.n,o.osm,o.m]).sort((a,b)=>a[0]-b[0]);console.log('네이버 거리와 비율 낮은/높은',e.slice(0,4),e.slice(-6),'중앙',e[e.length>>1][0]);
console.log('추정',out.filter(o=>o.est).map(o=>o.n+' '+o.min+'분 길'+o.osm+'m').join(', '));console.log('1부',out.filter(o=>!o.m&&!o.est).map(o=>o.n+' '+o.min+'분 길'+o.osm+'m').join(', '));
out.forEach(o=>{delete o.gap;delete o.osm});fs.writeFileSync(H+'stores.json',JSON.stringify(out));console.log(Math.round(fs.statSync(H+'stores.json').size/1024)+'KB');
