"""OAJ 시뮬레이션 → Supabase 반영용 CSV · SQL 만들기 (신희연, Claude 보조, 2026-12-14)

읽는 파일 (저장소 루트 기준)
  - 신희연/project/oaj-simulation/appscript/Data.gs   → stores (가게 108곳 + 이후 추가분)
  - 신희연/research/storelist.md "## 수집한 글"        → posts, post_tags
  - 신희연/research/맛집카페_블로그CCL확인_*.md          → posts.ccl
쓰는 파일
  - 신희연/db/csv/{tags,stores,posts,post_tags}.csv     (저장소에 커밋)
  - <SQL 폴더>/{stores,posts,post_tags,tags_count}.sql  (Supabase SQL 편집기에 붙여 넣을 것, 커밋하지 않음)

실행: python3 -I 신희연/db/build_supabase.py <저장소 루트> <SQL 폴더>
  - insert는 모두 "on conflict do nothing"이라 여러 번 실행해도 겹쳐 들어가지 않아요 (새 행만 들어가요)
  - 기존 행 내용(주소 · 도보 분 등)이 바뀐 것은 반영하지 않아요. 바꿀 때는 SQL 편집기에서 따로 update 해요
  - 가게 이름이 Data.gs에 없는 글은 넣지 않고 "unmatched"로 출력해요. 같은 가게의 다른 이름이면 stores.aliases에 채우고 다시 실행해요
표 설계: 신희연/db/store-schema.md · 표 만들기 SQL: 신희연/db/store-schema.sql
"""
import collections, csv, glob, json, pathlib, re, sys

root = pathlib.Path(sys.argv[1]).resolve()
sql_dir = pathlib.Path(sys.argv[2]).resolve()
out = root / '신희연/db/csv'
R = root / '신희연/research'
out.mkdir(parents=True, exist_ok=True)
sql_dir.mkdir(parents=True, exist_ok=True)

stores = json.loads(re.search(r'var STORES = (\[.*\]);', (root / '신희연/project/oaj-simulation/appscript/Data.gs').read_text(encoding='utf-8')).group(1))
plain = lambda s: re.sub(r'\s+', '', re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s or '')).lower()

# 기존 stores.csv의 aliases(다른 이름)는 지우지 않고 이어받아요
old_alias = {}
if (out / 'stores.csv').exists():
    for r in csv.DictReader(open(out / 'stores.csv', encoding='utf-8')):
        a = r.get('aliases', '').strip('{}')
        old_alias[r['id']] = [x.strip().strip('"') for x in a.split(',') if x.strip()]
by_name = {}
for s in stores:
    by_name[plain(s['name'])] = s['id']
    for a in old_alias.get(s['id'], []):
        by_name.setdefault(plain(a), s['id'])

# ④ 태그 (storelist.md 분류 태그 한국어 ↔ 키). 새 태그가 생기면 여기와 Supabase tags에 한 줄 더해요
TAGS = [('concept', '공간 콘셉트', '공간', 'concept', 'Q3 카페 취향'), ('soup', '국물', '음식', 'soup', 'Q2 따뜻한 국물'),
        ('dessert', '디저트', '카페', 'dessert', 'Q3 카페 취향'), ('noodle', '면', '음식', 'quick', 'Q2 가볍고 빠르게'),
        ('family', '가족 동행', '동행', '', '누구와 왔어요?'), ('coffee', '커피', '카페', 'coffee', 'Q3 카페 취향'),
        ('friend', '친구 동행', '동행', '', '누구와 왔어요?'), ('rice', '한 그릇', '음식', 'quick', 'Q2 가볍고 빠르게'),
        ('grill', '고기 구이', '음식', 'grill', 'Q2 고기·술 한잔'), ('western', '양식', '음식', 'western', 'Q2 양식·멕시칸'),
        ('bakery', '베이커리', '카페', 'bakery', 'Q3 카페 취향'), ('taco', '멕시칸', '음식', 'taco', 'Q2 양식·멕시칸')]
