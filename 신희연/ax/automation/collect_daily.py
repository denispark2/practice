"""OAJ 시뮬레이션 데이터 수집 단계: A. 전일 수집 + B. 태그 보강 수집 + 두 범위 중복 검토.

수집 (인증정보는 stdin JSON {client_id, client_secret}, 키는 출력·저장하지 않음):
  python3 collect_daily.py collect --date 2026-12-07 --run-dir runs/2026-12-08-daily < creds
기록 (storelist.md 글 표·storelist(출처).md에 이어 쓰고 장소 표를 다시 만든다):
  python3 collect_daily.py write --run-dir runs/2026-12-08-daily
결과(원문 URL 포함)는 run-dir에만 저장한다. runs/는 Git 제외.
선별 기준: ../../research/blog-collection-screening.md, ../oaj-simulation.md 3절.
- 기존 가게 108곳(Data.gs)만 연결. 상호와 도로명+번호가 본문에 함께 있어야 지점 확인.
- 지점 확인 부족은 원인별로 나눠 센다(2026-12-11): 108곳 밖 가게(도보권 안)·도보권 밖 가게·다른 지점·108곳 이름만·장소 정보 없음.
  도보권 안 108곳 밖 가게는 run-dir/candidates.json → write 때 ../../research/store-candidates.json에 누적(원문 URL 없음).
- 두 곳 이상 통과하면 여러 가게 혼재로 제외. 광고·협찬 표식이 있으면 제외.
- 메뉴·공간 분류 태그는 본문 키워드로 최대 3개(상상). 없으면 메뉴 문맥 부족으로 제외.
- 동행: 본문에 친구·가족 동행 표현이 있으면 friend/family (2026-12-02 사용자 지정). 관계·인원·이름은 저장하지 않음.
- A 검색: 일반 검색어 8개(최신순) + 가게 108곳 이름+'광주'(최신순 1쪽, 가게당 1회). 지점 확인 부족의 대부분이 108곳 밖 가게 글이라
  일반 검색어만으로는 108곳 글을 놓친다(2026-12-10 표본: 12/09 지점 확인 부족 220건 중 185건이 108곳 밖·무관, 가게 이름 검색 추가로 +9건).
- 목표: A 전일 통과 100건, B 태그 보강 통과 100건. 각각 별도 목표이며 합산하지 않는다 (2026-12-08 사용자 지정).
- 중복: 기존 기록·제외 목록 + 이번 실행의 A 검토분을 B가 다시 쓰지 않는다. 기록 직전 URL·ID 고유성을 최종 검사한다.
- CCL: 통과 글마다 PC 글 화면의 creativecommons 링크로 CCL 종류 확인 (박대식/맛집카페_블로그CCL확인_2026-12-04.md 방법).
  CCL 글 사진만 run-dir/ccl_photos/에 내려받고(Git 제외), 목록은 ../../research/맛집카페_블로그CCL확인_<실행일>.md에 쓴다.
"""
import argparse, hashlib, html, json, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qs
from storelist_tags import ko_cell
import attribute_tags

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # 신희연/
STORELIST = ROOT / 'research/storelist.md'
SOURCES = ROOT / 'research/storelist(출처).md'
RECORD = ROOT / 'research/storeresearch-record.md'
EXCLUSIONS = ROOT / 'research/collection-exclusions.json'
DATA = ROOT / 'project/oaj-simulation/appscript/Data.gs'
# CCL 목록은 실행마다 박대식 파일과 같은 이름 형식의 새 파일 (2026-12-08 사용자 지정, 이름만 날짜로 바꿈)
CCL_NAME = '맛집카페_블로그CCL확인_{}.md'
TARGET = 100
QUERIES = ['광주 동명동 맛집', '광주 동명동 카페', '광주 충장로 맛집', '광주 충장로 카페',
           '동명동 가족 맛집', '동명동 아이랑', '동명동 친구 맛집', '동명동 친구 카페']
