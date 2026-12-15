"""storelist 1·2부 후기와 누적 수집 표의 모든 행으로 Apps Script 가게 데이터를 재생성한다 (네트워크 없음).
누적 수집은 분류 근거(themes)에 더하고, friend/family 동행 태그(2026-12-02~)만 동행 signals에 더한다. 후기 수 n·긍정 tags에는 더하지 않는다."""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = '신희연/research/storeresearch-record.md'  # 1·2부 가게·후기 (2026-12-02 storelist.md에서 분리)
LEDGER = '신희연/research/storelist.md'  # 수집한 맛집 데이터 표만
REFS = '신희연/research/storelist(출처).md'
sys.path.insert(0, str(ROOT / '신희연/ax/automation'))
from storelist_tags import ATTR, keys  # noqa: E402  표의 한국어 태그 → 내부 키 (2026-12-08)
# taste-question-tags.md Q2·Q3·Q5의 제목 분류어. 긍정 평가와 구분한다.
PATTERNS = {
    'soup': r'국밥|순대국|순댓국|뚝배기|찌개|뚝불|감자탕|오리탕|칼국수|수제비|해장|샤브|훠궈|쌀국수',
    'western': r'오믈렛|오므라이스|파스타|함박|양식|브런치|피자|스테이크(?!솥밥)|뇨끼|에그베네딕트|버거',
    'taco': r'타코(?!야끼|야키)|멕시|퀘사디아|치미창가|나초|파히타|화이타',
    'beer': r'맥주|낮맥|낮술|소주|야장',
    'quick': r'라멘|라면|소바|쌀국수|칼국수|덮밥|카이센동|가츠동|부타동|솥밥|비빔밥|돈까스|돈카츠|분식',
    'grill': r'삼겹|갈비(?!솥밥|덮밥)|고기집|고깃집|고기구이',
    'coffee': r'로스터리|블루리본|필터|드립|스페셜티|바리스타|커피\s*맛집|커피에\s*진심|라떼\s*맛|커피가\s*진짜\s*맛있',
    'dessert': r'디저트|케이크|케익|빙수|푸딩|파블로바|무스|프레지에|조각',
    'concept': r'감성|미국\s*아파트|힙한|빈티지|간판없|특이한|반전매력|느좋|코지|한옥',
    'bakery': r'베이글|쿠키|휘낭시에|구움과자|소금빵|굴뚝빵|꽈배기|베이커리',
    'late': r'심야|늦게|새벽|밤늦|야간|밤\s*\d|\d\s*시까지|노브레이크|브레이크\s*타임\s*없',
    'wait': r'웨이팅|오픈런|대기',
    'solo': r'혼밥|혼카페|혼자', 'couple': r'데이트|커플',
    'friend': r'친구와|친구랑|친구들과', 'family': r'모임|가족|아기랑|아이와|회식|룸',
}


# storelist.md '누적 수집 전체' 표의 분류 태그 키 → taste-question-tags.md 문항 키
# 새 수집은 새 부를 만들지 않고 이 표에 행을 추가한다. 이 함수는 표 이름·부 번호가 아니라 열 이름으로 모든 행을 읽는다.
COLLECTION_TAGS = {'soup': 'soup', 'noodle': 'quick', 'rice': 'quick', 'western': 'western', 'taco': 'taco',
                   'grill': 'grill', 'coffee': 'coffee', 'dessert': 'dessert', 'bakery': 'bakery', 'concept': 'concept'}
HEADER_ALIASES = {'연결 가게': '가게', '검수한 분류 태그': '분류 태그'}
COLLECTION_HEADERS = {'수집 ID', '게시일', '가게', '분류 태그', '추천 반영', '출처'}
# 2026-12-02 사용자 지정: 누적 수집에서 친구·가족 동행이 본문에 드러난 글은 분류 태그 칸에 friend/family를 함께 적고 동행 신호(signals)에 더한다.
# 개인 관계·인원·이름은 저장하지 않고 동행 유형만 남긴다.
COMPANION_TAGS = {'friend', 'family'}
APPLIED = {'가게 사실만 반영', '가게 분류 근거만 반영', '가게 분류 보조 근거만 연결', '분류 근거 반영', '반영'}