# 사용자 요청 속성 태그 27개 (2026-12-15, attribute-tags.sql과 같은 값). 표에는 storelist_tags.py의 · 없는 이름으로 적어요
# (key, label, kind, calc_key, question(맞는 가게), words, ask_words)
ATTR_TAGS = [
    ('spacious', '넓은 공간', '편의', '', '둘 다', '넓다 · 넓은 · 좌석이 많 · 테이블 간격 · 대형 카페', '넓은 · 큰 · 자리 많은 · 여유 있는'),
    ('floors', '여러 층', '편의', '', '카페', '2층 · 3층 · 복층 · 층마다', '층 많은 · 복층'),
    ('terrace', '테라스 · 루프탑', '편의', '', '둘 다', '테라스 · 루프탑 · 야외 좌석 · 마당', '테라스 · 루프탑 · 야외'),
    ('window_view', '창가 · 뷰', '편의', '', '카페', '통창 · 창가 자리 · 뷰가 · 전망', '뷰 좋은 · 창가 · 통창'),
    ('quiet', '조용한', '편의', '', '둘 다', '조용 · 한적 · 차분 · 대화하기 좋', '조용한 · 한적한 · 대화하기 좋은'),
    ('work', '작업 · 공부', '편의', '', '카페', '콘센트 · 노트북 · 작업하기 · 공부하기 · 카공', '노트북 · 작업 · 공부 · 카공 · 콘센트'),
    ('parking', '주차', '편의', '', '둘 다', '주차 가능 · 주차장 · 발렛 · 주차 지원', '주차 · 차 가지고 · 차를 가지고 · 자차 · 운전'),
    ('kids', '아이 편의', '편의', '', '둘 다', '아기 의자 · 유아 의자 · 키즈 메뉴 · 수유 · 유모차', '아이랑 · 아기 의자 · 유모차'),
    ('pet', '반려동물 동반', '편의', '', '둘 다', '애견 동반 · 반려견 동반 · 펫 프렌들리', '강아지 · 반려견 · 애견'),
    ('group', '단체 · 모임', '편의', '', '식사', '단체석 · 룸 · 모임 · 회식 · 대관', '단체 · 모임 · 회식 · 룸'),
    ('solo', '혼자 가기 좋은', '편의', '', '둘 다', '혼밥 · 혼카페 · 바 좌석 · 1인석 · 1인 메뉴', '혼자 · 혼밥 · 1인'),
    ('reservation', '예약 가능', '편의', '', '식사', '예약 · 캐치테이블 · 테이블링 · 네이버 예약', '예약'),
    ('no_break', '브레이크타임 없음', '편의', '', '식사', '브레이크타임 없 · 노브레이크', '브레이크타임 · 노브레이크 · 오후 3시 · 오후 4시 · 애매한 시간'),
    ('takeout', '포장 · 테이크아웃', '편의', '', '둘 다', '포장 · 테이크아웃 · 투고', '포장 · 테이크아웃'),
    ('local_food', '광주 향토 음식', '음식', '', '식사', '떡갈비 · 오리탕 · 상추튀김 · 육전 · 주먹밥 · 보리밥 · 광주 대표 · 향토', '광주 음식 · 꼭 먹어야 · 꼭 먹 · 현지 · 향토 · 광주 대표'),
    ('brunch', '브런치 · 아침', '음식', '', '둘 다', '브런치 · 아침 식사 · 모닝 · 일찍 문', '브런치 · 아침 · 일찍'),
    ('not_spicy', '안 매운 메뉴', '음식', '', '식사', '안 맵 · 순한 맛 · 맵기 조절 · 아이도 먹기 좋', '안 매운 · 순한 · 아이가 먹을'),
    ('drinks', '술 한잔', '음식', '', '식사', '맥주 · 낮맥 · 하이볼 · 와인 · 술 한잔 · 안주', '술 · 한잔 · 맥주 · 와인'),
    ('vegan', '채식 메뉴', '음식', '', '둘 다', '비건 · 채식 · 베지테리언 · 고기 없는 메뉴', '채식 · 비건 · 고기 안 먹'),
    ('hearty', '양 많은', '음식', '', '식사', '양이 많 · 푸짐 · 든든 · 배부르', '양 많은 · 양이 많 · 배고픈 · 배 고픈 · 든든한'),
    ('couple', '데이트 동행', '동행', '', '둘 다', '데이트 · 커플 · 연인 · 남자친구 · 여자친구', '데이트 · 연인 · 커플'),
    ('budget', '가성비', '가격', '', '둘 다', '가성비 · 저렴 · 착한 가격 · 가격 대비', '가성비 · 싼 · 저렴한 · 만 원'),
    ('special_day', '특별한 날', '가격', '', '식사', '기념일 · 코스 요리 · 오마카세 · 특별한 날', '기념일 · 특별한 · 분위기 있는'),
    ('fast_serve', '빨리 나오는', '편의', '', '식사', '금방 나와 · 빨리 나와 · 회전이 빠르', '빨리 먹 · 빨리 나오 · 금방 먹 · 시간 없 · 기차 타기 전 · 기차 시간'),
    ('souvenir', '선물 · 포장용', '편의', '', '카페', '선물 · 기념품 · 선물 세트 · 박스 포장 · 사 가기 좋', '선물 · 사 갈 · 사 가 · 기념품'),
    ('photo', '사진 잘 나오는', '공간', '', '둘 다', '사진 맛집 · 포토존 · 인생샷 · 사진이 잘 나와 · 인스타 감성', '사진 · 인스타 · 포토존'),
    ('comfy', '오래 쉬기 좋은', '공간', '', '카페', '편안 · 아늑 · 오래 머물 · 의자가 편 · 쾌적', '오래 앉 · 오래 머물 · 쉬기 · 쉴 곳 · 쉬어 · 아늑한'),
]
sys.path.insert(0, str(root / '신희연/ax/automation'))
from storelist_tags import KEY as STORELIST_KEY  # noqa: E402  표의 한국어 이름(속성 태그 포함) → 키
label2key = {**{t[1]: t[0] for t in TAGS}, **STORELIST_KEY}
TAGS = [t + ('', '') for t in TAGS] + ATTR_TAGS  # words · ask_words 칸을 맞춰요

