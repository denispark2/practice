/**
 * OAJ 시뮬레이션 v9 — 실제 지도와 관람 후 추천 독립 연결
 * - 전시 추천: 박대식/ACC현재전시_그룹별추천_시뮬레이션.md 결과표(2-1 · 2-2 · 2-3 · 2-5)를 그대로 옮기고, 오늘 날짜로 종료 · 휴실 전시를 뺀다
 * - 가게: Data.gs의 storelist 1·2부 108곳. 취향·동행·시간 코스는 Tour.gs (상상)
 * - 앱키: 프로젝트 설정 › 스크립트 속성 › TMAP_APP_KEY. TMAP 데이터는 24시간 넘게 저장하지 않는다 (캐시 6시간)
 */
var TMAP = 'https://apis.openapi.sk.com/tmap';
var Q = { '문화창조원': '국립아시아문화전당 문화창조원', '박물관': '국립아시아문화전당 아시아문화박물관', '어린이문화원': '국립아시아문화전당 어린이문화원' };

// 전시 기본 정보 (시뮬레이션 1-5, 2026-11-24 · 요금은 2026-11-25 공식 상세)
var EX = {
  '인상파': { name: '인상파, 찬란한 순간들', bld: '문화창조원', min: 60, fee: '유료 · 성인 13,000원', end: '2027-02-21', tags: '명화● 체험○ 미디어○ 포토●' },
  '노마드': { name: '길 위의 노마드', bld: '박물관', min: 60, fee: '무료', end: '2027-11-24', tags: '체험● 미디어○ 역사● 포토●' },
  '식객': { name: '식객: 맛의 뒤편', bld: '어린이문화원', min: 45, fee: '유료 · 일반 10,000원', end: '2026-12-13', tags: '체험○ 미디어○ 포토○' },
  '몬순': { name: '몬순으로 열린 세계', bld: '박물관', min: 45, fee: '무료', end: '2026-12-31', closed: ['2026-11-30', '2026-12-09'], tags: '체험● 역사●' },
  '김영은': { name: '2026 ACC 미래상: 김영은', bld: '문화창조원', min: 60, fee: '무료', end: '2027-02-14', tags: '미디어●' },
  '미틸라': { name: '미틸라 회화', bld: '박물관', min: 20, fee: '무료', end: '2027-02-28', tags: '명화○ 체험○ 역사○' },
  '사변적': { name: '사변적 공동체', bld: '문화창조원', min: 40, fee: '무료', end: '2026-11-29', tags: '체험○ 미디어○' }
};

// 결과표: [유료|무료][주제 조합] = [가족, 커플·친구, 혼자], 칸 = "60분|120분"
var T = {
  P: { '': ['노마드|노마드>사변적', '인상파|인상파>사변적', '노마드|노마드>사변적'],
    '명': ['인상파|인상파>식객', '인상파|인상파>식객', '인상파|인상파>사변적'], '체': ['노마드|노마드>몬순', '인상파|인상파>식객', '인상파|인상파>몬순'],
    '미': ['식객|식객>사변적', '인상파|인상파>식객', '김영은|김영은>인상파'], '역': ['노마드|노마드>몬순', '노마드|노마드>식객', '노마드|노마드>몬순'],
    '명체': ['인상파|인상파>몬순', '인상파|인상파>식객', '인상파|인상파>몬순'], '명미': ['인상파|인상파>식객', '인상파|인상파>식객', '인상파|인상파>김영은'],
    '명역': ['노마드|노마드>몬순', '인상파|인상파>식객', '인상파|인상파>몬순'], '체미': ['노마드|노마드>식객', '인상파|인상파>식객', '인상파|인상파>김영은'],
    '체역': ['노마드|노마드>몬순', '노마드|노마드>몬순', '노마드|노마드>몬순'], '미역': ['노마드|노마드>몬순', '인상파|인상파>식객', '노마드|노마드>몬순'],
    '포': ['노마드|노마드>식객', '인상파|인상파>식객', '인상파|인상파>식객'], '명포': ['인상파|인상파>식객', '인상파|인상파>식객', '인상파|인상파>식객'],
    '체포': ['노마드|노마드>식객', '인상파|인상파>식객', '인상파|인상파>식객'], '미포': ['노마드|노마드>식객', '인상파|인상파>식객', '인상파|인상파>김영은'],
    '역포': ['노마드|노마드>몬순', '인상파|인상파>식객', '노마드|노마드>몬순'] },
  F: { '': ['노마드|노마드>사변적', '노마드|노마드>사변적', '노마드|노마드>사변적'],
    '명': ['미틸라|미틸라>사변적', '미틸라|미틸라>사변적', '미틸라|미틸라>사변적'], '체': ['노마드|노마드>몬순', '노마드|노마드>사변적', '노마드|노마드>몬순'],
    '미': ['노마드|노마드>사변적', '김영은|김영은>사변적', '김영은|김영은>사변적'], '역': ['노마드|노마드>몬순', '노마드|노마드>몬순', '노마드|노마드>몬순'],
    '명체': ['노마드|노마드>몬순', '노마드|노마드>사변적', '노마드|노마드>몬순'], '명미': ['노마드|노마드>사변적', '김영은|김영은>사변적', '김영은|김영은>사변적'],
    '명역': ['노마드|노마드>몬순', '노마드|노마드>미틸라', '노마드|노마드>몬순'], '체미': ['노마드|노마드>사변적', '김영은|김영은>사변적', '노마드|노마드>사변적'],
    '체역': ['노마드|노마드>몬순', '노마드|노마드>몬순', '노마드|노마드>몬순'], '미역': ['노마드|노마드>몬순', '김영은|김영은>사변적', '노마드|노마드>몬순'],
    '포': ['노마드|노마드>사변적', '노마드|노마드>사변적', '노마드|노마드>사변적'], '명포': ['노마드|노마드>사변적', '노마드|노마드>사변적', '노마드|노마드>사변적'],
    '체포': ['노마드|노마드>몬순', '노마드|노마드>사변적', '노마드|노마드>몬순'], '미포': ['노마드|노마드>사변적', '김영은|김영은>사변적', '노마드|노마드>사변적'],
    '역포': ['노마드|노마드>몬순', '노마드|노마드>몬순', '노마드|노마드>몬순'] }
};
var ORDER = ['명', '체', '미', '역', '포'];
var WHO = { '가족': 0, '친구·커플': 1, '혼자': 2 };

