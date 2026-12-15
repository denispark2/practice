"""storelist.md의 `## 누적 장소` 표를 `## 수집한 글` 표에서 다시 만든다 (손으로 고치지 않음).

  python3 storelist_places.py
글이 1건 이상인 가게만, 누적 글 수 내림차순 → 이름 순. 여러 번 실행해도 결과가 같다.
구분(식사·카페)은 Data.gs의 가게 kind. 분류 태그는 글 태그를 많이 나온 순으로 (친구·가족 동행 제외), 한국어 이름(storelist_tags.py).
"""
import json, re
from collections import Counter
from pathlib import Path

from storelist_tags import ATTR, KO, keys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STORELIST = ROOT / 'research/storelist.md'
DATA = ROOT / 'project/oaj-simulation/appscript/Data.gs'
POSTS = '## 수집한 글'
PLACES = '## 누적 장소'
TITLE = '# storelist — 수집한 맛집 데이터'


def kinds():
    t = DATA.read_text()
    return {s['name']: s.get('kind', '') for s in json.loads(t[t.index('var STORES = ') + 13:].rstrip().rstrip(';'))}


def post_rows(text):
    out = []
    for l in text.splitlines():
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        if l.startswith('| ') and len(c) == 7 and re.match(r'^[A-Z]\d{4}-\d{3}$', c[0]):
            out.append(c)
    return out


def places_table(rows, kind):
    by = {}
    for c in rows:
        d = by.setdefault(c[2], dict(n=0, tags=Counter(), friend=0, family=0, dates=[]))
        d['n'] += 1
        tags = keys(c[3])
        d['tags'].update(t for t in tags if t not in ('friend', 'family') and t not in ATTR)  # 속성 태그는 Supabase store_tag_counts에서 센다
        d['friend'] += 'friend' in tags; d['family'] += 'family' in tags
        if re.match(r'^\d{4}-\d{2}-\d{2}$', c[1]): d['dates'].append(c[1])
    lines = [PLACES, '', '`## 수집한 글` 표에서 `storelist_places.py`가 매번 다시 만든다. 손으로 고치지 않는다.', '',
             '| 가게 | 구분 | 누적 글 수 | 분류 태그 | 친구 동행 | 가족 동행 | 첫 게시일 | 마지막 게시일 |',
             '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for name, d in sorted(by.items(), key=lambda x: (-x[1]['n'], x[0])):
        tags = '·'.join(KO.get(t, t) for t, _ in sorted(d['tags'].items(), key=lambda x: (-x[1], x[0])))
        first = min(d['dates']) if d['dates'] else '확인 못 함'
        last = max(d['dates']) if d['dates'] else '확인 못 함'
        lines.append(f"| {name} | {kind.get(name) or '확인 못 함'} | {d['n']} | {tags or '-'} | {d['friend']} | {d['family']} | {first} | {last} |")
    return '\n'.join(lines) + '\n'


def main():
    text = STORELIST.read_text()
    body = text.split('\n' + PLACES)[0].rstrip('\n')
    if POSTS not in body:  # 처음 한 번: 제목 아래에 글 표 제목을 넣는다
        body = body.replace(TITLE, TITLE + '\n\n' + POSTS, 1)
    rows = post_rows(body)
    STORELIST.write_text(body + '\n\n' + places_table(rows, kinds()))
    return len(rows), len({c[2] for c in rows})


if __name__ == '__main__':
    print(json.dumps(dict(zip(('posts', 'places'), main()))))