AD = re.compile(r'협찬|제공\s*받|제공받아|원고료|체험단|#\s*광고|광고\s*포함|업체로부터|소정의')
FAMILY = re.compile(r'가족(?!\s*단위)|부모님|엄마랑|엄마와|아빠랑|아빠와|아이랑|아이와|아이들|아기랑|아들이랑|딸이랑|아들과|딸과|조카|시부모')
FRIEND = re.compile(r'친구랑|친구와|친구들|친구가|친구\s*\d명|동기랑|동창')
TAGS = {
    'soup': r'국밥|순대국|순댓국|뚝배기|찌개|감자탕|오리탕|칼국수|수제비|해장|샤브|훠궈|쌀국수|국물',
    'noodle': r'라멘|라면|소바|우동|쌀국수|칼국수|냉면|면\s*요리',
    'rice': r'덮밥|카이센동|가츠동|부타동|솥밥|비빔밥|돈까스|돈카츠|정식',
    'western': r'파스타|함박|양식|브런치|피자|스테이크|뇨끼|버거|리조또',
    'taco': r'타코(?!야끼|야키)|멕시|퀘사디아|부리또|나초',
    'grill': r'삼겹|갈비|고기집|고깃집|목살|구이',
    'coffee': r'로스터리|드립|스페셜티|바리스타|원두|라떼|아메리카노|에스프레소',
    'dessert': r'디저트|케이크|케익|빙수|푸딩|무스|타르트|마카롱',
    'bakery': r'베이글|쿠키|휘낭시에|구움과자|소금빵|베이커리|스콘|크루아상',
    'concept': r'감성|빈티지|인테리어|한옥|분위기|포토존',
}
CAFE_TAGS = {'coffee', 'dessert', 'bakery', 'concept'}
# 앱 취향 태그 (Tour.gs 문항 키). 태그 부족 판정에 쓴다.
TASTE_KEYS = ('soup', 'western', 'taco', 'beer', 'quick', 'grill', 'portion', 'coffee', 'dessert', 'concept', 'bakery')
GAP_PER_STORE = 3
GAP_FETCH = 30  # 보강 검색 1회당 본문을 여는 상위 후보 수 (정확도순)
LABEL = {'soup': '국물', 'noodle': '면', 'rice': '덮밥·한 그릇', 'western': '양식', 'taco': '타코·멕시칸', 'grill': '고기 구이',
         'coffee': '커피', 'dessert': '디저트', 'bakery': '빵·구움과자', 'concept': '공간 콘셉트', 'friend': '친구 동행', 'family': '가족 동행'}
AD_NOTE = '본문 광고·협찬 표식 미탐지 (비광고 확정 아님)'


def ymd(d):
    return f'{d[:4]}-{d[4:6]}-{d[6:8]}' if re.fullmatch(r'\d{8}', d or '') else ''


def canon(url):
    p = urlparse(url)
    if 'PostView' in p.path:
        q = parse_qs(p.query); return f"blog.naver.com/{q.get('blogId', [''])[0]}/{q.get('logNo', [''])[0]}"
    return re.sub(r'^(m\.)?', '', p.netloc) + p.path.rstrip('/')


def known_urls():
    seen = set()
    for f in (STORELIST, RECORD, SOURCES):
        for u in re.findall(r'https?://[^\s)<>|]+', f.read_text()):
            seen.add(canon(u))
    # 제외 이력은 이 컴퓨터에만 있다(원문 URL이라 올리지 않음). 다른 컴퓨터에서는 없어도 돌아가게 한다.
    ex = json.loads(EXCLUSIONS.read_text()) if EXCLUSIONS.exists() else {}
    for r in ex.get('records', []):
        if r.get('active', True): seen.add(canon(r['source_url']))
    return seen


def load_stores():
    text = DATA.read_text()
    return json.loads(text[text.index('var STORES = ') + 13:].rstrip().rstrip(';'))


def places(data):
    out = []
    for s in data:
        m = re.search(r'([가-힣0-9]+(?:로|길)(?:\d+번길)?)\s*(\d+(?:-\d+)?)', s.get('addr', ''))
        out.append(dict(name=s['name'], base=re.sub(r'\s*\S+점$', '', s['name']), kind=s['kind'],
                        road=m.group(1) if m else None, no=m.group(2) if m else None))
    return out


def taste_count(s):
    return sum(1 for k in TASTE_KEYS if s.get('themes', {}).get(k, 0) > 0)


