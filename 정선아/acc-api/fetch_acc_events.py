"""국립아시아문화전당_행사일정 API를 불러 CSV로 저장한다.

- API: 문화공공데이터광장 https://culture.go.kr/data/openapi/openapiView.do?id=650&gubun=A
- 서비스키는 환경변수 ACC_EVENT_API_KEY 에서 읽는다. 키는 화면·파일에 남기지 않는다.
- 결과: output/acc-event.csv (엑셀에서 한글이 깨지지 않게 UTF-8 BOM)

실행: python 정선아/acc-api/fetch_acc_events.py
"""

import csv
import html
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ENDPOINT = "https://api.kcisa.kr/openapi/API_CCA_167/request"
ROWS_PER_PAGE = 100
MAX_PAGES = 50  # 개발 계정 하루 1,000건 한도 안에서 멈추도록 안전장치
OUT_PATH = Path(__file__).parent / "output" / "acc-event.csv"

# (API 항목 이름, CSV 칸 이름) — 문서의 출력 값 14개 순서를 보기 좋게 바꿈
FIELDS = [
    ("TITLE", "제목"),
    ("PERIOD", "기간"),
    ("EVENT_PERIOD", "실행시기"),
    ("EVENT_SITE", "행사장소"),
    ("AUDIENCE", "관객등급나이"),
    ("CHARGE", "유료/무료"),
    ("DESCRIPTION", "소개"),
    ("CONTACT_POINT", "문의안내"),
    ("URL", "URL"),
    ("IMAGE_OBJECT", "이미지주소"),
    ("LOCAL_ID", "ID"),
    ("ISSUED_DATE", "원천기관등록일"),
    ("COLLECTED_DATE", "수집일(API)"),
    ("REG_DT", "등록일"),
]


def norm(name: str) -> str:
    """TITLE / title / Title 처럼 대소문자·밑줄이 달라도 같은 항목으로 본다."""
    return name.replace("_", "").lower()


FIELD_KEYS = {norm(api): api for api, _ in FIELDS}


def call_api(key: str, page: int) -> bytes:
    params = urllib.parse.urlencode(
        {"serviceKey": key, "numOfRows": ROWS_PER_PAGE, "pageNo": page}
    )
    req = urllib.request.Request(
        f"{ENDPOINT}?{params}",
        method="GET",
        # 파이썬 기본 이름(Python-urllib)은 막는 서버가 있어 일반 브라우저처럼 보낸다
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        # 오류 내용은 앞부분만, 키가 섞여 있으면 가린다
        detail = e.read().decode("utf-8", errors="replace")[:300].replace(key, "***")
        sys.exit(f"API 호출 실패: HTTP {e.code}\n{detail}")
    except urllib.error.URLError as e:
        sys.exit(f"API 연결 실패: {e.reason}")


def parse(body: bytes):
    """응답(XML 또는 JSON)에서 (결과코드, 결과메시지, 전체건수, 행 목록)을 꺼낸다."""
    text = body.decode("utf-8", errors="replace").strip()
    if text.startswith("{"):
        return parse_json(json.loads(text))
    return parse_xml(text)


def parse_xml(text: str):
    root = ET.fromstring(text)

    def first(tag):
        for el in root.iter():
            if norm(el.tag) == norm(tag):
                return (el.text or "").strip()
        return ""

    rows = []
    for item in root.iter():
        if norm(item.tag) != "item":
            continue
        row = {}
        for child in item:
            api = FIELD_KEYS.get(norm(child.tag))
            if api:
                row[api] = (child.text or "").strip()
        rows.append(row)
    return first("resultCode"), first("resultMsg"), first("totalCount"), rows


def parse_json(data):
    resp = data.get("response", data)
    header = resp.get("header", {})
    body = resp.get("body", {})
    items = body.get("items", {})
    if isinstance(items, dict):
        items = items.get("item", [])
    if isinstance(items, dict):
        items = [items]
    rows = []
    for it in items or []:
        rows.append({FIELD_KEYS[norm(k)]: str(v).strip() for k, v in it.items() if norm(k) in FIELD_KEYS})
    return (
        str(header.get("resultCode", "")),
        str(header.get("resultMsg", "")),
        str(body.get("totalCount", "")),
        rows,
    )


def clean(row: dict) -> dict:
    """&lt; 같은 HTML 기호를 글자로 바꾸고, 빈 값은 '확인 못 함'으로 적는다."""
    out = {}
    for api, _ in FIELDS:
        v = html.unescape(row.get(api, "")).replace("<br>", " ")
        v = " ".join(v.split())  # 줄바꿈·겹친 공백을 한 칸으로
        if v in ("", "None"):
            v = "확인 못 함"
        elif api == "PERIOD" and not v.startswith(("19", "20")):
            v = f"확인 못 함 (원본 값: {v})"  # 2024-10 이전 등록 행사 일부는 기간이 '1'로 옴
        out[api] = v
    return out


def main():
    key = os.environ.get("ACC_EVENT_API_KEY")
    if not key:
        sys.exit(
            "서비스키가 없습니다. PowerShell에서 아래처럼 저장한 뒤 새 창에서 다시 실행하세요.\n"
            '[Environment]::SetEnvironmentVariable("ACC_EVENT_API_KEY", "받은_키", "User")'
        )

    all_rows = []
    total = None
    for page in range(1, MAX_PAGES + 1):
        code, msg, total_count, rows = parse(call_api(key, page))
        if code and code not in ("0000", "00"):
            sys.exit(f"API 오류: {code} {msg}")
        if total is None and total_count.isdigit():
            total = int(total_count)
        all_rows.extend(rows)
        print(f"{page}쪽: {len(rows)}건 (누적 {len(all_rows)}건 / 전체 {total if total is not None else '확인 못 함'})")
        if not rows or len(rows) < ROWS_PER_PAGE or (total is not None and len(all_rows) >= total):
            break
        time.sleep(0.3)

    today = date.today().isoformat()
    all_rows = [clean(r) for r in all_rows]
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([label for _, label in FIELDS] + ["가져온 날", "출처"])
        for r in all_rows:
            w.writerow(
                [r.get(api, "") for api, _ in FIELDS]
                + [today, "문화공공데이터광장 국립아시아문화전당_행사일정 API (API_CCA_167)"]
            )
    print(f"저장: {OUT_PATH} ({len(all_rows)}건)")


if __name__ == "__main__":
    main()