def collection_rows(text):
    body = text.split('\n## 부록', 1)[0]
    rows, seen_ids, seen_urls, headers = [], set(), set(), None
    for line in body.splitlines():
        if line.startswith('#'):
            headers = None
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in re.split(r'(?<!\\)\|', line)[1:-1]]
        cells = [HEADER_ALIASES.get(c, c) for c in cells]
        if COLLECTION_HEADERS.issubset(cells):
            headers = cells
            continue
        if not headers or len(cells) != len(headers) or all(re.fullmatch(r'[- :]+', c or '-') for c in cells):
            continue
        e = dict(zip(headers, cells))
        if e['추천 반영'] not in APPLIED:
            continue
        if re.search(r'(?:협찬|제공).*(?:표현 있음|표식 있음|확인됨)|#광고', e.get('광고 검토', '')):
            continue
        url = re.search(r'https?://[^\s)<>]+', e['출처'])
        assert url, ('출처 URL 확인 못 함', e['수집 ID'])
        key = re.sub(r'^https?://(m\.)?', '', url.group(0)).rstrip('/')
        if e['수집 ID'] in seen_ids or key in seen_urls:
            continue
        seen_ids.add(e['수집 ID']); seen_urls.add(key)
        tags = keys(e['분류 태그'])
        companion = [t for t in tags if t in COMPANION_TAGS]
        # 사용자 요청 속성 태그(2026-12-15)는 Supabase에서만 쓰고 앱 분류 근거(themes)에는 더하지 않는다
        tags = [t for t in tags if t not in COMPANION_TAGS and t not in ATTR]
        unknown = [t for t in tags if t not in COLLECTION_TAGS]
        assert not unknown, (e['수집 ID'], unknown)
        rows.append(dict(id=e['수집 ID'], date=e['게시일'], name=plain(e['가게']), tags=tags, companion=companion))
    return rows


def plain(s):
    return re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', s).replace('**', '').strip()


def field(block, label):
    m = re.search(r'^- ' + re.escape(label) + r':\s*(.*)$', block, re.M)
    return m.group(1).strip() if m else ''


UNMATCHED = []


