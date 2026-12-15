// ACC결과카드_현재시안.html 만들기: node ACC결과카드_현재시안_만들기.js
// 설문 코드 두 파일의 카드 내용·디자인·추천 계산을 그대로 옮김. 카드를 고치거나 전시를 추가하면 다시 실행
// 전시 시작·종료·휴실은 시안을 여는 날짜로 계산하므로 다시 실행하지 않아도 바뀜
const fs = require('fs'), path = require('path'), P = f => path.join(__dirname, f);
const read = f => fs.readFileSync(P(f), 'utf8').replace(/\r\n/g, '\n');
const idx = read('ACC전시추천설문_Index.html'), gs = read('ACC전시추천설문_AppsScript.gs');
function cut(s, from, to, what) {
  const a = s.indexOf(from), b = s.indexOf(to, a + 1);
  if (a < 0 || b < 0) throw new Error('설문 코드에서 못 찾음: ' + what);
  return s.slice(a, b);
}
const css = cut(idx, '<style>', '</style>', '디자인').slice(7);
let front = cut(idx, 'var POSTER_BASE', '// ── 화면 흐름 ──', '카드 코드');
front = front.replace(cut(front, '// ── 2026-12-02: 첫 화면', 'function $id(id)', '첫 화면'), () => '');
const calc = cut(gs, 'var EXHIBITIONS', "var TZ = ", '추천 계산');

// 아직 카드가 없는 예정 전시 (알림 목록, 없으면 건너뜀)
let soon = [];
try {
  soon = read('data/acc_alarm/예정전시알림.md').split('\n').map(l => l.split('|').map(s => s.trim()))
    .filter(c => /^\d{4}-/.test(c[1] || '')).map(c => ({ t: c[2], start: c[3].split(' ~ ')[0], end: c[3].split(' ~ ')[1], url: c[5] }))
    .filter(x => !front.includes((x.url.match(/EM_\d+/) || ['없음'])[0]));
} catch (e) { if (e.code !== 'ENOENT') throw e; }

// 두 파일의 날짜가 다르면 알려 줌
const { D, FIN } = new Function('setInterval', front + ';return {D:D,FIN:FIN}')(() => 0);
const E = new Function(calc + ';return EXHIBITIONS')();
new Set([...Object.keys(D), ...Object.keys(E)]).forEach(n => {
  const d = D[n], e = E[n];
  if (!d || !e) return console.log('⚠ 한쪽에만 있는 전시:', n);
  if (d.start !== e.start) console.log('⚠ 시작일 다름:', n, d.start, e.start);
  if ((d.end || FIN[n]) !== e.end) console.log('⚠ 종료일 다름:', n, d.end || FIN[n], e.end);
  if (String(d.closed) !== String(e.closed)) console.log('⚠ 휴실 기간 다름:', n, '카드', d.closed, '추천 계산', e.closed);
});
const made = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(new Date());
// 포스터는 파일 안에 넣음 (인터넷 없이도 보이게). 끝난 전시는 뺌
const img = {};
Object.keys(D).forEach(n => { if (E[n] && E[n].end >= made) img[D[n].img] = 'data:image/jpeg;base64,' + fs.readFileSync(P('acc_posters/' + D[n].img)).toString('base64'); });
const safe = s => s.replace(/<\/script/gi, '<\\/script');

