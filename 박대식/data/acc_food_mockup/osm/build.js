const fs=require('fs'),S=process.argv[2];
const read=f=>fs.readFileSync(f,'utf8').replace(/\r\n/g,'\n');const idx=read('ACC전시추천설문_Index.html'),gs=read('ACC전시추천설문_AppsScript.gs');
const cut=(s,a,b)=>{const i=s.indexOf(a),j=s.indexOf(b,i+1);if(i<0||j<0)throw Error(a);return s.slice(i,j)};
const css=cut(idx,'<style>','</style>').slice(7);
let front=cut(idx,'var POSTER_BASE','// ── 화면 흐름 ──');front=front.replace(cut(front,'// ── 2026-12-02: 첫 화면','function $id(id)'),()=>'');
// 식객만 남김
const D=new Function('setInterval',front+';return D')(()=>0),NM='식객: 맛의 뒤편';
front=front.replace(cut(front,'var D = {','// 2026-12-02: 카드 상세정보'),()=>'var D='+JSON.stringify({[NM]:D[NM]})+';\n').replace(/^var FIN=.*$/m,'').replace(/^\/\/ D에 end.*$/m,'');
const calc=cut(gs,'var EXHIBITIONS','var TZ = ');
const R=new Function(calc+';return{reasonList_,day_}')();
const rz=R.reasonList_(NM,{companion:'커플·친구',minutes:120,topics:['포토존·인증'],paidOk:true,date:R.day_('2026-12-08')}).map(s=>({h:s[0],e:s[1],type:s[2],topic:s[3]}));
const b64=f=>'data:image/jpeg;base64,'+fs.readFileSync(f).toString('base64');
const ph=n=>b64(S+'/pdf/img/i'+n+'.jpg');
const K=Math.cos(35.149*Math.PI/180)*111320;
const rt=JSON.parse(fs.readFileSync(S+'/osm/route.json'));const rr=a=>a.map(p=>[+(126.9193+p[0]/K).toFixed(6),+(35.1475+p[1]/110940).toFixed(6)]);
const V=(k,o)=>({...o,r:rr(rt.st[k].r)});
const ST=[
V('고향보쌈칼국수',{id:'2036083062',n:'고향보쌈칼국수 동명점',s:'고향보쌈칼국수',menu:'보쌈 · 칼국수',ep:'〈마지막 김장〉',why:'김장 이야기를 봤다면 김치 곁들인 보쌈',min:7,m:388,ad:'동구 제봉로 114 1층',img:ph('002'),cr:['zizibe7404','CC BY-SA 2.0 KR','https://blog.naver.com/zizibe7404/224493668309']}),
V('백미옥',{id:'2077989446',n:'백미옥 충장직영점',s:'백미옥',menu:'모둠국밥 · 암뽕순대국밥',ep:'미래의 식탁',why:'QR 메뉴 추천에서 국밥이 나왔다면 여기',min:11,m:687,ad:'동구 중앙로160번길 9-11 1층',img:ph('024'),cr:['veni_vidivixi','CC BY-NC-ND 2.0 KR','https://blog.naver.com/veni_vidivixi/224500034794']}),
V('송경솥밥',{id:'1871419445',n:'송경솥밥 동명점',s:'송경솥밥',menu:'솥밥',ep:'〈어머니의 쌀〉',why:'가마솥과 쌀 이야기를 봤다면 갓 지은 솥밥',min:13,m:779,ad:'동구 동명로14번길 19-8 2층',img:ph('028'),cr:['cbjot2311','CC BY-NC-ND 2.0 KR','https://blog.naver.com/cbjot2311/224481603549']}),
V('박순자녹두집',{id:'13570779',n:'박순자 녹두집',s:'박순자 녹두집',menu:'녹두빈대떡 · 수제비 · 팥죽',ep:'〈팥칼국수〉',why:'팥칼국수 이야기를 봤다면 팥죽과 수제비',min:13,m:813,ad:'동구 구성로204번길 26'}),
V('산수쌈밥',{id:'1491922305',n:'산수쌈밥',s:'산수쌈밥',menu:'우렁이쌈밥정식',ep:'2부 남도를 만나다',why:'남도 식재료를 봤다면 반찬 가득한 쌈밥 한 상',min:15,m:905,ad:'동구 동계로 11',img:ph('044'),cr:['moomingle','CC BY-NC-ND 2.0 KR','https://blog.naver.com/moomingle/224499350817']})];
const safe=s=>s.replace(/<\/script/gi,'<\\/script');
const html=read(S+'/osm/tpl.html').replace('/*CSS*/',()=>css).replace('/*FRONT*/',()=>safe(front)).replace('"@RZ"',()=>JSON.stringify(rz)).replace('"@POSTER"',()=>JSON.stringify(b64('acc_posters/sikgaek_card.jpg'))).replace('"@ST"',()=>JSON.stringify(ST));
fs.writeFileSync('ACC식객_맛집동선_시안.html',html);console.log(Math.round(html.length/1024)+'KB');