def gap_targets(data):
    """태그 부족 가게: 취향 태그 1개 이하 또는 누적 수집 0건. 태그 수 → 누적 글 수 → 도보 순."""
    pool = [s for s in data if s.get('n', 0) > 0 and s.get('walk') is not None
            and (taste_count(s) <= 1 or not s.get('collection'))]
    return sorted(pool, key=lambda s: (taste_count(s), s.get('collection', {}).get('posts', 0), s['walk'], s['name']))


def norm(s): return re.sub(r'\s+', '', s)


# 지점 확인 등으로 제외한 글 (run-dir/rejected.json, Git 제외). 지도 카드 가게 이름으로 108곳 밖 가게인지 나중에 다시 볼 수 있게 한다 (2026-12-09).
# 지도 카드(se-map-title/address)는 se-main-container 안이라 본문 텍스트에 이미 들어간다(2026-12-09 표본 26/26 확인).
REJECTED, MAPS = [], {}
# 지도 카드(v2_map)의 가게 정보: placeId·이름·주소·좌표 (2026-12-10). 원문·작성자는 저장하지 않는다.
MAP_PLACES = {}
# 지점 확인 부족을 실제 원인으로 나눈다 (2026-12-11 사용자 요청: "확인 부족" 원인 파악·해결).
# 12/10 표본 626건 = 장소 정보 없음 337 + 도보권 밖 230 + 도보권 안 108곳 밖 121(84곳).
ACC = (35.1466, 126.9196)  # 5·18민주광장 부근 (Data.gs walk 기준점, 근사)
NEAR_M = 1300              # 직선 1.3km ≈ 도보 20분 (108곳 walk 최대 20분)
NOT_VENUE = re.compile(r'국립아시아문화전당|아시아문화|민주광장|주차|헤어|미용|한복|네일|병원|의원|약국|호텔(?!점)|학원|교회|성당|공원|보드게임|아레나|노래')
REASON_KO = {'branch_unverified': '지점 확인 부족', 'outside_pool': '108곳 밖 가게(도보권 안)', 'outside_area': '도보권 밖 가게',
             'other_branch': '108곳과 같은 이름의 다른 지점', 'name_only': '108곳 이름(일반 낱말 포함)만 있고 주소·지도 없음', 'no_place_info': '가게 이름·지도·주소 없음'}
CANDIDATES = {}


def meters(a, b):
    import math
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    return 2 * 6371000 * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))


def unverified_reason(body, link, plist, posted=''):
    """지점 확인 부족 글의 실제 원인. 108곳 밖 도보권 가게는 CANDIDATES에 쌓는다(이름·주소·좌표·글 수만)."""
    nb = norm(body)
    named = [p for p in plist if len(norm(p['base'])) >= 2 and norm(p['base']) in nb]
    places = [x for x in MAP_PLACES.get(link, []) if x.get('lat') is not None]
    if not places:
        return 'name_only' if named else 'no_place_info'
    near = [x for x in places if meters(ACC, (x['lat'], x['lon'])) <= NEAR_M]
    pool = {norm(p['base']) for p in plist}
    if not near:
        return 'other_branch' if any(norm(re.sub(r'\s*\S+점$', '', x['name'])) in pool for x in places) else 'outside_area'
    found = False
    for x in near:
        if norm(re.sub(r'\s*\S+점$', '', x['name'])) in pool or NOT_VENUE.search(x['name']): continue
        c = CANDIDATES.setdefault(x['placeId'], dict(placeId=x['placeId'], name=x['name'], address=x['address'],
                                                     m=round(meters(ACC, (x['lat'], x['lon']))), posts=0))
        c['posts'] += 1; found = True
    return 'outside_pool' if found else ('name_only' if named else 'no_place_info')