const html = `<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ACC 추천 결과 카드 현재 시안</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;800&display=swap">
<style>${css}</style>
<style>
:root{color-scheme:light}
body{background:#F1F4F9;color:#16213A;padding:0}
.pg{max-width:1240px;margin:0 auto;padding:28px 20px 60px}
.pg h1{text-align:left;font-size:24px;color:#093076}
.pg h2{font-size:18px;color:#093076;margin:32px 0 12px}
.ctl{display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center;margin:16px 0 0}
.ctl>label,.ctl>div{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:14px;font-weight:700}
.ctl input,.ctl select,.ctl button{font:inherit;font-weight:500;min-height:40px;padding:4px 12px;border:1px solid #C6D0E0;border-radius:10px;background:#fff;color:#16213A}
.ctl button{cursor:pointer}.ctl button[aria-pressed=true]{background:#093076;color:#fff;border-color:#093076}
.gr{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:28px 24px;align-items:start}
.it{max-width:380px}.it .xg{margin:0 0 10px}
.cnt{font-size:13px;margin:0 4px 8px;color:#4B5565}.cnt b{color:#093076}
.txall{color:#16213A;font-size:13px;line-height:1.5;margin:0 4px}.txall summary{cursor:pointer;color:#093076;font-weight:700;padding:6px 0}
.txall h3{font-size:13px;margin:10px 0 2px;color:#093076}.txall ul{margin:0;padding-left:18px}.txall small{color:#4B5565;font-size:12px;display:block}
.ls{margin:0;padding-left:20px;font-size:15px}.ls a{color:#1A4FD0}
.ft{font-size:13px;color:#4B5565;margin:36px 0 0}
</style></head><body><main class="pg">
<h1>추천 결과 카드 현재 시안</h1>
<div class="ctl">
<label>방문 날짜 <input type="date" id="day"></label><button type="button" id="now">오늘</button>
<div id="who">누구와</div><div id="tp">관심 주제(2개까지)</div><button type="button" id="opn" aria-pressed="false">카드 글 모두 펼치기</button>
</div>
<div id="list"></div>
<p class="ft">카드 내용은 ${made}에 설문 코드에서 옮김</p>
</main>
<script>
var answers={companion:"가족"};
${safe(front)}
var R=(function(){${safe(calc)}
return{rec:recommend,why:reasonList_,E:EXHIBITIONS,T:TOPICS,day:day_}})();
var IMG=${JSON.stringify(img)};
var SOON=${safe(JSON.stringify(soon))};
var open=false,day=seoulToday(),who="가족",tps=[],WHO=["가족","커플·친구","혼자"];
// 모든 선택지: 누구와 3 × 시간 2 × (주제 없음 1 + 주제 1~2개 15 × 유료 여부 2) = 186
var SETS=[[]];R.T.forEach(function(a,i){SETS.push([a]);R.T.slice(i+1).forEach(function(b){SETS.push([a,b])})});
function slides(n,inp){return R.why(n,inp).map(function(s){return{h:s[0],e:s[1],type:s[2],topic:s[3]}})}
function scan(){var o={},total=0;
  WHO.forEach(function(c){[60,120].forEach(function(m){SETS.forEach(function(t){(t.length?[true,false]:[false]).forEach(function(p){
    total++;var inp={companion:c,minutes:m,topics:t,paidOk:p,date:R.day(day)};answers={companion:c};
    R.rec(inp).route.forEach(function(n){var x=o[n]||(o[n]={n:0,why:{}});x.n++;
      slides(n,inp).forEach(function(s){var k=rzKind(s),g=x.why[k]||(x.why[k]={});g[s.h]=s.e})})})})})});
  Object.keys(o).forEach(function(n){var y=o[n].why,G="관람객이 좋았던 점",g=y[G];if(!g)return;
    Object.keys(y).forEach(function(k){if(k!==G)Object.keys(y[k]).forEach(function(h){delete g[h]})});delete y[G];if(Object.keys(g).length)y[G]=g});   // 같은 글은 한 번만
  return{o:o,total:total}}
function state(n){var x=R.E[n],d=D[n];if(!x)return"none";if(day<x.start)return"pre";if(day>x.end)return"end";
  if(x.closed&&day>=x.closed[0]&&day<=x.closed[1])return"rest";return"on"}
function item(n,s){var d=D[n],w=new Date(day+"T00:00:00Z").getUTCDay(),x=s.o[n];answers={companion:who};
  var rz=slides(n,{companion:who,topics:tps,date:R.day(day)}),st=state(n);
  var tips=(d.combo?["통합관람권(인상파+식객) 15,000원, 식객 매표소 구매"]:[]).concat(d.tips||[]);
  var li=function(a){return"<ul>"+a.join("")+"</ul>"};
  return'<div class="it"><p class="cnt">'+(st==="on"?"선택지 "+s.total+"가지 중 <b>"+(x?x.n:0)+"번</b> 나와요":st==="pre"?"<b>"+md(R.E[n].start)+"</b>부터 나와요":"<b>"+md(addDays(R.E[n].closed[1],1))+"</b>부터 다시 나와요")+"</p>"+
    card(d,day,w,"",d.combo,rz,0).split(POSTER_BASE+d.img).join(IMG[d.img]||POSTER_BASE+d.img)+
    '<details class="txall"'+(open?" open":"")+'><summary>이 카드에 나오는 글 전부</summary>'+
    (x?Object.keys(x.why).map(function(k){return"<h3>"+esc(k)+"</h3>"+li(Object.keys(x.why[k]).map(function(h){return"<li>"+esc(h)+(x.why[k][h]?"<small>"+esc(x.why[k][h])+"</small>":"")+"</li>"}))}).join(""):"")+
    (tips.length?"<h3>관람 Tip</h3>"+li(tips.map(function(t){return"<li>"+esc(t)+"</li>"})):"")+"</details></div>"}
function draw(){var s=scan(),g={on:[],pre:[],rest:[],end:[],none:[]};Object.keys(D).forEach(function(n){g[state(n)].push(n)});
  g.on.sort(function(a,b){return((s.o[b]||{}).n||0)-((s.o[a]||{}).n||0)});
  var sec=function(t,a){return a.length?"<h2>"+t+" "+a.length+'개</h2><div class="gr">'+a.map(function(n){return item(n,s)}).join("")+"</div>":""};
  var ls=function(t,a){return a.length?"<h2>"+t+'</h2><ul class="ls">'+a.join("")+"</ul>":""};
  $id("list").innerHTML=sec("지금 나오는 카드",g.on)+sec("휴실이라 쉬는 카드",g.rest)+sec("곧 나올 카드",g.pre)+
    ls("카드를 만들어야 하는 전시",SOON.filter(function(x){return day<=x.end}).map(function(x){return'<li><a href="'+esc(x.url)+'" target="_blank" rel="noopener">'+esc(x.t)+"</a> "+md(x.start)+(day<x.start?" 시작 예정":" 시작함")+"</li>"}))+
    ls("끝난 전시",g.end.map(function(n){return"<li>"+esc(D[n].t)+" ("+md(R.E[n].end)+" 종료)</li>"}));
  $id("day").value=day;
  document.querySelectorAll("#who button").forEach(function(b){b.setAttribute("aria-pressed",b.textContent===who)});
  document.querySelectorAll("#tp button").forEach(function(b){b.setAttribute("aria-pressed",tps.indexOf(b.textContent)>=0)})}
function btns(id,a,f){a.forEach(function(t){var b=document.createElement("button");b.type="button";b.textContent=t;b.onclick=function(){f(t);draw()};$id(id).appendChild(b)})}
btns("who",WHO,function(t){who=t});
btns("tp",R.T,function(t){var i=tps.indexOf(t);if(i>=0)tps.splice(i,1);else{tps.push(t);if(tps.length>2)tps.shift()}});
$id("day").onchange=function(){if(this.value){day=this.value;draw()}};
$id("opn").onclick=function(){open=!open;this.setAttribute("aria-pressed",open);draw()};
$id("now").onclick=function(){day=seoulToday();draw()};
function act(e){var t=e.target.closest(".rr,.rz");if(t){t.dataset.t=Date.now();tipNext(t);return true}
  var c=e.target.closest(".go");if(c){window.open(c.dataset.url,"_blank","noopener");return true}}
$id("list").addEventListener("click",act);
$id("list").addEventListener("keydown",function(e){if((e.key==="Enter"||e.key===" ")&&act(e))e.preventDefault()});
draw();
</script></body></html>
`;
fs.writeFileSync(P('ACC결과카드_현재시안.html'), html);
console.log('만듦: ACC결과카드_현재시안.html (' + Math.round(html.length / 1024) + 'KB)');
