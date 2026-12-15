/**
 * OUR ACC JOURNEY — 관람 후 관광 코스 추천 (README 출력 ③ 주변 관광 페이지 · spec F3)
 * Code.gs (서버). 화면은 Index.html, 가게 데이터는 Data.gs.
 *
 * 쓰는 법 (자세한 건 README.md)
 *  1. script.google.com → 새 프로젝트 → Code.gs에 이 파일 붙여넣기
 *  2. 파일 + → 스크립트 → 이름 Data → Data.gs 붙여넣기
 *  3. 파일 + → HTML → 이름 Index → Index.html 붙여넣기 → 저장
 *  4. (응답 저장을 쓸 때만) 함수 setupSheet 실행 → 권한 허용 → 로그에 시트 주소
 *  5. 배포 → 새 배포 → 웹 앱 (실행: 나, 액세스: 모든 사용자)
 *  - 전시 추천 페이지에서 넘어올 때: 웹앱주소?remain=60&with=혼자  (remain = 관람 후 남은 분, with = 혼자|친구·커플|가족)
 *
 * 추천 규칙: 신희연/ax/automation/rules.json · recommend.py (group_algorithm)을 옮김 — 가중치는 검토용 (상상), 채택 미정
 *  업종·도보·웨이팅으로 거름 → 가게별 대표 취향(최대 2개) 중 고른 취향의 근거가 있는 곳만 → 대표 근거 50 / 보조 근거 20
 *  → 동행 근거 20 × 보정 비율, 추가 조건 10 × 보정 비율 → 점수 같으면 가까운 곳
 *  공통 태그(맛·분위기·편안함)는 점수에 쓰지 않음 (taste-question-tags.md 4차)
 * 체류 시간(맛집 40분, 카페 앉아서 30분 · 테이크아웃 10분)은 추정값 (taste-question-tags.md 3차, 상상)
 * 가게 사이 도보 시간은 데이터에 없음 → 확인 못 함으로 표시
 */

// ───────────── 1. 규칙 (rules.json group_algorithm) ─────────────
var RULES = {
  maxWalk: 20,
  priorStrength: 30,
  representativeBonus: 50,
  supportingBonus: 20,
  companionWeight: 20,
  secondaryWeight: 10,
  maxInterests: 2,
  resultLimit: 3,
  companionTags: { '혼자': ['solo'], '친구·커플': ['couple', 'friend'], '가족': ['family', 'kids'] },
  stay: { food: 40, cafeSit: 30, cafeTakeout: 10 } // 추정 (상상)
};

var LABELS = {
  soup: '따뜻한 국물', noodle: '면 요리', rice: '덮밥·한 그릇', western: '양식', taco: '타코·멕시칸', grill: '고기 구이',
  coffee: '커피', dessert: '디저트', bakery: '빵·구움과자', concept: '공간 콘셉트',
  solo: '혼자 이용', value: '가성비', portion: '양·든든함',
  couple: '데이트·커플', friend: '친구와', family: '가족', kids: '아이와'
};