def fetch_post(link):
    """모바일 글 화면 → (본문 텍스트, 본문 사진 주소 목록). 실패하면 (None, [])."""
    m = re.search(r'blog\.naver\.com/([^/?]+)/(\d+)', link)
    if not m: return None, []
    url = f'https://m.blog.naver.com/PostView.naver?blogId={m.group(1)}&logNo={m.group(2)}'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)'})
    try:
        raw = urllib.request.urlopen(req, timeout=15).read().decode('utf-8', 'ignore')
    except Exception:
        return None, []
    i = raw.find('se-main-container')
    seg = raw[i:] if i >= 0 else raw
    imgs = []
    for u in re.findall(r'(?:data-lazy-src|src)="(https://(?:mblogthumb-phinf|postfiles)\.pstatic\.net/[^"?]+)', seg):
        if u not in imgs: imgs.append(u)
    seg = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', seg, flags=re.S)
    MAPS[link] = [html.unescape(x) for x in re.findall(r'se-map-title">\s*([^<]+)', seg)][:3]
    pl = []
    for mm in re.finditer(r"data-module='([^']*)'", raw):
        s = html.unescape(mm.group(1))
        if '"v2_map"' not in s: continue
        try: places = json.loads(s)['data']['places']
        except Exception: continue
        for x in places:
            ll = x.get('latlng') or {}
            pl.append(dict(placeId=str(x.get('placeId', '')), name=x.get('name', ''), address=x.get('address', ''),
                           lat=ll.get('latitude'), lon=ll.get('longitude')))
    MAP_PLACES[link] = pl[:3]
    return html.unescape(re.sub(r'<[^>]+>', ' ', seg)), imgs


def fetch_body(link):
    return fetch_post(link)[0]


# CCL 확인: 박대식/맛집카페_블로그CCL확인_2026-12-04.md 방법 (글 화면의 creativecommons 라이선스 링크).
# 모바일 화면에는 표시가 없어 PC 글 화면 하단(post_footer)을 본다. 원문은 저장하지 않는다.
CCL_KINDS = ('by-nc-nd', 'by-nc-sa', 'by-nc', 'by-nd', 'by-sa', 'by')
PHOTO_CAP = 10  # 글당 내려받는 사진 상한


def ccl_type(link):
    m = re.search(r'blog\.naver\.com/([^/?]+)/(\d+)', link)
    if not m: return '열리지 않음'
    url = (f'https://blog.naver.com/PostView.naver?blogId={m.group(1)}&logNo={m.group(2)}'
           '&redirect=Dlog&widgetTypeCall=true&directAccess=false')
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Macintosh)', 'Referer': 'https://blog.naver.com/'})
    try:
        raw = urllib.request.urlopen(req, timeout=15).read().decode('utf-8', 'ignore')
    except Exception:
        return '열리지 않음'
    k = raw.find('post_footer_contents')
    hit = re.search(r'creativecommons\.org/licenses/([a-z-]+)', raw[k:] if k >= 0 else raw)
    return hit.group(1).upper() if hit and hit.group(1) in CCL_KINDS else '없음'