function doGet(e) {
  var p=e && e.parameter || {},context={};
  // 파일로 연 화면용 JSON 주소: ?api=planTour&args=[...]. 허용한 서버 함수만 부른다.
  if (p.api) {
    var fns={planTour:typeof planTour==='function'?planTour:null, recommend:typeof recommend==='function'?recommend:null}, out;
    try {
      if (!fns[p.api]) throw new Error('지원하지 않는 요청이에요');
      var args=JSON.parse(p.args || '[]');
      if (!Array.isArray(args) || args.length>2) throw new Error('요청 형식 확인 못 함');
      out={ok:true,result:fns[p.api].apply(null,args)};
    } catch (err) { out={ok:false,error:err.message}; }
    // 휴대폰 파일 뷰어 등 fetch가 막힌 화면용: ?callback=이름 이면 <script>로 받을 수 있게 JSONP로 돌려준다.
    var cb = String(p.callback || '');
    if (/^[A-Za-z_$][\w$]{0,40}$/.test(cb)) return ContentService.createTextOutput(cb + '(' + JSON.stringify(out) + ');').setMimeType(ContentService.MimeType.JAVASCRIPT);
    return ContentService.createTextOutput(JSON.stringify(out)).setMimeType(ContentService.MimeType.JSON);
  }
  if (['혼자','친구·커플','가족'].indexOf(p.who || p['with'])>=0) context.who=p.who || p['with'];
  if (Q[p.originBld]) context.originBld=p.originBld;
  var file=p.screen==='after-visit'?'AfterVisit':'Index';
  var json=JSON.stringify(context).replace(/</g,'\\u003c').replace(/>/g,'\\u003e');
  var html=HtmlService.createTemplateFromFile(file).getRawContent().replace('/*OAJ_CONTEXT*/{}',json);
  return HtmlService.createHtmlOutput(html).setTitle('관람 끝나고 어디 갈까?').addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

/** 설문 → 전시 1~2개 */
function recommend(input) {
  var day = Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyy-MM-dd');
  var topics = ORDER.filter(function (t) { return (input.topics || []).indexOf(t) >= 0; }).slice(0, 2).join('');
  var cell = T[input.paid === '무료만' ? 'F' : 'P'][topics][WHO[input.who]].split('|');
  var picks = (input.hours === 1 ? cell[0] : cell[1]).split('>');
  var dropped = [];
  var keep = picks.filter(function (k) {
    var e = EX[k], off = day > e.end || (e.closed && day >= e.closed[0] && day <= e.closed[1]);
    if (off) dropped.push(e.name + (day > e.end ? ' (종료)' : ' (휴실)'));
    return !off;
  });
  var monday = Utilities.formatDate(new Date(), 'Asia/Seoul', 'u') === '1';
  var out = keep.map(function (k) { var e = EX[k]; return { key: k, name: e.name, bld: e.bld, min: e.min, fee: e.fee, end: e.end, tags: e.tags }; });
  var combo = keep.indexOf('인상파') >= 0 && keep.indexOf('식객') >= 0 && day <= '2026-12-13';
  var leg = null;
  if (out.length === 2 && out[0].bld !== out[1].bld) {
    try { var w = walk_(poi_(Q[out[0].bld]), poi_(Q[out[1].bld])); leg = { meters: w.meters, seconds: w.seconds }; } catch (e) { leg = { error: e.message }; }
  }
  var result = { day: day, monday: monday, exhibits: out, dropped: dropped, combo: combo, leg: leg, topics: topics };
  return result;
}

/** 마지막 전시 건물 → 가게 도보 경로 */
function routeTo(bld, storeName) {
  var a = poi_(Q[bld] || Q['문화창조원']);
  var b = poi_(storeName, a);
  var w = walk_(a, b);
  w.from = { lon: a.lon, lat: a.lat, name: bld }; w.to = { lon: b.lon, lat: b.lat, name: storeName };
  return w;
}

function key_() {
  var k = PropertiesService.getScriptProperties().getProperty('TMAP_APP_KEY');
  if (!k) throw new Error('스크립트 속성 TMAP_APP_KEY가 비어 있어요');
  return k;
}
function cached_(id, fn) {
  var c = CacheService.getScriptCache(), hit = c.get(id);
  if (hit) return JSON.parse(hit);
  var v = fn(); c.put(id, JSON.stringify(v), 21600); return v;
}
function poiStrict_(q, near, address) {
  var cacheId = 'poi-v3-address:' + q + ':' + (address || '') + ':' + (near ? near.lon + ',' + near.lat : '');
  return cached_(cacheId, function () {
    var url = TMAP + '/pois?version=1&count=10&searchKeyword=' + encodeURIComponent(q);
    if (near) url += '&centerLon=' + near.lon + '&centerLat=' + near.lat + '&radius=2&searchtypCd=R';
    var response = UrlFetchApp.fetch(url, { headers: {appKey:key_()}, muteHttpExceptions:true });
    var j = JSON.parse(response.getContentText() || '{}');
    if (j.error) throw new Error('POI ' + j.error.code);
    var list = j.searchPoiInfo && j.searchPoiInfo.pois && j.searchPoiInfo.pois.poi || [];
    function norm(s) { return String(s || '').replace(/[^가-힣a-z0-9]/gi,'').toLowerCase(); }
    var wanted = norm(q), road = (address || '').match(/([가-힣0-9]+(?:로|길)(?:\d+번길)?)\s+(\d+(?:-\d+)?)/);
    var hits = list.map(function(p) {
      var lon=+(p.frontLon || p.noorLon), lat=+(p.frontLat || p.noorLat);
      // This project only recommends the recorded ACC walking area in Gwangju.
      if (!(lon>126.7 && lon<127.0 && lat>35.0 && lat<35.3)) return null;
      if (near && (Math.abs(lon-near.lon)>.035 || Math.abs(lat-near.lat)>.03)) return null;
      var name=norm(p.name), exact=name===wanted, similar=name.indexOf(wanted)>=0 || wanted.indexOf(name)>=0;
      var number=road ? road[2].split('-') : [];
      var roadMatch=road && norm(p.roadName)===norm(road[1]) && String(+p.firstBuildNo)===String(+number[0]) && Number(p.secondBuildNo || 0)===Number(number[1] || 0);
      if (address && (!similar || !roadMatch)) return null;
      return {lon:lon,lat:lat,name:p.name,score:(roadMatch?10:0)+(exact?5:similar?2:0)};
    }).filter(function(p){return !!p;}).sort(function(a,b){return b.score-a.score;});
    if (!hits.length) throw new Error('가게 위치 확인 못 함: ' + q + ' | 후보 ' + list.slice(0,5).map(function(p){return p.name+'/'+(p.roadName||'')+' '+(p.firstBuildNo||'')+(+p.secondBuildNo?'-'+p.secondBuildNo:'');}).join(', '));
    return {lon:hits[0].lon,lat:hits[0].lat,name:hits[0].name};
  });
}
/** 가게 위치: ① 이름+기록 주소 일치 POI → ② 지점명(…점) 뺀 이름으로 같은 검사 → ③ 기록된 도로명 주소 좌표(TMAP 주소 변환). */
function poi_(q, near, address) {
  try { return poiStrict_(q, near, address); } catch (e) {
    if (!address) throw e;
    var base = String(q).replace(/\s*\S+점$/, '');
    if (base && base !== q) { try { return poiStrict_(base, near, address); } catch (e2) {} }
    var g = addrGeo_(address, near);
    if (g && !(near && (Math.abs(g.lon-near.lon)>.035 || Math.abs(g.lat-near.lat)>.03))) return { lon: g.lon, lat: g.lat, name: q, by: 'address' };
    throw e;
  }
}
/** 기록된 주소의 "…로/길 번호"까지만 TMAP 주소 변환에 넣는다. 실패나 ACC 주변 밖이면 null. */
function addrGeo_(address, near) {
  var m = String(address || '').match(/^(.*?[가-힣0-9]+(?:로|길)(?:\d+번길)?\s+\d+(?:-\d+)?)/);
  if (!m) return null;
  var addr = m[1].trim();
  try {
    return cached_('geo-v1:' + addr, function () {
      var url = TMAP + '/geo/fullAddrGeo?version=1&format=json&coordType=WGS84GEO&addressFlag=F00&fullAddr=' + encodeURIComponent(addr);
      var j = JSON.parse(UrlFetchApp.fetch(url, { headers: {appKey:key_()}, muteHttpExceptions:true }).getContentText() || '{}');
      var c = (j.coordinateInfo && j.coordinateInfo.coordinate || [])[0] || {};
      var lon = +(c.newLonEntr || c.newLon || c.lon), lat = +(c.newLatEntr || c.newLat || c.lat);
      if (!(lon>126.7 && lon<127.0 && lat>35.0 && lat<35.3)) throw new Error('주소 좌표 확인 못 함');
      return { lon: lon, lat: lat };
    });
  } catch (e) { return null; }
}
function walk_(a, b) {
  return cached_('walk-v2:' + a.lon + ',' + a.lat + '>' + b.lon + ',' + b.lat, function () {
    var res = UrlFetchApp.fetch(TMAP + '/routes/pedestrian?version=1', {
      method: 'post', contentType: 'application/json', headers: { appKey: key_() }, muteHttpExceptions: true,
      payload: JSON.stringify({ startX: a.lon, startY: a.lat, endX: b.lon, endY: b.lat, startName: encodeURIComponent('출발'), endName: encodeURIComponent('도착'),
        reqCoordType: 'WGS84GEO', resCoordType: 'WGS84GEO', searchOption: '30' })
    });
    var j = JSON.parse(res.getContentText() || '{}');
    if (j.error) throw new Error('경로 ' + j.error.code);
    var r = routeSteps_(j.features || []), t = j.features[0].properties;
    return { path: r.path, meters: t.totalDistance, seconds: t.totalTime, steps: r.steps };
  });
}

function safeDecode_(s) { try { return decodeURIComponent(s); } catch (e) { return s; } }
/** TMAP 보행자 응답 → 경로선 좌표와 단계 카드. 단계 = 안내 지점(Point) + 바로 뒤 구간(LineString)의 거리·시간. */
function routeSteps_(features) {
  var path = [], steps = [], last = null;
  features.forEach(function (f) {
    var g = f.geometry || {}, p = f.properties || {};
    if (g.type === 'LineString') {
      path = path.concat(g.coordinates || []);
      if (last) { last.meters += +p.distance || 0; last.seconds += +p.time || 0; }
    } else if (g.type === 'Point' && g.coordinates) {
      last = { text: String(p.description || ''), turn: +p.turnType || 0, kind: String(p.pointType || ''),
        near: safeDecode_(String(p.nearPoiName || p.intersectionName || '')), lon: +g.coordinates[0], lat: +g.coordinates[1], meters: 0, seconds: 0 };
      steps.push(last);
    }
  });
  return { path: path, steps: steps };
}

/** 편집기 시험: 관람 후 추천 · 지도용 경로선과 단계 카드 좌표 (전시 추천 호출 없음) */
function testFlow() {
  var boot=doGet({parameter:{screen:'after-visit',who:'혼자',originBld:'문화창조원'}}).getContent();
  if(boot.indexOf('"who":"혼자"')<0 || boot.indexOf('"originBld":"문화창조원"')<0) throw new Error('동행 연결 HTML 검증 실패');
  var result=planTour({who:'혼자',originBld:'문화창조원'},{plan:'cafe',cafe:['coffee'],wait:'exclude'});
  if(result.status!=='ok' || !result.stops.length) throw new Error('취향 추천 검증 실패');
  result.legs.forEach(function(w){
    if(w.error) throw new Error(w.from.name+' → '+w.to.name+': '+w.error);
    if(!w.path.length || !w.steps.length || w.steps.some(function(s){return !isFinite(s.lon)||!isFinite(s.lat);})) throw new Error('지도 경로·단계 좌표 확인 실패');
    Logger.log(w.from.name+' → '+w.to.name+': '+w.meters+'m · 경로점 '+w.path.length+' · 단계 '+w.steps.length);
  });
  return {version:11,places:STORES.length,stores:result.stops.map(function(s){return s.name;})};
}
