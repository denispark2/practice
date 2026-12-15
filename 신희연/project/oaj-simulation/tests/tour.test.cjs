const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const dir=path.join(__dirname,'../appscript');
function app(){
  const c={console,Logger:{log(){}},Utilities:{formatDate:(_d,_tz,f)=>f==='u'?'1':'2026-11-30'}};
  vm.createContext(c);
  const data=path.join(dir,'Data.gs');
  if(fs.existsSync(data))vm.runInContext(fs.readFileSync(data,'utf8'),c);
  vm.runInContext(fs.readFileSync(path.join(dir,'Code.gs'),'utf8'),c);
  const tour=path.join(dir,'Tour.gs');
  if(fs.existsSync(tour))vm.runInContext(fs.readFileSync(tour,'utf8'),c);
  return c;
}
const input={hours:2,who:'혼자',paid:'괜찮음',topics:['명','포']};
const prefs={plan:'both',food:['quick'],cafe:['coffee'],wait:'exclude',late:false,remain:60};
function venue(id,kind,walk,themes={},extra={}){
  return {id,name:id,kind,walk,n:1,type:'시험 업종',addr:'광주 동구',tags:{},themes,titleTags:{},signals:{},refs:[],wait:false,late:false,...extra};
}
function routing(c,minutes=4){
  c.poi_=q=>({lon:q.includes('카페')?126.92:126.91,lat:35.15,name:q});
  c.walk_=(a,b)=>({meters:240,seconds:minutes*60,path:[[a.lon,a.lat],[b.lon,b.lat]],steps:[]});
}
test('all original venues and S201–S300 survive the mixed Markdown table formats',()=>{
  const c=app();
  assert.equal(c.STORES.length,133);
  assert.equal(c.STORES.filter(s=>s.n===0).length,26); // 기존 1곳 + 2026-12-15 승격 25곳(기존 후기 없음)
  for(let n=201;n<=300;n++)assert.ok(c.STORES.some(s=>s.refs.some(r=>r.id==='S'+n)),'missing S'+n);
  assert.equal(c.STORES.reduce((sum,s)=>sum+s.n,0),237);
});
test('theme choices and waiting/late filters change eligible places before distance ordering',()=>{
  const c=app();
  c.STORES=[venue('카페A','카페',8,{coffee:1},{late:true}),venue('카페B','카페',3,{dessert:1}),venue('카페C','카페',2,{coffee:1},{wait:true}),venue('카페D','카페',5,{coffee:1})];
  assert.equal(c.storeCandidates(input,{...prefs,plan:'cafe'}).cafe.map(x=>x.name).join(','),'카페D,카페A');
  assert.equal(c.storeCandidates(input,{...prefs,plan:'cafe',late:true}).cafe.map(x=>x.name).join(','),'카페A');
  assert.equal(c.storeCandidates(input,{...prefs,plan:'cafe',cafe:['dessert']}).cafe[0].name,'카페B');
});
test('companion evidence breaks distance ties without inventing preference from food type',()=>{
  const c=app();
  c.STORES=[venue('카페A','카페',5,{coffee:1}),venue('카페B','카페',5,{coffee:1},{signals:{solo:1}})];
  assert.equal(c.storeCandidates(input,{...prefs,plan:'cafe'}).cafe[0].name,'카페B');
});
test('existing exhibit selection is preserved',()=>{
  const c=app();routing(c);
  assert.equal(c.recommend(input).exhibits.map(e=>e.key).join(','),'인상파,식객');
});
test('POI lookup selects the recorded road address instead of the first same-name branch',()=>{
  const c=app();const cache=new Map();
  c.PropertiesService={getScriptProperties:()=>({getProperty:()=> 'test-key'})};
  c.CacheService={getScriptCache:()=>({get:k=>cache.get(k),put:(k,v)=>cache.set(k,v)})};
  c.UrlFetchApp={fetch:()=>({getResponseCode:()=>200,getContentText:()=>JSON.stringify({searchPoiInfo:{pois:{poi:[
    {name:'카페진정성 다른지점',frontLon:'126.91',frontLat:'35.15',roadName:'동명로',firstBuildNo:'30'},
    {name:'카페진정성 광주편',frontLon:'126.92',frontLat:'35.14',roadName:'문화전당로',firstBuildNo:'38'}
  ]}}})})};
  assert.equal(c.poi_('카페진정성 광주편',{lon:126.92,lat:35.15},'광주 동구 문화전당로 38').lon,126.92);
});
test('POI with an identical name but conflicting recorded address is unverified',()=>{
  const c=app();c.cached_=(_key,fn)=>fn();c.key_=()=> 'test-key';
  c.UrlFetchApp={fetch:()=>({getContentText:()=>JSON.stringify({searchPoiInfo:{pois:{poi:[
    {name:'카페진정성 광주편',frontLon:'126.91',frontLat:'35.15',roadName:'다른로',firstBuildNo:'999'}
  ]}}})})};
  assert.throws(()=>c.poi_('카페진정성 광주편',{lon:126.92,lat:35.15},'광주 동구 문화전당로 38'),/확인 못 함/);
});
test('venue missing from POI search falls back to branchless name, then the recorded road address',()=>{
  const c=app();c.cached_=(_key,fn)=>fn();c.key_=()=> 'test-key';const urls=[];
  c.UrlFetchApp={fetch:u=>{urls.push(u);return {getContentText:()=>JSON.stringify(u.includes('/geo/fullAddrGeo')
    ?{coordinateInfo:{coordinate:[{newLonEntr:'126.9301',newLatEntr:'35.1501'}]}}:{searchPoiInfo:{pois:{poi:[]}}})};}};
  const p=c.poi_('무등돈 동명점',{lon:126.92,lat:35.15},'광주 동구 제봉로 116 광주 동구 장동 92-2번지 1층 무등돈');
  assert.equal(p.lon,126.9301);assert.equal(p.by,'address');assert.equal(p.name,'무등돈 동명점');
  assert.ok(urls.some(u=>u.includes(encodeURIComponent('무등돈'))&&!u.includes(encodeURIComponent('동명점'))),'branchless retry');
  assert.ok(urls.some(u=>u.includes(encodeURIComponent('광주 동구 제봉로 116'))&&!u.includes(encodeURIComponent('장동'))),'road address only');
});
test('merged food tags match either source tag (양식·멕시칸, 고기·술 한잔)',()=>{
  const c=app();
  c.STORES=[venue('타코집','식사',3,{taco:1}),venue('양식집','식사',4,{western:1}),venue('맥주집','식사',5,{beer:1}),venue('국밥집','식사',2,{soup:1})];
  const r=c.storeCandidates({who:'혼자'},{plan:'food',food:['world','meatbeer']});
  assert.equal(r.food.map(s=>s.name).join(','),'타코집,양식집,맥주집');
  assert.deepEqual([...r.food[0].hit],['양식·멕시칸']);
});
test('API returns JSONP only for a safe callback name',()=>{
  const c=app();let mime=null,text='';
  c.ContentService={MimeType:{JSON:'json',JAVASCRIPT:'js'},createTextOutput:s=>{text=s;return {setMimeType:m=>{mime=m;return {};}};}};
  c.recommend=()=>({ok:1});
  c.doGet({parameter:{api:'recommend',args:'[]',callback:'oajCb1'}});assert.equal(mime,'js');assert.ok(text.startsWith('oajCb1('));
  c.doGet({parameter:{api:'recommend',args:'[]',callback:'alert(1)//'}});assert.equal(mime,'json');
});
test('companion signal pulls a venue forward by at most 3 walking minutes',()=>{
  const c=app();
  c.STORES=[venue('가까운집','카페',4,{coffee:1}),venue('가족집','카페',6,{coffee:1},{signals:{family:2}}),venue('먼가족집','카페',9,{coffee:1},{signals:{family:1}})];
  assert.equal(c.storeCandidates({who:'가족'},{plan:'cafe',cafe:['coffee']}).cafe.map(s=>s.name).join(','),'가족집,가까운집,먼가족집');
  assert.equal(c.storeCandidates({who:'혼자'},{plan:'cafe',cafe:['coffee']}).cafe[0].name,'가까운집');
});
test('one-hour and two-hour visitors receive the same taste matches even with long routes',()=>{
  const c=app();routing(c,120);
  c.STORES=[venue('식당','식사',3,{quick:1}),venue('카페','카페',4,{coffee:1})];
  c.recommend=()=>({exhibits:[{bld:'문화창조원',min:120}],leg:{error:'전시 간 이동 미확인'}});
  const a=c.planTour({...input,hours:1},{...prefs,remain:0});
  const b=c.planTour({...input,hours:2},{...prefs,remain:-1});
  assert.equal(a.status,'ok');assert.equal(a.stops.map(s=>s.name).join(','),'식당,카페');
  assert.equal(a.stops.map(s=>s.name).join(','),b.stops.map(s=>s.name).join(','));
  assert.equal(a.cafeMode,undefined);assert.equal(a.remain,undefined);assert.equal(a.used,undefined);
});
test('route lookup failure never suppresses taste-based venue recommendations',()=>{
  const c=app();c.poi_=()=>{throw Error('POI 없음')};
  c.recommend=()=>({exhibits:[{bld:'문화창조원',min:120}]});
  c.STORES=[venue('카페','카페',4,{coffee:1})];
  const r=c.planTour(input,{...prefs,plan:'cafe'});
  assert.equal(r.status,'ok');assert.equal(r.stops[0].name,'카페');assert.ok(r.legs[0].error);
});
test('a matching food venue is still recommended when no cafe matches',()=>{
  const c=app();routing(c);c.recommend=()=>({exhibits:[]});
  c.STORES=[venue('식당','식사',3,{quick:1})];
  const r=c.planTour(input,prefs);
  assert.equal(r.status,'ok');assert.equal(r.stops[0].name,'식당');assert.match(r.text,/카페/);
});
test('no matching venue returns an empty result, not an invented taste match',()=>{
  const c=app();c.recommend=()=>({exhibits:[]});c.STORES=[venue('카페','카페',4,{dessert:1})];
  const r=c.planTour(input,{...prefs,plan:'cafe'});
  assert.equal(r.status,'none');assert.equal(r.stops.length,0);
});
test('cumulative collection tags widen themes without changing review counts',()=>{
  const c=app();const churro=c.STORES.find(s=>s.name==='츄로오브츄로');
  assert.ok(churro.themes.coffee>0 && churro.themes.dessert>0 && churro.themes.bakery>0);
  assert.equal(churro.n,churro.refs.length);assert.equal(churro.collection.posts,churro.collection.ids.length);assert.ok(churro.collection.posts>=3);
});
test('every matching venue is returned as a candidate, not only the nearest three',()=>{
  const c=app();
  c.STORES=[1,2,3,4,5].map(i=>venue('카페'+i,'카페',i,{coffee:1}));
  const r=c.storeCandidates({who:'혼자'},{plan:'cafe',cafe:['coffee']});
  assert.equal(r.cafe.length,5);assert.equal(r.cafe[0].name,'카페1');
});
test('TMAP pedestrian features become route line and step cards with coordinates, distance and time',()=>{
  const c=app();
  const r=c.routeSteps_([
    {geometry:{type:'Point',coordinates:[126.92,35.147]},properties:{totalDistance:300,totalTime:240,description:'보행자도로를 따라 9m 이동',turnType:200,pointType:'SP'}},
    {geometry:{type:'LineString',coordinates:[[126.92,35.147],[126.921,35.147]]},properties:{distance:9,time:8}},
    {geometry:{type:'Point',coordinates:[126.921,35.147]},properties:{description:'좌회전 후 193m 이동',turnType:12,pointType:'GP',nearPoiName:'밀키포토'}},
    {geometry:{type:'LineString',coordinates:[[126.921,35.147],[126.922,35.148]]},properties:{distance:193,time:150}},
    {geometry:{type:'Point',coordinates:[126.922,35.148]},properties:{description:'도착',turnType:201,pointType:'EP'}}
  ]);
  assert.equal(r.path.length,4);assert.equal(r.steps.length,3);
  assert.deepEqual([r.steps[1].turn,r.steps[1].meters,r.steps[1].seconds,r.steps[1].near],[12,193,150,'밀키포토']);
  assert.equal(r.steps[2].kind,'EP');assert.equal(r.steps[0].lat,35.147);
});
test('route legs carry no static map image call',()=>{
  const c=app();routing(c);c.routeMap_=()=>{throw Error('static map must not be called');};
  c.STORES=[venue('카페','카페',4,{coffee:1})];
  const r=c.planTour({who:'혼자'},{plan:'cafe',cafe:['coffee']});
  assert.equal(r.status,'ok');assert.ok(!r.legs[0].error);assert.ok(!('map' in r.legs[0]));
});
