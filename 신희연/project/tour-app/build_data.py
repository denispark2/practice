"""Build Data.gs from legacy reviews and verified collection parts (3+).

Classification evidence never increases review/companion denominators. All evidence
is retained; primaryTags selects at most two taste tags per venue for ranking.
Run from any directory: python3 <path>/build_data.py [--storelist PATH] [--output PATH]
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / '신희연/ax/automation'))
import sources  # noqa: E402
from pipeline import canonical_url  # noqa: E402
from storelist_tags import keys  # noqa: E402  표의 한국어 태그 → 내부 키 (2026-12-08)

THEMES = {'soup', 'noodle', 'rice', 'western', 'taco', 'grill', 'coffee', 'dessert', 'bakery', 'concept'}
CATEGORY_THEMES = {'카페': {'coffee', 'dessert', 'bakery', 'concept'},
                   '맛집': {'soup', 'noodle', 'rice', 'western', 'taco', 'grill', 'concept'},
                   '주점': {'soup', 'noodle', 'rice', 'western', 'taco', 'grill', 'concept'}}
APPLIED = {'가게 사실만 반영', '가게 분류 근거만 반영', '가게 분류 보조 근거만 연결', '분류 근거 반영', '반영'}
REQUIRED = {'수집 ID', '게시일', '가게', '분류 태그', '추천 반영', '출처'}


def part3_rows(text):
    """Read verified collection tables in the cumulative section (or legacy parts >=3), never appendices.

    The historical function name is retained for callers; dates, IDs, part titles
    and number of records are not hard-coded. Canonical article URLs are unique.
    """
    active = True  # 2026-12-02~ storelist.md는 첫 '##' 제목 앞의 표가 수집 표다
    headers = None
    rows, ids, urls = [], {}, set()
    for line in text.splitlines():
        if re.match(r'^##\s', line):
            part = re.match(r'^##\s+(\d+)부(?:[.\s]|$)', line)
            # 2026-12-02부터 새 수집은 새 부 없이 '## 누적 수집' 표에 계속 추가한다. 옛 3부 이후 형식도 읽는다.
            active = bool(part and int(part.group(1)) >= 3) or line.startswith(('## 누적 수집', '## 수집한 글'))
            headers = None
        elif line.startswith('#'):
            headers = None
        if not active or not line.startswith('|'):
            continue
        cells = [c.strip() for c in re.split(r'(?<!\\)\|', line)[1:-1]]
        cells = [{'연결 가게': '가게', '검수한 분류 태그': '분류 태그'}.get(c, c) for c in cells]
        if REQUIRED.issubset(cells):
            headers = cells
            continue
        if not headers or len(cells) != len(headers) or all(re.fullmatch(r'[- :]+', c or '-') for c in cells):
            continue
        entry = dict(zip(headers, cells))
        if entry['추천 반영'] not in APPLIED:
            continue
        if re.search(r'(?:협찬|제공).*(?:표현 있음|표식 있음|확인됨)|#광고', entry.get('광고 검토', '')):
            continue
        link = re.search(r'https?://[^\s)<>]+', entry['출처'])
        if not link or not urlsplit(link.group(0)).netloc:
            raise ValueError(f"출처 URL 확인 못 함: {entry['수집 ID']}")
        row = dict(id=entry['수집 ID'], date=entry['게시일'], name=entry['가게'],
                   tags=sorted({t for t in keys(entry['분류 태그']) if t in THEMES}),
                   url=canonical_url(link.group(0)))
        if entry.get('장소 ID'):
            row['place_id'] = entry['장소 ID'].strip('` ')
        if not row['id'] or not row['tags']:
            raise ValueError('수집 ID 또는 분류 근거 확인 못 함')
        if row['id'] in ids:
            if ids[row['id']] != row:
                raise ValueError(f"같은 수집 ID의 내용 충돌: {row['id']}")
            continue
        ids[row['id']] = row
        if row['url'] in urls:
            continue
        urls.add(row['url'])
        rows.append(row)
    return rows


def build_places(dataset, collection_rows):
    reviews = dataset['reviews'].values() if isinstance(dataset['reviews'], dict) else dataset['reviews']
    url2id = {r['url']: r['id'] for r in reviews}
    legacy_urls = {canonical_url(url) for url in url2id}
    by_id = {p['id']: p for p in dataset['places']}
    by_name = {}
    for p in dataset['places']:
        by_name.setdefault(p['name'], []).append(p)
    classifications = {}
    for row in collection_rows:
        if row.get('url') and canonical_url(row['url']) in legacy_urls:
            raise ValueError(f"기존 후기와 중복된 수집 원문: {row['id']}")
        if row.get('place_id'):
            p = by_id.get(row['place_id'])
            hits = [p] if p and p['name'] == row['name'] else []
        else:
            hits = by_name.get(row['name'], [])
        if len(hits) != 1:
            raise ValueError(f"지점 연결 확인 못 함: {row['id']} {row['name']}")
        bucket = classifications.setdefault(hits[0]['id'], {})
        for tag in row['tags']:
            bucket.setdefault(tag, set()).add(row['id'])
    result = []
    for p in dataset['places']:
        sig = {t: sorted({url2id.get(u, u) for u in urls}) for t, urls in (p.get('signal_review_ids') or {}).items()}
        rep = sorted(t for t, ev in p.get('tag_evidence', {}).items() if any(e['kind'] == 'place_type' for e in ev))
        cls = {t: sorted(ids) for t, ids in classifications.get(p['id'], {}).items()}
        tags = p.get('tags', {})
        candidates = [t for t in CATEGORY_THEMES.get(p['category'], THEMES) if tags.get(t) or cls.get(t)]
        # Source hierarchy first, then distinct supporting IDs, then stable tag key.
        def priority(tag):
            strength = 3 if tag in rep else 2 if tags.get(tag) else 1
            return (-strength, -len(set(tags.get(tag, [])) | set(cls.get(tag, []))), tag)
        primary = sorted(candidates, key=priority)[:2]
        result.append(dict(id=p['id'], name=p['name'], cat=p['category'], addr=p['address'], walk=p['walk_minutes'],
                           type=p.get('place_type', ''), n=p.get('evidence_count', 0), wait=bool(p.get('wait_warning')),
                           ad=len(p.get('advertising_ids', [])), tags=tags, sig=sig, rep=rep, cls=cls, primaryTags=primary))
    result.sort(key=lambda p: (p['cat'], p['walk'] is None, p['walk'] or 0, p['name']))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--storelist', type=Path, default=ROOT / '신희연/research/storelist.md')
    parser.add_argument('--output', type=Path, default=HERE / 'Data.gs')
    args = parser.parse_args()
    dataset = sources.build_dataset(ROOT)
    rows = part3_rows(args.storelist.read_text(encoding='utf-8'))
    places = build_places(dataset, rows)
    assert all(len(p['primaryTags']) <= 2 for p in places)
    head = '''/**
 * Data.gs — build_data.py 자동 생성, 직접 수정하지 않음
 * 출처: storelist.md의 1·2부 + 검증된 3부 이후 모든 수집 표 / storelist(출처).md
 * n/sig/tags: 기존 후기·동행 신호. cls: 이후 가게 분류 근거, 후기·만족도 분모에 가산 안 함.
 * primaryTags: 대표 취향 태그 최대2개 (업종 > 기존 제목 단서 > 새 메뉴 문맥, 동률은 고유 근거수·태그키).
 * tags/cls 전체는 보존. 추천의 취향 일치는 primaryTags 안에서만 계산.
 * 도보: 기존 ACC 5·18민주광장 출발 안내. 현재 영업·현장 대기·만족도는 확인 못 함.
 */
var PLACES = '''
    payload = head + json.dumps(places, ensure_ascii=False, separators=(',', ':')) + ';\n'
    temporary = args.output.with_suffix(args.output.suffix + '.tmp')
    temporary.write_text(payload, encoding='utf-8')
    temporary.replace(args.output)
    print(json.dumps(dict(places=len(places), collection_rows=len(rows), collection_linked=len(rows),
                         classification_places=sum(bool(p['cls']) for p in places),
                         primary_tag_limit=2, unmatched=[]), ensure_ascii=False))


if __name__ == '__main__':
    main()