ccl = {}
for f in sorted(glob.glob(str(R / '맛집카페_블로그CCL확인_*.md'))):
    for line in open(f, encoding='utf-8'):
        c = [x.strip() for x in line.split('|')[1:-1]]
        if len(c) >= 5 and re.match(r'[A-Z]\d{4}-\d+$', c[0]):
            ccl[c[0]] = '있음' if c[4].startswith('BY') else '확인 못 함'

EVID = {'가게 사실만 반영': '가게 사실', '가게 분류 근거만 반영': '분류 근거'}
def ad_of(s):
    if re.search(r'(협찬|제공|광고).*(표식|표현) 있음|#광고', s): return '표식 있음'
    if '미탐지' in s: return '미탐지'
    if '자비 결제' in s: return '자비 결제 표기'
    return '확인 못 함'

text = (R / 'storelist.md').read_text(encoding='utf-8').split('## 누적 장소')[0]
posts, ptags, seen_url = [], [], set()
unmatched, unknown_tag, dup = collections.Counter(), collections.Counter(), 0
for line in text.splitlines():
    c = [x.strip() for x in line.split('|')[1:-1]]
    if len(c) != 7 or not re.match(r'[A-Z]\d{4}-\d+$', c[0]):
        continue
    pid, date, shop, tags, applied, ad, src = c
    sid = by_name.get(plain(shop))
    if not sid:
        unmatched[shop] += 1; continue
    url = re.sub(r'^https?://m\.', 'https://', re.search(r'https?://[^\s)]+', src).group(0)).rstrip('/')
    if url in seen_url:
        dup += 1; continue
    seen_url.add(url)
    m = re.match(r'[A-Z](\d\d)(\d\d)', pid)
    # 수집일 = 수집 ID의 날짜 (예: N1210 → 2026-12-10). 실제 실행일과 하루 차이가 날 수 있어요 (상상)
    posts.append([pid, sid, date, f'2026-{m.group(1)}-{m.group(2)}', url, EVID.get(applied, '분류 근거'), ad_of(ad), ad, ccl.get(pid, '확인 못 함'), ''])
    keys = []
    for t in (x.strip() for x in tags.split('·')):
        if not t: continue
        k = label2key.get(t)
        if not k: unknown_tag[t] += 1; continue
        if k not in keys: keys.append(k)
    # 판정 · 어디서: storelist에 구분이 없어 모두 '분류 근거' · '본문' (상상)
    ptags += [[pid, k, '분류 근거', '본문'] for k in keys]

