
// ACC전시별_맛집동선_시안.html 만들기. llm_local에서: node data/acc_food_mockup/stores/build.js
// 가게 목록을 새로 받으면 먼저 make.js로 stores.json을 다시 만듦
const fs=require('fs'),H=__dirname+'/';const read=f=>fs.readFileSync(f,'utf8').replace(/\r\n/g,'\n');
const idx=read('ACC전시추천설문_Index.html'),gs=read('ACC전시추천설문_AppsScript.gs');
const cut=(s,a,b)=>{const i=s.indexOf(a),j=s.indexOf(b,i+1);if(i<0||j<0)throw Error(a);return s.slice(i,j)};
const css=cut(idx,'<style>','</style>').slice(7);
let front=cut(idx,'var POSTER_BASE','// ── 화면 흐름 ──');front=front.replace(cut(front,'// ── 2026-12-02: 첫 화면','function $id(id)'),()=>'');
const {D,FIN}=new Function('setInterval',front+';return{D,FIN}')(()=>0);
const R=new Function(cut(gs,'var EXHIBITIONS','var TZ = ')+';return{reasonList_,day_}')();
const b64=f=>'data:image/jpeg;base64,'+fs.readFileSync(f).toString('base64');
const ST=JSON.parse(read(H+'stores.json')),id=n=>{const s=ST.find(s=>s.n.startsWith(n));if(!s)throw Error('가게 없음 '+n);return s.id};
const ND='CC BY-NC-ND 2.0 KR',NC='CC BY-NC 2.0 KR';
// 전시와 이어지는 가게 (시안). 메뉴·특징은 블로그 글에서 확인한 것만 (2026-12-15)
const V=(n,ep,why,menu,cr)=>({id:id(n),ep,why,menu,...(cr?{img:b64(H+'img/'+n+'.jpg'),cr}:{})});
const SOUND=[V('사운드 동명 카페','스피커 공간','큰 스피커로 음악을 듣는 카페','커피 · 디저트',['lja7394',ND,'https://blog.naver.com/lja7394/224507614789']),V('독원','헤드폰으로 듣기','턴테이블과 LP가 있는 커피집','커피 · 디저트',['ian2__',ND,'https://blog.naver.com/ian2__/224478991779']),
  V('코다','소리의 여운','코다는 곡의 끝부분이라는 뜻이에요','커피 · 디저트',['wwddss33',NC,'https://blog.naver.com/wwddss33/224443018611'])];
const STORY={
'인상파, 찬란한 순간들':[
  V('기와','정원 풍경','마당이 있는 한옥 카페','커피 · 베이커리',['mejukongsae',ND,'https://blog.naver.com/mejukongsae/224500303470']),
  V('윤슬베이커리','모네의 물빛','윤슬은 물에 비친 햇빛이라는 뜻이에요','까눌레 · 케이크',['biozma',ND,'https://blog.naver.com/biozma/224496374778']),
  V('쎄쎄쎄','프랑스 화가들','프랑스 가정식 라따뚜이가 있는 브런치집','브런치 · 라따뚜이'),
  V('코모레비','야외의 햇빛','코모레비는 나뭇잎 사이로 드는 햇살이에요','커피 · 디저트',['wngml3410',ND,'https://blog.naver.com/wngml3410/224452802341']),
  V('스아로운','르누아르 〈꽃병의 장미〉','생화가 있는 플라워 카페','체코 굴뚝빵 · 커피',['8_8love',ND,'https://blog.naver.com/8_8love/224438464853'])],
'길 위의 노마드':[
  V('카페진정성','카라반의 쉼터','ACC 안에서 쉬어 가는 밀크티 한 잔','밀크티 · 베이커리',['mozzi0626-',ND,'https://blog.naver.com/mozzi0626-/224486062064']),
  V('용가회전훠궈','유르트에 둘러앉기','함께 둘러앉아 먹는 훠궈','훠궈',['sophicare',ND,'https://blog.naver.com/sophicare/224487421947'])],
'몬순으로 열린 세계':[
  V('사이공장','동남아 항구','베트남 쌀국수와 분짜','쌀국수 · 분짜'),
  V('무아','바닷길로 이어진 맛','베트남 쌀국수 한 그릇','쌀국수 · 분짜',['maaeun-',ND,'https://blog.naver.com/maaeun-/224496000307'])],
'미틸라 회화':[
  V('물고기 커피','물고기 그림','이름도 간판도 물고기인 커피집','핸드드립 커피'),
  V('꽃담','흙담에 그린 그림','꽃담이라는 이름의 비빔밥집','돌솥비빔밥 · 육회비빔밥')],
'2026 ACC 미래상: 김영은':SOUND,
'들어보지 못한 소리: 강석희':SOUND.map(s=>({...s,ep:{'스피커 공간':'스피커로 듣기','헤드폰으로 듣기':'오래된 소리'}[s.ep]||s.ep}))};
const SHORT={'인상파, 찬란한 순간들':'인상파','길 위의 노마드':'길 위의 노마드','몬순으로 열린 세계':'몬순','2026 ACC 미래상: 김영은':'김영은','들어보지 못한 소리: 강석희':'강석희','샤나메의 길':'샤나메의 길','돌보았던 이를 돌보는 춤':'돌봄의 춤'};
const now=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul'}).format(new Date());
const EX=Object.keys(D).map(n=>({n,s:SHORT[n]||n,start:D[n].start,end:D[n].end||FIN[n],st:STORY[n]||[]})).filter(x=>x.end>=now&&x.start<=now)
  .map(x=>({...x,img:b64('acc_posters/'+D[x.n].img),rz:R.reasonList_(x.n,{companion:'커플·친구',minutes:120,topics:[],paidOk:true,date:R.day_(now)}).map(s=>({h:s[0],e:s[1],type:s[2],topic:s[3]}))}))
  .sort((a,b)=>!a.st.length-!b.st.length);
const all={soup:'국물',noodle:'면',rice:'한 그릇',grill:'고기 구이',western:'양식',taco:'멕시칸',coffee:'커피',dessert:'디저트',bakery:'베이커리',concept:'공간 콘셉트'};
ST.forEach(s=>s.tg.forEach(g=>{if(!all[g])throw Error('모르는 태그 '+g)}));
const of=k=>Object.keys(all).filter(g=>ST.filter(s=>s.k===k&&s.tg.includes(g)).length>1).map(g=>[g,all[g]]);
const TG={all,식사:of('식사'),카페:of('카페')};
const J=v=>JSON.stringify(v).replace(/</g,'\\u003c'),safe=s=>s.replace(/<\/script/gi,'<\\/script');
const html=read(H+'tpl.html').replace('/*CSS*/',()=>css).replace('/*FRONT*/',()=>safe(front)).replace('"@EX"',()=>J(EX)).replace('"@ST"',()=>J(ST)).replace('"@TG"',()=>J(TG));
fs.writeFileSync('ACC전시별_맛집동선_시안.html',html);console.log(Math.round(html.length/1024)+'KB',EX.map(x=>x.s+' '+x.st.length).join(', '),JSON.stringify(TG),'태그 없는 가게',ST.filter(s=>!s.tg.length).length);
