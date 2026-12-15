"""MVP v0 index.html에 자료와 추천 계산 코드 넣기

index.html은 파일 하나만 열어도 돌아가야 한다. 그래서 아래 두 가지를 이 스크립트가 index.html 안에 채운다.
손으로 고치지 말고, 원본을 고친 뒤 이 스크립트를 다시 실행한다.

1) /*DATA-START*/ ~ /*DATA-END*/ : 후기 자료 (원본: 박대식/blog-output.csv)
   - 체감 난이도: 그 전시 후기들의 '체감 난이도' 칸 다수결 (쉬움 = 하, 보통 = 중, 어려움 = 상)
     - 동점이면 더 어려운 쪽 (상상 — 팀이 동점 규칙을 아직 정하지 않음)
     - 칸이 빈 후기는 세지 않음. 센 후기 수(n)도 넣어 화면에 "후기 n건 기준"으로 보여 줌
   - 좋은 점: '좋은 점 한 문장 요약' 칸 중 비어 있지 않은 문장 전부 (같은 문장은 하나만). 화면에서 무작위 3개
   - 원문 링크: blog-output.csv에 링크 칸이 없어 넣지 못함 (확인 못 함)

2) /*ENGINE-START*/ ~ /*ENGINE-END*/ : 추천 계산 코드 (원본: 같은 폴더 Code.gs의 1 · 2번 칸)
   - 구글에 올리지 않고 index.html만 열었을 때 이 코드로 추천한다

실행: python build_data.py   (어느 폴더에서 실행해도 됨)
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = ROOT / "박대식" / "blog-output.csv"
CODE = HERE / "Code.gs"
HTML = HERE / "index.html"

LEVEL = {"쉬움": "하", "보통": "중", "어려움": "상"}
HARD_FIRST = ["상", "중", "하"]


def review_data():
    diff = defaultdict(Counter)
    goods = defaultdict(list)
    with SRC.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            name = r["전시명"].strip()
            lv = LEVEL.get(r["체감 난이도"].strip())
            if lv:
                diff[name][lv] += 1
            g = re.sub(r"\s+", " ", r["좋은 점 한 문장 요약"]).strip()
            if g and g not in goods[name]:
                goods[name].append(g)
    data = {}
    for name in sorted(set(diff) | set(goods)):
        c = diff[name]
        n = sum(c.values())
        level = None
        if n:
            top = max(c.values())
            level = next(lv for lv in HARD_FIRST if c[lv] == top)
        data[name] = {"level": level, "n": n, "counts": dict(c), "goods": goods[name]}
    return data


def engine_code():
    code = CODE.read_text(encoding="utf-8")
    cut = code.find("// ───────────── 3.")
    if cut < 0:
        raise SystemExit("Code.gs에서 '// ───────────── 3.' 줄을 찾지 못함")
    start = code.find("// ───────────── 1.")
    return code[start:cut].rstrip().replace("</script", "<\\/script")


def put(html, tag, body):
    pat = r"/\*" + tag + r"-START\*/.*?/\*" + tag + r"-END\*/"
    new, k = re.subn(pat, lambda _: "/*" + tag + "-START*/\n" + body + "\n/*" + tag + "-END*/", html, flags=re.S)
    if k != 1:
        raise SystemExit(f"index.html에서 /*{tag}-START*/ ~ /*{tag}-END*/ 자리를 찾지 못함")
    return new


def main():
    data = review_data()
    html = HTML.read_text(encoding="utf-8")
    html = put(html, "DATA", "var REVIEW = " + json.dumps(data, ensure_ascii=False, indent=0) + ";")
    html = put(html, "ENGINE", engine_code())
    HTML.write_text(html, encoding="utf-8")
    with (HERE / "build_data.log").open("w", encoding="utf-8") as f:
        for name, d in data.items():
            f.write(f"{name}: 난이도 {d['level'] or '확인 못 함'} (후기 {d['n']}건 {d['counts']}), 좋은 점 {len(d['goods'])}문장\n")
    print("index.html 채움 · 결과는 build_data.log")


if __name__ == "__main__":
    main()