ad_by_post = {p[0]: p[6] for p in posts}
count = collections.Counter(k for pid, k, *_ in ptags if ad_by_post[pid] != '표식 있음')
stores_rows = [[s['id'], s['name'], '{' + ','.join('"' + a + '"' for a in old_alias.get(s['id'], [])) + '}', s['kind'], s['addr'], '', '', s['walk'],
                str(bool(s['wait'])).lower(), '예' if s['late'] else '확인 못 함', '확인 못 함', ''] for s in stores]

def write_csv(name, header, rows):
    with open(out / name, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
H = {'tags': ['key', 'label', 'kind', 'calc_key', 'question', 'words', 'ask_words', 'post_count'],
     'stores': ['id', 'name', 'aliases', 'kind', 'address', 'lat', 'lng', 'walk_min', 'waiting', 'late', 'status', 'checked_on'],
     'posts': ['id', 'store_id', 'posted_on', 'collected_on', 'url', 'evidence', 'ad', 'ad_note', 'ccl', 'search_query'],
     'post_tags': ['post_id', 'tag_key', 'verdict', 'source']}
write_csv('tags.csv', H['tags'], [list(t) + [count[t[0]]] for t in TAGS])
write_csv('stores.csv', H['stores'], stores_rows)
write_csv('posts.csv', H['posts'], posts)
write_csv('post_tags.csv', H['post_tags'], ptags)

def lit(v, col):
    if v == '' or v is None: return 'null'
    if col == 'walk_min': return str(int(v))
    if col == 'waiting': return 'true' if v == 'true' else 'false'
    if col == 'aliases': return "'" + str(v).replace("'", "''") + "'::text[]"
    return "'" + str(v).replace("'", "''") + "'"
PK = {'stores': '(id)', 'posts': '(id)', 'post_tags': '(post_id, tag_key, source)'}
for t, rows in (('stores', stores_rows), ('posts', posts), ('post_tags', ptags)):
    cols = H[t]
    vals = ',\n'.join('(' + ','.join(lit(r[i], c) for i, c in enumerate(cols)) + ')' for r in rows)
    (sql_dir / f'{t}.sql').write_text(f"insert into public.{t} ({', '.join(cols)}) values\n{vals}\non conflict {PK[t]} do nothing;\n"
                                      f"select '{t}' as tbl, count(*) as n from public.{t};\n", encoding='utf-8')
# 근거 블로그 수 다시 세기 + 이어받은 aliases를 표에도 맞추기
alias_sql = ''.join(f"update public.stores set aliases = {lit(r[2], 'aliases')} where id = {lit(r[0], 'id')} and aliases is distinct from {lit(r[2], 'aliases')};\n"
                    for r in stores_rows if r[2] != '{}')
(sql_dir / 'tags_count.sql').write_text(alias_sql + """update public.tags t set post_count = coalesce(x.n, 0)
from (select t2.key, count(distinct pt.post_id) as n
      from public.tags t2
      left join public.post_tags pt on pt.tag_key = t2.key and pt.verdict in ('긍정','분류 근거')
      left join public.posts p on p.id = pt.post_id and p.ad <> '표식 있음'
      where p.id is not null or pt.post_id is null
      group by t2.key) x
where x.key = t.key;
select key, post_count from public.tags order by post_count desc;
""", encoding='utf-8')

print(json.dumps({'stores': len(stores_rows), 'posts': len(posts), 'post_tags': len(ptags), 'dup_url': dup,
                  'unmatched': dict(unmatched), 'unknown_tag': dict(unknown_tag), 'tag_post_count': dict(count)}, ensure_ascii=False))