// ───────────── 2. 웹앱 ─────────────
function doGet(e) {
  var t = HtmlService.createTemplateFromFile('Index');
  var p = (e && e.parameter) || {};
  t.params = JSON.stringify({ remain: p.remain || '', companion: p['with'] || '' });
  return t.evaluate()
    .setTitle('OUR ACC JOURNEY · 관람 끝나고 어디 갈까?')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

// ───────────── 3. 추천 계산 ─────────────
function signalCount_(p, tags) {
  var seen = {}, n = 0;
  tags.forEach(function (t) {
    (p.sig[t] || []).forEach(function (id) { if (!seen[id]) { seen[id] = 1; n++; } });
  });
  return n;
}

function categoryPrior_(cat, tags) {
  if (!tags.length) return 0;
  var n = 0, k = 0;
  PLACES.forEach(function (p) {
    if (p.cat !== cat || !p.n) return;
    n += p.n; k += signalCount_(p, tags);
  });
  return n ? k / n : 0;
}

function smoothed_(count, n, prior) {
  return (Math.min(count, n) + RULES.priorStrength * prior) / (n + RULES.priorStrength);
}

/**
 * @param a {cat:'맛집'|'카페', primary:[태그], secondary:'value'|'portion'|'none', companion, maxWalk, wait:'show'|'exclude'}
 * @return {results[], matching}
 */
// Distinct classification sources are evidence, never new companion reviews.
function themeEvidence_(p, tag) {
  var reviews = (p.tags && p.tags[tag]) || [], classifications = (p.cls && p.cls[tag]) || [];
  var ids = [], seen = {};
  reviews.concat(classifications).forEach(function (id) { if (!seen[id]) { seen[id] = true; ids.push(id); } });
  return { sourceIds: ids.sort(), count: ids.length,
    reviewCount: reviews.filter(function (id, i) { return reviews.indexOf(id) === i; }).length,
    classificationCount: classifications.filter(function (id, i) { return classifications.indexOf(id) === i; }).length };
}

function rankPlaces_(a) {
  var themes = (a.primary || []).filter(function (t) { return t && t !== 'any'; }).slice(0, RULES.maxInterests);
  var groupTags = RULES.companionTags[a.companion] || [];
  var secTags = (!a.secondary || a.secondary === 'none' || groupTags.indexOf(a.secondary) >= 0) ? [] : [a.secondary];
  var walkLimit = Math.min(RULES.maxWalk, Math.max(0, +a.maxWalk || RULES.maxWalk));
  var gPrior = categoryPrior_(a.cat, groupTags), sPrior = categoryPrior_(a.cat, secTags);
  var out = [];
  PLACES.forEach(function (p) {
    if (p.cat !== a.cat || p.walk == null || p.walk > walkLimit) return;
    if (a.wait === 'exclude' && p.wait) return;
    var primaryTags = (p.primaryTags || []).slice(0, 2);
    var matched = themes.filter(function (t, i) { return themes.indexOf(t) === i && primaryTags.indexOf(t) >= 0 && themeEvidence_(p, t).count; });
    if (themes.length && !matched.length) return;
    var themeScore = 0, why = [];
    matched.forEach(function (t) {
      var rep = p.rep.indexOf(t) >= 0;
      themeScore += rep ? RULES.representativeBonus : RULES.supportingBonus;
      var evidence = themeEvidence_(p, t);
      why.push({ tag: t, label: LABELS[t], strong: rep, count: evidence.count,
        reviewCount: evidence.reviewCount, classificationCount: evidence.classificationCount, sourceIds: evidence.sourceIds });
    });
    var gk = signalCount_(p, groupTags), sk = signalCount_(p, secTags);
    var gRate = gk ? smoothed_(gk, p.n, gPrior) : 0, sRate = sk ? smoothed_(sk, p.n, sPrior) : 0;
    var score = themeScore + RULES.companionWeight * gRate + RULES.secondaryWeight * sRate;
    var extra = [];
    if (gk) extra.push(groupTags.map(function (t) { return LABELS[t]; }).join('·') + ' 후기 ' + gk + '건');
    if (sk) extra.push(LABELS[a.secondary] + ' 후기 ' + sk + '건');
    out.push({ id: p.id, name: p.name, cat: p.cat, type: p.type, addr: p.addr, walk: p.walk, n: p.n, wait: p.wait, ad: p.ad,
      score: Math.round(score * 1000000) / 1000000, why: why, extra: extra });
  });
  out.sort(function (x, y) { return (y.score - x.score) || (x.walk - y.walk) || (x.id < y.id ? -1 : 1); });
  return { results: out.slice(0, RULES.resultLimit), matching: out.length };
}

/**
 * 화면에서 부르는 함수
 * @param a {plan:'맛집'|'카페'|'식사 후 카페', food:[], cafe:[], secondary, companion, maxWalk, wait, remain(분|''), cafeMode:'sit'|'takeout'}
 */
function recommendTour(a) {
  var base = { secondary: a.secondary, companion: a.companion, maxWalk: a.maxWalk, wait: a.wait };
  var res = { plan: a.plan, food: null, cafe: null };
  if (a.plan !== '카페') res.food = rankPlaces_(merge_(base, { cat: '맛집', primary: a.food }));
  if (a.plan !== '맛집') res.cafe = rankPlaces_(merge_(base, { cat: '카페', primary: a.cafe }));
  res.time = timeCheck_(a, res);
  return res;
}

function merge_(x, y) { var o = {}, k; for (k in x) o[k] = x[k]; for (k in y) o[k] = y[k]; return o; }

// 남은 시간 안내 — ACC→첫 가게 도보 + 체류(추정). 가게 사이 도보·다음 목적지 이동은 확인 못 함
function timeCheck_(a, res) {
  var remain = +a.remain;
  if (!remain) return { status: 'unknown', text: '남은 시간을 알면 시간 안에 갈 수 있는지 계산해 드려요.' };
  var f = res.food && res.food.results[0], c = res.cafe && res.cafe.results[0];
  var cafeStay = a.cafeMode === 'takeout' ? RULES.stay.cafeTakeout : RULES.stay.cafeSit;
  var used, parts = [];
  if (a.plan === '식사 후 카페') {
    if (!f || !c) return { status: 'none', text: '조건에 맞는 식사·카페 조합이 없어요.' };
    used = f.walk + RULES.stay.food + cafeStay;
    parts = ['ACC→' + f.name + ' ' + f.walk + '분', '식사 약 ' + RULES.stay.food + '분', '카페 약 ' + cafeStay + '분'];
  } else {
    var p = f || c;
    if (!p) return { status: 'none', text: '조건에 맞는 곳이 없어요.' };
    var stay = f ? RULES.stay.food : cafeStay;
    used = p.walk + stay;
    parts = ['ACC→' + p.name + ' ' + p.walk + '분', (f ? '식사' : '카페') + ' 약 ' + stay + '분'];
  }
  var left = remain - used;
  return {
    status: left >= 0 ? 'ok' : 'over', remain: remain, used: used, left: left, parts: parts,
    text: left >= 0 ? '다 해도 약 ' + left + '분이 남아요.' : '약 ' + (-left) + '분이 모자라요.' + (a.plan === '식사 후 카페' && a.cafeMode !== 'takeout' ? ' 카페는 테이크아웃으로 바꿔 보세요.' : ''),
    note: '머무는 시간은 추정이에요. 가게 사이 이동과 다음 일정까지 가는 시간은 빠져 있어요.'
  };
}

// ───────────── 4. 응답 저장 (동의한 사람만) ─────────────
function setupSheet() {
  var ss = SpreadsheetApp.create('OAJ 관광 코스 추천 응답');
  var r = ss.getSheets()[0]; r.setName('추천');
  r.appendRow(['시각', '남은 시간', '무엇을', '음식 취향', '카페 취향', '누구와', '추가 조건', '웨이팅', '도보 한도', '추천 맛집', '추천 카페', '추천 ID']);
  var s = ss.insertSheet('설문');
  s.appendRow(['시각', '추천 ID', '1 기대에 맞았나요 (1~5)', '2 좋았던 점·아쉬운 점', '2 기타', '3 친구에게 권할 생각 (1~5)']);
  PropertiesService.getScriptProperties().setProperty('SHEET_ID', ss.getId());
  Logger.log(ss.getUrl());
}

function sheet_(name) {
  var id = PropertiesService.getScriptProperties().getProperty('SHEET_ID');
  return id ? SpreadsheetApp.openById(id).getSheetByName(name) : null;
}

function logRecommendation(a, res) {
  var sh = sheet_('추천'); if (!sh || !a.consent) return '';
  var key = Utilities.getUuid().slice(0, 8);
  var names = function (r) { return r ? r.results.map(function (p) { return p.name; }).join(', ') : ''; };
  sh.appendRow([new Date(), a.remain || '', a.plan, (a.food || []).join(', '), (a.cafe || []).join(', '), a.companion, a.secondary, a.wait, a.maxWalk,
    names(res.food), names(res.cafe), key]);
  return key;
}

function saveSurvey(v) {
  var sh = sheet_('설문'); if (!sh || !v.consent) return false;
  sh.appendRow([new Date(), v.key || '', v.q1, (v.q2 || []).join(', '), v.q2etc || '', v.q3]);
  return true;
}