def build():
    text = (ROOT / SOURCE).read_text()
    refs_text = (ROOT / REFS).read_text()
    refs = {}
    headings = list(re.finditer(r'^#{2,5}\s+([^\n]+)', refs_text, re.M))
    for i, h in enumerate(headings):
        ids = re.findall(r'\bS\d{3}\b', h.group(1))
        block = refs_text[h.end():headings[i+1].start() if i+1 < len(headings) else len(refs_text)]
        urls = re.findall(r'https?://[^\s)<>]+', field(block, 'URL'))
        if not ids or not urls or not field(block, '자료 이름'):
            continue
        for rid in ids:
            refs[rid] = dict(id=rid, url=urls[0], title=plain(field(block, '자료 이름')),
                             name=re.sub(r'^S\d{3}\s*[·.]?\s*', '', h.group(1)).strip(),
                             positive=field(block, '추천용 긍정 집계 태그') or field(block, '분석 태그 / 긍정(+1)'),
                             negative=' '.join(field(block, k) for k in ['긍정에서 제외한 부정 태그', '긍정에서 제외한 혼합 태그', '분석 태그 / 부정(0)', '분석 태그 / 혼합(0)']))
    # Column-name mapping handles the differently shaped tables; never positional regex matching.
    out, headers, category = [], [], None
    for line in text.split('\n## 누적 수집', 1)[0].split('\n## 3부.', 1)[0].splitlines():
        if line.startswith('#'):
            headers = []
            if re.match(r'^#{3,5}\s*카페', line): category = '카페'
            if re.match(r'^#{3,5}\s*맛집', line): category = '맛집'
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in re.split(r'(?<!\\)\|', line)[1:-1]]
        if any('도보' in c for c in cells) and any(c in ('장소', '가게') for c in cells):
            headers = cells
            continue
        if not headers or len(cells) != len(headers) or all(re.fullmatch(r'[- :]+', c or '-') for c in cells):
            continue
        row = dict(zip(headers, cells))
        kind = row.get('업종', category)
        if kind not in ('맛집', '카페'):
            continue
        name = plain(row.get('장소') or row.get('가게', ''))
        ids = re.findall(r'\bS\d{3}\b', cells[0]) or [rid for rid, r in refs.items() if r['name'] == name]
        reviews = [refs[rid] for rid in ids if rid in refs]
        assert len(reviews) == len(ids), (name, ids)
        walk = next(v for k, v in row.items() if '도보' in k)
        tags, titles, signals = {}, {}, {}
        for r in reviews:
            title = re.sub(r'MZ\s*라면|아카이타코|타코야[끼키]', '', r['title'].replace(name, ''))
            for key, pattern in PATTERNS.items():
                if re.search(pattern, title, re.I):
                    titles[key] = titles.get(key, 0) + 1
            positive = [x.strip() for x in r['positive'].split(',') if x.strip() not in ('—', '없음', '')]
            for t in positive:
                if t not in r['negative']:
                    tags[t] = tags.get(t, 0) + 1
            for word, key in [('혼자 이용', 'solo'), ('데이트·커플', 'couple'), ('양·든든함', 'portion')]:
                if word in r['positive'] and word not in r['negative']:
                    signals[key] = signals.get(key, 0) + 1
        themes = {k: v for k, v in titles.items() if k in ('soup','western','taco','beer','quick','grill','coffee','dessert','concept','bakery')}
        if signals.get('portion'): themes['portion'] = signals['portion']
        place_type = row.get('플레이스 업종', '')
        if place_type == '베이커리': themes['bakery'] = max(1, themes.get('bakery', 0))
        if place_type == '샤브샤브': themes['soup'] = max(1, themes.get('soup', 0))
        if place_type in ('일본식라면','덮밥','종합분식','돈가스'): themes['quick'] = max(1, themes.get('quick', 0))
        for k in ('solo','couple','friend','family'):
            signals[k] = max(signals.get(k, 0), titles.get(k, 0))
        negative_wait = any('대기' in r['negative'] or '웨이팅' in r['negative'] for r in reviews)
        rid = ids[0] if len(ids) == 1 else 'venue-' + hashlib.sha256(name.encode()).hexdigest()[:10]
        out.append(dict(id=rid, name=name, kind='식사' if kind == '맛집' else '카페', type=place_type,
                        addr=row.get('주소', '').replace('전남광주', '광주'), walk=int(re.search(r'(\d+)\s*분', walk).group(1)),
                        n=len({r['url'] for r in reviews}), tags=tags, themes=themes, titleTags=titles, signals=signals,
                        wait=negative_wait or bool(titles.get('wait')), late=bool(titles.get('late')),
                        ad=row.get('광고', row.get('광고 예 / 클립 고지', '확인 못 함')),
                        refs=[dict(id=r['id'], url=r['url']) for r in reviews], source=SOURCE))
    by_name = {x['name']: x for x in out}
    unmatched = []
    for row in collection_rows((ROOT / LEDGER).read_text()):
        x = by_name.get(row['name'])
        if not x:
            unmatched.append(row['id'] + ' ' + row['name'])
            continue
        info = x.setdefault('collection', {'posts': 0, 'ids': []})
        info['posts'] += 1; info['ids'].append(row['id'])
        for key in {COLLECTION_TAGS[t] for t in row['tags']}:
            x['themes'][key] = x['themes'].get(key, 0) + 1
        for key in set(row['companion']):
            x['signals'][key] = x['signals'].get(key, 0) + 1
            info.setdefault('companion', {}); info['companion'][key] = info['companion'].get(key, 0) + 1
    UNMATCHED[:] = unmatched
    assert len(out) == 133, len(out)  # 108곳 + 2026-12-15 승격 25곳
    assert len({x['name'] for x in out}) == 133
    assert {f'S{i}' for i in range(201, 301)} <= {r['id'] for x in out for r in x['refs']}
    return out


if __name__ == '__main__':
    data = build()
    header = '/** Generated by build_data.py. Source: storeresearch-record.md + storelist(출처).md 1·2부, storelist.md 수집 표(분류·동행 태그).\n * tags: 긍정 후기 건수; titleTags/themes: 제목·업종·누적 수집 분류 근거(긍정 아님). collection: 누적 수집 글 수·ID. n: 서로 다른 후기 URL 수.\n * walk: ACC 5·18민주광장 기준 기존 도보 분; 현재 영업시간·실시간 대기 확인 못 함. */\n'
    (HERE / 'appscript/Data.gs').write_text(header + 'var STORES = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(json.dumps({'places': len(data), 'new': sum(x['id'].startswith('S') for x in data), 'reviews': sum(x['n'] for x in data),
                      'collection_posts': sum(x.get('collection', {}).get('posts', 0) for x in data),
                      'collection_places': sum('collection' in x for x in data), 'unmatched': UNMATCHED}, ensure_ascii=False))