def download_photos(run, rows):
    """CCL 글 사진만 run-dir/ccl_photos/<가게>/ 에 내려받는다 (Git 제외, 매뉴얼과 같음)."""
    total = 0
    for r in rows:
        if r.get('ccl', '없음') in ('없음', '열리지 않음'): r['photo_files'] = []; continue
        key = re.sub(r'\W+', '_', canon(r['url']).split('blog.naver.com/')[-1])
        d = run / 'ccl_photos' / re.sub(r'[\\/:*?"<>|\s]+', '_', r['store']); d.mkdir(parents=True, exist_ok=True)
        files = []
        for n, u in enumerate(r.get('photos', [])[:PHOTO_CAP], 1):
            ext = (Path(urlparse(u).path).suffix or '.jpg').lower()[:5]
            f = d / f'{key}_{n:02d}{ext}'
            try:
                req = urllib.request.Request(u + '?type=w966', headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://blog.naver.com/'})
                f.write_bytes(urllib.request.urlopen(req, timeout=20).read()); files.append(f.name); time.sleep(0.2)
            except Exception:
                continue
        r['photo_files'] = files; total += len(files)
    return total


def screen(body, plist, target=None):
    """본문 → (가게, 사유). target이 있으면 그 가게로 판정될 때만 통과."""
    nb = norm(body)
    hits = [p for p in plist if p['road'] and norm(p['base']) in nb
            and re.search(re.escape(p['road']) + r'\s*' + re.escape(p['no']) + r'(?!\d)', body)]
    if not hits: return None, 'branch_unverified'
    if len({h['name'] for h in hits}) > 1: return None, 'multiple_places'
    p = hits[0]
    if target and p['name'] != target: return p, 'other_place'
    if AD.search(body): return p, 'ad_marker'
    counts = {k: len(re.findall(v, body)) for k, v in TAGS.items()}
    allowed = CAFE_TAGS if p['kind'] == '카페' else set(TAGS) - {'coffee', 'bakery'}
    tags = [k for k, n in sorted(counts.items(), key=lambda x: -x[1]) if n and k in allowed][:3]
    if not tags: return p, 'menu_context_missing'
    comp = (['friend'] if FRIEND.search(body) else []) + (['family'] if FAMILY.search(body) else [])
    # 사용자 요청 속성 태그 (2026-12-15, attribute_tags.py): 메뉴 · 동행 태그 뒤에 같은 칸으로 적는다
    return dict(p, tags=tags, companion=comp, attrs=attribute_tags.detect(body, p['kind'])), 'ok'


class Review:
    """한 실행 동안 두 범위가 함께 쓰는 중복 대조 집합 (dedupe_across)."""
    def __init__(self, seen):
        self.seen = set(seen)        # 기존 기록·제외 목록
        self.checked = {}            # 이번 실행에서 본 URL → 범위('A'/'B')
        self.hashes = {}             # 본문 해시 → 범위
        self.cross = 0               # B가 A와 겹쳐 건너뛴 수

    def skip(self, key, scope):
        if key in self.seen: return 'duplicate'
        if key in self.checked:
            if self.checked[key] != scope: self.cross += 1
            return 'duplicate_in_run'
        self.checked[key] = scope
        return None

    def same_body(self, body, scope):
        h = hashlib.sha256(norm(body).encode()).hexdigest()
        if h in self.hashes:
            if self.hashes[h] != scope: self.cross += 1
            return True
        self.hashes[h] = scope
        return False


def search(cred, q, start, sort):
    url = 'https://naverapihub.apigw.ntruss.com/search/v1/blog?' + urlencode(dict(query=q, display=100, start=start, sort=sort, format='json'))
    req = urllib.request.Request(url, headers={'X-NCP-APIGW-API-KEY-ID': cred['client_id'], 'X-NCP-APIGW-API-KEY': cred['client_secret']})
    return json.loads(urllib.request.urlopen(req, timeout=20).read()).get('items', [])


def judge(rv, scope, items, plist, reasons, out, limit, target=None, per_store=None):
    for key, link, posted in items:
        if len(out) >= limit: break
        if target and per_store is not None and per_store.get(target, 0) >= GAP_PER_STORE: break
        why = rv.skip(key, scope)
        if why: reasons[why] = reasons.get(why, 0) + 1; continue
        body, imgs = fetch_post(link); time.sleep(0.3)
        if not body or len(body) < 300:
            reasons['body_unavailable'] = reasons.get('body_unavailable', 0) + 1; continue
        if rv.same_body(body, scope):
            reasons['same_body'] = reasons.get('same_body', 0) + 1; continue
        p, why = screen(body, plist, target)
        if why == 'branch_unverified': why = unverified_reason(body, link, plist)
        if why == 'ok' and per_store is not None and per_store.get(p['name'], 0) >= GAP_PER_STORE:
            why = 'store_cap'
        reasons[why] = reasons.get(why, 0) + 1
        if why != 'ok':
            REJECTED.append(dict(scope=scope, url='https://' + key, why=why, map=MAPS.get(link, [])))
        if why == 'ok':
            if per_store is not None: per_store[p['name']] = per_store.get(p['name'], 0) + 1
            lic = ccl_type(link); time.sleep(0.3)
            out.append(dict(url='https://' + key, posted=ymd(posted), store=p['name'], kind=p['kind'], tags=p['tags'], companion=p['companion'],
                            ccl=lic, photos=imgs if lic not in ('없음', '열리지 않음') else []))


def collect(a):
    cred = json.loads(sys.stdin.read())
    day = a.date.replace('-', '')
    run = Path(a.run_dir); run.mkdir(parents=True, exist_ok=True)
    data = load_stores(); plist = places(data); rv = Review(known_urls())
    # A. 전일
    calls_a, items = 0, {}
    for q in QUERIES:
        start = 1
        while calls_a < a.daily_calls and start <= 1000:
            calls_a += 1
            try: rows = search(cred, q, start, 'date')
            except Exception as e:
                print(json.dumps({'error': 'search_failed', 'scope': 'A', 'detail': type(e).__name__}), file=sys.stderr); break
            for it in rows:
                if it.get('postdate') == day and 'blog.naver.com' in it.get('link', ''):
                    items.setdefault(canon(it['link']), (it['link'], it['postdate']))
            if not rows or min(r.get('postdate', '') for r in rows) < day: break
            start += 100
    # A-2. 가게 이름 검색 (2026-12-10): 일반 검색어가 놓친 108곳 글을 같은 게시일로만 더한다.
    calls_s = 0
    for s in data:
        if calls_s >= a.store_calls: break
        calls_s += 1
        try: rows = search(cred, s['name'] + ' 광주', 1, 'date')
        except Exception as e:
            print(json.dumps({'error': 'search_failed', 'scope': 'A-store', 'detail': type(e).__name__}), file=sys.stderr); continue
        for it in rows:
            if it.get('postdate') == day and 'blog.naver.com' in it.get('link', ''):
                items.setdefault(canon(it['link']), (it['link'], it['postdate']))
    calls_a += calls_s
    daily, ra = [], {}
    judge(rv, 'A', [(k, l, d) for k, (l, d) in items.items()], plist, ra, daily, TARGET)
    print(json.dumps({'progress': 'A', 'calls': calls_a, 'candidates': len(items), 'passed': len(daily)}), file=sys.stderr, flush=True)
    # B. 태그 보강
    targets = gap_targets(data)
    gap, rb, per, calls_b, page = [], {}, {}, 0, 1
    while len(gap) < TARGET and calls_b < a.gap_calls and page <= 2:
        for s in targets:
            if len(gap) >= TARGET or calls_b >= a.gap_calls: break
            if per.get(s['name'], 0) >= GAP_PER_STORE: continue
            calls_b += 1
            try: rows = search(cred, s['name'] + ' 광주', 1 + (page - 1) * 100, 'sim')
            except Exception as e:
                print(json.dumps({'error': 'search_failed', 'scope': 'B', 'detail': type(e).__name__}), file=sys.stderr); continue
            cand = [(canon(it['link']), it['link'], it.get('postdate', '')) for it in rows if 'blog.naver.com' in it.get('link', '')][:GAP_FETCH]
            judge(rv, 'B', cand, plist, rb, gap, TARGET, target=s['name'], per_store=per)
            print(json.dumps({'progress': 'B', 'calls': calls_b, 'passed': len(gap)}), file=sys.stderr, flush=True)
        page += 1
    cred.clear()
    final_check(daily, gap)
    before = {s['name']: set(k for k in TASTE_KEYS if s.get('themes', {}).get(k, 0) > 0) for s in data}
    gained = sorted({r['store'] for r in gap})
    photos = download_photos(run, daily + gap)
    by_type = {}
    for r in daily + gap: by_type[r['ccl']] = by_type.get(r['ccl'], 0) + 1
    summary = dict(date=a.date, checked_at=datetime.now().isoformat(timespec='seconds'), target_each=TARGET,
                   daily=dict(calls=calls_a, store_calls=calls_s, candidates=len(items), passed=len(daily), reasons=ra),
                   gap=dict(targets=len(targets), calls=calls_b, passed=len(gap), stores=len(gained), reasons=rb),
                   cross_duplicates=rv.cross,
                   ccl=dict(checked=len(daily + gap), with_ccl=sum(r['ccl'] not in ('없음', '열리지 않음') for r in daily + gap),
                            by_type=by_type, photos=photos),
                   companion={k: sum(k in r['companion'] for r in daily + gap) for k in ('friend', 'family')})
    (run / 'passed.json').write_text(json.dumps(daily, ensure_ascii=False, indent=1))
    (run / 'rejected.json').write_text(json.dumps(REJECTED, ensure_ascii=False, indent=1))
    (run / 'candidates.json').write_text(json.dumps(sorted(CANDIDATES.values(), key=lambda c: (-c['posts'], c['m'])), ensure_ascii=False, indent=1))
    (run / 'gap_passed.json').write_text(json.dumps(gap, ensure_ascii=False, indent=1))
    (run / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False))


