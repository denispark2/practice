/** 가게 취향 추천. 기준 문항: 신희연/research/taste-question-tags.md.
 * 요청한 검토 규칙 (상상): 취향으로 거른 뒤 도보 분 − 동행 가산(최대 3분) 순 (2026-12-02 사용자 지정).
 */
var STORE_LABELS = {soup:'따뜻한 국물',western:'양식',taco:'타코·멕시칸',portion:'든든하게',beer:'맥주·술 한잔',quick:'가볍고 빠르게',grill:'고기 구이',world:'양식·멕시칸',meatbeer:'고기·술 한잔',coffee:'커피 맛',dessert:'디저트',concept:'콘셉트 공간',bakery:'빵·구움과자'};

/** 음식 문항 5개 중 묶음 태그 → 수집 분류 태그. 타코(1곳)·맥주(3곳)는 단독 태그로 두기엔 후보가 적어 묶었다 (Data.gs 기준, 2026-12-02). */
var STORE_GROUPS = {world:['western','taco'], meatbeer:['grill','beer']};
function storeHas_(s, t) { return (STORE_GROUPS[t] || [t]).some(function(x) { return s.themes[x] > 0; }); }

/** 정렬 점수(낮을수록 앞): 도보 분 − 동행 가산. 동행 점수(동행 신호/후기 수)는 1에서 자르고 최대 COMPANION_MINUTES분만큼 앞당긴다.
 * 2026-12-02 사용자 지정으로 동행 우선 → 비율 축소. 3분은 실제 데이터 비교(0·2·3·5분)에서 동행별 1순위가 9개 태그 중 4개에서 달라지고
 * 취향별 1순위 다양성(동행마다 7곳)이 유지된 값 (상상·조정 가능). */
var COMPANION_MINUTES = 3;
function rankScore_(s) { return s.walk - COMPANION_MINUTES * Math.min(1, s.companionScore || 0); }

function storeCandidates(input, prefs) {
  prefs = prefs || {};
  var group = {'혼자':['solo'], '친구·커플':['couple','friend'], '가족':['family']}[input.who] || [];
  function list(kind, selected) {
    selected = Array.isArray(selected) ? selected.slice(0, 2) : [];
    return STORES.filter(function(s) {
      return s.kind === kind && s.n > 0 && s.walk != null &&
        !(prefs.wait === 'exclude' && s.wait) && !(prefs.late && !s.late) &&
        (!selected.length || selected.some(function(t) { return storeHas_(s, t); }));
    }).map(function(s) {
      var out = JSON.parse(JSON.stringify(s));
      out.hit = selected.filter(function(t) { return storeHas_(s, t); }).map(function(t) { return STORE_LABELS[t]; });
      out.companionScore = group.reduce(function(n,t) { return n + (s.signals[t] || 0) / Math.max(1,s.n); },0);
      return out;
    }).sort(function(a,b) { return rankScore_(a)-rankScore_(b) || a.walk-b.walk || a.name.localeCompare(b.name); });
  }
  return {food:prefs.plan === 'cafe' ? [] : list('식사',prefs.food), cafe:prefs.plan === 'food' ? [] : list('카페',prefs.cafe)};
}

/** 취향 추천과 도보 안내. 전시·잔여 시간으로 가게 후보를 제외하지 않는다. */
function planTour(input,prefs) {
  input=input || {};
  if (['혼자','친구·커플','가족'].indexOf(input.who)<0) throw new Error('처음 설문에서 선택한 동행 정보를 전달해 주세요.');
  prefs=prefs || {};
  if (['food','cafe','both'].indexOf(prefs.plan)<0) throw new Error('밥, 카페, 둘 다 중 골라 주세요.');
  var candidates=storeCandidates(input,prefs);
  var stops=[candidates.food[0],candidates.cafe[0]].filter(function(s){return !!s;});
  var result={status:stops.length?'ok':'none',stops:stops,legs:[],candidates:candidates,
    text:stops.length?'고른 취향에 맞는 가게를 추천했어요.':'고른 취향·대기·영업 조건에 맞는 후보가 없어요. 조건을 바꿔 주세요.',
    note:'현재 영업시간·실시간 대기는 방문 전 확인해 주세요. 도보 경로는 이동 참고 정보예요.'};
  if (!stops.length) return result;
  if (prefs.plan==='both' && (!candidates.food.length || !candidates.cafe.length))
    result.text=(candidates.food.length?'카페':'맛집')+'는 조건에 맞는 후보가 없어요. 맞는 가게를 먼저 추천했어요.';
  var bld=Q[input.originBld]?input.originBld:'문화창조원';
  if (!Q[input.originBld]) result.note+=' 출발점은 ACC 문화창조원 기준이에요.';
  var points={};
  var origin;
  try { var p=poi_(Q[bld]);origin={lon:p.lon,lat:p.lat,name:bld}; } catch(e) { origin=null; }
  // Use the ACC vicinity to disambiguate venues; routing success never changes the taste ranking.
  function venuePoint(s) {
    if (!points[s.id]) {var p=poi_(s.name,origin,s.addr);points[s.id]={lon:p.lon,lat:p.lat,name:s.name};}
    return points[s.id];
  }
  stops.forEach(function(s,i) {
    var fromName=i?stops[i-1].name:bld;
    try {
      var a=i?venuePoint(stops[i-1]):origin,b=venuePoint(s);
      if (!a) throw new Error('출발점 위치 미확인');
      var w=JSON.parse(JSON.stringify(walk_(a,b)));
      if (!isFinite(w.seconds) || w.seconds<0 || !Array.isArray(w.path) || !w.path.length) throw new Error('경로 미확인');
      w.from=a;w.to=b;
      result.legs.push(w);
    } catch(e) {
      result.legs.push({from:{name:fromName},to:{name:s.name},error:'도보 경로 확인 못 함. 가게 위치와 길 안내를 지도에서 확인해 주세요.',reason:String(e&&e.message||e)});
    }
  });
  return result;
}
