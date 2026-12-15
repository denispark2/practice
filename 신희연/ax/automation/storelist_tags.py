"""storelist.md `분류 태그` 칸의 한국어 이름 ↔ 앱 내부 키 (2026-12-08 사용자 지정: 표는 한국어로 적는다).

표에는 한국어로 적고, 수집기·생성기(build_data.py)는 읽을 때 내부 키로 바꾼다.
앱(Data.gs·Tour.gs)은 내부 키를 그대로 쓴다. 칸 구분자가 `·`이므로 이름에 `·`를 넣지 않는다.
"""
KO = {'soup': '국물', 'noodle': '면', 'rice': '한 그릇', 'western': '양식', 'taco': '멕시칸', 'grill': '고기 구이',
      'coffee': '커피', 'dessert': '디저트', 'bakery': '베이커리', 'concept': '공간 콘셉트',
      'friend': '친구 동행', 'family': '가족 동행'}
# 사용자 요청 속성 태그 27개 (2026-12-15, attribute_tags.py · ../../db/attribute-tags.md). 메뉴 · 동행 태그와 같은 칸에 함께 적는다.
from attribute_tags import KO as ATTR_KO  # noqa: E402
ATTR = set(ATTR_KO)
KO.update(ATTR_KO)
KEY = {v: k for k, v in KO.items()}
assert len(KEY) == len(KO)
assert not any('·' in v for v in KO.values())


def to_key(tag):
    """한국어 이름이나 내부 키 → 내부 키. 모르는 값은 그대로 돌려준다 (호출한 쪽이 검사)."""
    tag = tag.strip()
    return KEY.get(tag, tag)


def keys(cell):
    return [to_key(t) for t in cell.split('·') if t.strip()]


def ko_cell(tag_keys):
    return '·'.join(KO[k] for k in tag_keys)
