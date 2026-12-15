"""한국문화정보원 외_전시정보(통합) API에서 국립아시아문화전당 전시만 골라 CSV로 저장한다.

- API: 문화공공데이터광장 https://culture.go.kr/data/openapi/openapiView.do?id=598&gubun=A
- 서비스키는 환경변수 ACC_EXHIBITION_API_KEY 에서 읽는다. 키는 화면·파일에 남기지 않는다.
- 이 API에는 기관 거르기 조건이 없어 전체(약 9,700건)를 1,000건씩 받은 뒤 연계기관명으로 고른다.
- 결과: output/acc-exhibition.csv (UTF-8 BOM)

실행: python 정선아/acc-api/fetch_acc_exhibitions.py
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
from datetime import date
from pathlib import Path

ENDPOINT = "https://api.kcisa.kr/openapi/API_CCA_145/request"
ROWS_PER_PAGE = 1000
MAX_PAGES = 20  # 개발 계정 하루 1,000건 한도 안에서 멈추도록 안전장치
INSTITUTION = "국립아시아문화전당"
OUT_PATH = Path(__file__).parent / "output" / "acc-exhibition.csv"
SOURCE = "문화공공데이터광장 한국문화정보원 외_전시정보(통합) API (API_CCA_145)"

# (API 항목 이름, CSV 칸 이름) — 안내 페이지의 출력 값 24개
FIELDS = [
    ("TITLE", "전시명"),
    ("PERIOD", "기간"),
    ("EVENT_PERIOD", "관람 시간"),
    ("EVENT_SITE", "장소"),
    ("AUDIENCE", "연령"),
    ("CHARGE", "관람료"),
    ("DESCRIPTION", "소개"),
    ("DURATION", "관람시간(API DURATION)"),
    ("GENRE", "장르"),
    ("AUTHOR", "작가"),
    ("ACTOR", "출연진및제작진"),
    ("CONTRIBUTOR", "주최/후원"),
    ("NUMBER_PAGES", "전시품(수)정보"),
    ("TABLE_OF_CONTENTS", "안내 및 유의사항"),
    ("SUB_DESCRIPTION", "좌석정보"),
    ("SPATIAL_COVERAGE", "예매안내"),
    ("CONTACT_POINT", "문의"),
    ("URL", "홈페이지주소(API 원본)"),
    ("IMAGE_OBJECT", "이미지주소"),
    ("LOCAL_ID", "전시ID"),
    ("VIEW_COUNT", "조회수"),
    ("CNTC_INSTT_NM", "연계기관명"),
    ("ISSUED_DATE", "자료생성일자"),
    ("COLLECTED_DATE", "수집일(API)"),
]


def call_api(key: str, page: int) -> dict:
    params = urllib.parse.urlencode({"serviceKey": key, "numOfRows": ROWS_PER_PAGE, "pageNo": page})
    req = urllib.request.Request(
        f"{ENDPOINT}?{params}",
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:300].replace(key, "***")
        sys.exit(f"API 호출 실패: HTTP {e.code}\n{detail}")
    except urllib.error.URLError as e:
        sys.exit(f"API 연결 실패: {e.reason}")
    data = json.loads(body)
    return data.get("response", data)


def clean_value(v) -> str:
    v = html.unescape(str(v if v is not None else ""))
    for br in ("<br/>", "<br />", "<br>"):
        v = v.replace(br, " ")
    v = " ".join(v.split())
    return "확인 못 함" if v in ("", "None") else v


def acc_url(local_id: str) -> str:
    """API의 URL 칸은 끝자리가 잘려 오는 경우가 있어, 전시ID로 ACC 전시 상세 주소를 만든다 (만든 값)."""
    if local_id.startswith("EM_"):
        return f"https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey={local_id}"
    return "확인 못 함"


def main():
    key = os.environ.get("ACC_EXHIBITION_API_KEY")
    if not key:
        sys.exit(
            "서비스키가 없습니다. PowerShell에서 아래처럼 저장한 뒤 새 창에서 다시 실행하세요.\n"
            '[Environment]::SetEnvironmentVariable("ACC_EXHIBITION_API_KEY", "받은_키", "User")'
        )

    total, seen, acc = None, 0, []
    for page in range(1, MAX_PAGES + 1):
        resp = call_api(key, page)
        header, body = resp.get("header", {}), resp.get("body", {})
        if header.get("resultCode") not in ("0000", "00", None):
            sys.exit(f"API 오류: {header.get('resultCode')} {header.get('resultMsg')}")
        if total is None:
            total = int(body.get("totalCount", 0) or 0)
        items = (body.get("items") or {}).get("item", [])
        if isinstance(items, dict):
            items = [items]
        seen += len(items)
        acc += [i for i in items if INSTITUTION in str(i.get("CNTC_INSTT_NM", ""))]
        print(f"{page}쪽: {len(items)}건 (누적 {seen} / 전체 {total}, ACC {len(acc)}건)")
        if not items or seen >= total:
            break
        time.sleep(0.3)

    # 같은 전시ID가 최대 3번 들어 있다(제목 표기·기간만 조금 다름).
    # 기간이 날짜 형식인 행 > 채워진 칸이 많은 행 > 늦게 수집된 행 순으로 하나만 남긴다.
    def score(it):
        period_ok = str(it.get("PERIOD", "")).startswith(("19", "20"))
        filled = sum(clean_value(it.get(api)) != "확인 못 함" for api, _ in FIELDS)
        return (period_ok, filled, str(it.get("COLLECTED_DATE", "")))

    best = {}
    for it in acc:
        lid = str(it.get("LOCAL_ID", ""))
        if lid not in best or score(it) > score(best[lid]):
            best[lid] = it
    print(f"중복 정리: {len(acc)}행 → 전시ID {len(best)}개")
    acc = sorted(best.values(), key=lambda it: str(it.get("PERIOD", "")), reverse=True)

    today = date.today().isoformat()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([label for _, label in FIELDS] + ["상세주소(전시ID로 만든 값)", "가져온 날", "출처"])
        for it in acc:
            row = [clean_value(it.get(api)) for api, _ in FIELDS]
            if not row[1].startswith(("19", "20")) and row[1] != "확인 못 함":
                row[1] = f"확인 못 함 (원본 값: {row[1]})"
            w.writerow(row + [acc_url(str(it.get("LOCAL_ID", ""))), today, SOURCE])
    print(f"저장: {OUT_PATH} (ACC {len(acc)}건 / 전체 {seen}건 중)")


if __name__ == "__main__":
    main()