def existing_rows():
    rows = []
    for l in STORELIST.read_text().splitlines():
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        if l.startswith('| ') and len(c) == 7 and re.match(r'^[A-Z]\d{4}-\d{3}$', c[0]):
            u = re.search(r'https?://[^\s)]+', c[6])
            rows.append((c[0], canon(u.group(0)) if u else ''))
    return rows


def final_check(daily, gap, new_ids=()):
    """기존 행 + A + B의 정규화 URL·수집 ID가 모두 고유해야 한다. 아니면 기록하지 않고 중단."""
    old = existing_rows()
    urls = [u for _, u in old] + [canon(r['url']) for r in daily + gap]
    ids = [i for i, _ in old] + list(new_ids)
    dup_u = {u for u in urls if urls.count(u) > 1}
    dup_i = {i for i in ids if ids.count(i) > 1}
    if dup_u or dup_i:
        raise SystemExit(json.dumps({'stop': '중복 발견, 기록하지 않음', 'urls': sorted(dup_u)[:5], 'ids': sorted(dup_i)[:5]}, ensure_ascii=False))


CANDIDATE_FILE = ROOT / 'research/store-candidates.json'


def merge_candidates(run, day):
    """도보권 안 108곳 밖 가게 후보를 누적한다 (2026-12-11). 원문 URL·작성자는 넣지 않는다. 추천 후보 추가 여부는 미정."""
    f = run / 'candidates.json'
    if not f.exists(): return
    old = json.loads(CANDIDATE_FILE.read_text()) if CANDIDATE_FILE.exists() else {'note': '', 'stores': []}
    by = {c['placeId']: c for c in old['stores']}
    for c in json.loads(f.read_text()):
        o = by.setdefault(c['placeId'], dict(placeId=c['placeId'], name=c['name'], address=c['address'], m=c['m'],
                                             posts=0, days={}, first_seen=day))
        o['posts'] += c['posts']; o['days'][day] = o['days'].get(day, 0) + c['posts']; o['last_seen'] = day
    old['note'] = ('지점 확인 부족 글의 지도 카드에서 모은 가게 중 5·18민주광장 직선 1.3km(도보 약 20분) 안이고 108곳에 없는 곳. '
                   '글 수는 해당 게시일 블로그 글 수, m은 직선거리(근사). 업종·영업·공식 주소 확인 전이며 추천 후보 추가는 미정. '
                   '생성: collect_daily.py write.')
    old['stores'] = sorted(by.values(), key=lambda c: (-c['posts'], c['m']))
    CANDIDATE_FILE.write_text(json.dumps(old, ensure_ascii=False, indent=1) + '\n')


def write(a):
    run = Path(a.run_dir)
    s = json.loads((run / 'summary.json').read_text())
    daily = json.loads((run / 'passed.json').read_text())
    gap = json.loads((run / 'gap_passed.json').read_text()) if (run / 'gap_passed.json').exists() else []
    mmdd = s['date'][5:7] + s['date'][8:10]
    # 같은 게시일을 다시 수집하면 기존 마지막 번호 다음부터 매긴다 (2026-12-10: 가게 이름 검색 추가 수집)
    last = lambda pre: max([int(i[-3:]) for i, _ in existing_rows() if i.startswith(f'{pre}{mmdd}-')], default=0)
    n0, t0 = last('N'), last('T')
    for i, r in enumerate(daily, n0 + 1): r['id'], r['date'] = f'N{mmdd}-{i:03d}', s['date']
    # 보강(T) 게시일 = 검색 결과 postdate (2026-12-08 수정: 그 전 실행은 저장하지 않아 글 화면에서 다시 채움)
    for i, r in enumerate(gap, t0 + 1): r['id'], r['date'] = f'T{mmdd}-{i:03d}', r.get('posted') or '확인 못 함'
    final_check(daily, gap, [r['id'] for r in daily + gap])
    rows = ''.join(f"| {r['id']} | {r['date']} | {r['store']} | {ko_cell(r['tags'] + r['companion'] + r.get('attrs', []))} | 가게 분류 근거만 반영 | {AD_NOTE} | [원문]({r['url']}) |\n" for r in daily + gap)
    t = STORELIST.read_text()
    marker = '\n## 누적 장소'
    i = t.index(marker) if marker in t else len(t)
    head = t[:i].rstrip('\n') + '\n'
    STORELIST.write_text(head + rows + t[i:])
    src = SOURCES.read_text()
    extra = ' 추가' if n0 or t0 else ''
    block = f"\n\n### {mmdd}{extra} 수집 출처 (전일 {len(daily)}건 · 태그 보강 {len(gap)}건, 수집일 {s['checked_at'][:10]})\n\n" \
            "- 전일(N): 게시일 = 전일. 태그 보강(T): 태그 부족 가게 이름 검색, 게시일 제한 없음. 두 범위는 같은 실행에서 URL·본문 해시로 중복 대조했다.\n" \
            "- 분류 태그는 본문 키워드 상위 최대 3개 **(상상)**, friend·family는 동행 표현 탐지. 제목·본문·작성자·관계·인원은 보관하지 않음.\n\n" \
            "| ID | 확인 가게 | 범위 | 분류 태그(상상) | 동행 | 원문 |\n|---|---|---|---|---|---|\n" + \
            ''.join(f"| {r['id']} | {r['store']} | {'전일' if r['id'][0] == 'N' else '태그 보강'} | {' · '.join(LABEL[x] for x in r['tags'])} | {' · '.join(LABEL[x] for x in r['companion']) or '-'} | [원문]({r['url']}) |\n" for r in daily + gap)
    k = src.index('## 누적 수집 출처'); nxt = src.find('\n## ', k + 5)
    SOURCES.write_text(src[:nxt] + block.rstrip('\n') + '\n' + src[nxt:] if nxt > 0 else src.rstrip('\n') + block)
    ccl_rows = [r for r in daily + gap if r.get('ccl', '없음') not in ('없음', '열리지 않음')]
    if ccl_rows:
        day = s['checked_at'][:10]
        f = ROOT / 'research' / CCL_NAME.format(day)
        if not f.exists():  # 가장 최근 파일의 머리말·표 제목을 가져와 새 파일을 연다
            prev = sorted((ROOT / 'research').glob(CCL_NAME.format('*')))[-1].read_text()
            head = prev[:prev.index('|---')] + prev[prev.index('|---'):].split('\n')[0] + '\n'
            first, rest = head.split('\n', 1)  # 지난 실행 날짜가 든 안내 줄은 빼고 제목 날짜만 바꾼다
            rest = '\n'.join(l for l in rest.split('\n') if not re.search(r'\d{4}-\d{2}-\d{2}', l) or l.startswith('- 12-04'))
            f.write_text(re.sub(r'\(\d{4}-\d{2}-\d{2} 실행분\)', f'({day} 실행분)', first) + '\n' + rest)
        f.write_text(f.read_text().rstrip('\n') + '\n' + ''.join(
            f"| {r['id']} | {r['store']} | {canon(r['url']).split('/')[1]} | [원문]({r['url']}) | {r['ccl']} | "
            f"{'X' if 'NC' in r['ccl'] else 'O'} | {'X' if 'ND' in r['ccl'] else 'O'} | {len(r.get('photo_files', []))} | {day} | 확인 못 함 |\n"
            for r in ccl_rows))
    merge_candidates(run, s['date'])
    import storelist_places
    storelist_places.main()
    print(json.dumps({'written': len(daily) + len(gap), 'daily': len(daily), 'gap': len(gap), 'ccl': len(ccl_rows)}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('collect'); c.add_argument('--date', required=True); c.add_argument('--run-dir', required=True)
    c.add_argument('--daily-calls', type=int, default=30); c.add_argument('--store-calls', type=int, default=133); c.add_argument('--gap-calls', type=int, default=60)
    w = sub.add_parser('write'); w.add_argument('--run-dir', required=True)
    a = ap.parse_args()
    collect(a) if a.cmd == 'collect' else write(a)


if __name__ == '__main__':
    sys.path.insert(0, str(HERE))
    main()
