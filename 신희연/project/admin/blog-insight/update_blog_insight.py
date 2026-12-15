#!/usr/bin/env python3
"""블로그 인사이트 정리 스크립트 (신희연)

사용법
  python3 update_blog_insight.py          # inputs/*.md 를 읽어 blog-insight.md 다시 만들기
  python3 update_blog_insight.py --new    # 오늘 입력 파일 만들기 (블로그 RSS에서 ACC 글 목록 채움)
  python3 update_blog_insight.py --new --date 2026-12-09

연동 범위
  - 두 블로그의 공개 RSS(rss.blog.naver.com/<id>.xml)에서 ACC 관련 글 제목·주소·발행일을 가져옵니다.
  - 순방문자수·방문 횟수·조회수는 네이버 블로그 통계(주인만 보임)에만 있고 공개 API가 없어 직접 적어야 합니다.
"""
import argparse
import datetime as dt
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "inputs"
OUT = HERE / "blog-insight.md"
# 분류별 파일 (admin 대시보드 칸과 1:1). blog-insight.md 와 같은 내용을 칸별로 나눈 것
SPLIT_FILES = {"1": "1-퍼널전환.md", "2": "2-노출.md", "3": "3-방문.md", "4": "4-행동.md"}
SHEET_TSV = HERE / "sheet-일별노출.tsv"
# 블로그 밖 채널 · 게시물별 수치를 적는 곳 (한 줄 = 날짜 · 채널 · 게시물). 빈 칸은 '-'로 표시
CHANNELS_TSV = HERE / "channels.tsv"
# 수치가 없어도 요약 표에 항상 보이는 채널
CHANNELS = ["blog_seminiyeon", "blog_0228heeyeon", "instagram_acc.bab"]
METRICS = ["조회수", "도달", "공감", "댓글", "저장", "공유", "링크방문"]
# 시트 '일별 노출' 탭의 blog 칸에 적을 이름. 박대식 블로그는 "blog"로 적고 있음.
# 우리 두 블로그를 어떻게 적을지는 미정 (박대식과 맞춰야 함) → 정해지면 여기만 고치기
SHEET_BLOG_NAME = {"seminiyeon": "blog_seminiyeon", "0228heeyeon": "blog_0228heeyeon"}
BLOGS = ["seminiyeon", "0228heeyeon"]
ACC_WORDS = ["ACC", "국립아시아문화전당", "아시아문화전당", "인상파", "OUR ACC JOURNEY", "OAJ"]
FUNNEL = ["순방문자", "링크 방문", "시작하기", "추천 결과", "설문 제출"]


# ---------- RSS (공개 글 목록) ----------
def fetch_acc_posts(blog_id):
    url = f"https://rss.blog.naver.com/{blog_id}.xml"
    req = urllib.request.Request(url, headers={"User-Agent": "blog-insight/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        root = ET.fromstring(r.read())
    posts = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        body = (item.findtext("description") or "") + " " + (item.findtext("tag") or "")
        if not any(w.lower() in (title + " " + body).lower() for w in ACC_WORDS):
            continue
        link = (item.findtext("link") or "").split("?")[0]
        try:
            date = parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
        except Exception:
            date = "확인 못 함"
        posts.append({"blog": blog_id, "title": title, "link": link, "date": date})
    return posts


_RSS_CACHE = None


def rss_post_lines():
    global _RSS_CACHE
    if _RSS_CACHE is None:
        _RSS_CACHE = []
        for b in BLOGS:
            try:
                for p in fetch_acc_posts(b):
                    _RSS_CACHE.append(f"- {b} | {p['title']} |")
            except Exception as e:
                print(f"[경고] {b} RSS를 못 읽음: {e} → 글 제목은 직접 적어 주세요")
                _RSS_CACHE.append(f"- {b} | 글 제목 |")
    return _RSS_CACHE


def make_new_input(date, exist_ok=False):
    path = INPUTS / f"{date}.md"
    if path.exists():
        if exist_ok:
            return path
        sys.exit(f"이미 있음: {path}")
    post_lines = rss_post_lines()
    tpl = (INPUTS / "_template.md").read_text(encoding="utf-8")
    tpl = tpl.replace("YYYY-MM-DD", date)
    tpl = re.sub(r"- seminiyeon \| 글 제목 \|\n- 0228heeyeon \| 글 제목 \|", "\n".join(post_lines), tpl)
    path.write_text(tpl, encoding="utf-8")
    print(f"만듦: {path}")
    return path


# ---------- ego-browser 수집 결과 넣기 ----------
def set_value(text, key, value):
    """'key:' 줄의 값을 바꿈 (수집값이 기준이라 덮어씀)."""
    pat = re.compile(rf"^({re.escape(key)}:)[ \t]*.*$", re.M)
    return pat.sub(lambda m: f"{m.group(1)} {value}", text, count=1) if pat.search(text) else text


def set_post_views(text, blog, title, views):
    lines = text.split("\n")
    for i, line in enumerate(lines):
        parts = [x.strip() for x in line.strip()[2:].split("|")] if line.strip().startswith("- ") else []
        if len(parts) >= 3 and parts[0] == blog and parts[1] == title:
            lines[i] = f"- {blog} | {title} | {views}"
            return "\n".join(lines)
    # 없는 글이면 '글별 조회수' 칸 끝에 추가
    for i, line in enumerate(lines):
        if line.startswith("## 글별 조회수"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## "):
                j += 1
            while j > i + 1 and not lines[j - 1].strip():
                j -= 1
            lines.insert(j, f"- {blog} | {title} | {views}")
            break
    return "\n".join(lines)


def ingest(json_path, days_back=7):
    import json
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    today = dt.date.today()
    window = {(today - dt.timedelta(days=k)).isoformat() for k in range(1, days_back + 1)}
    for blog, b in data["blogs"].items():
        if b.get("status") != "ok":
            print(f"[건너뜀] {blog}: {b.get('status')} (ego-browser에서 이 블로그 계정으로 로그인 필요)")
            continue
        dates = sorted(d for d in set(b["uv"]) | set(b["visit"]) if d in window)
        for d in dates:
            path = make_new_input(d, exist_ok=True)
            t = path.read_text(encoding="utf-8")
            if d in b["uv"]:
                t = set_value(t, f"{blog} 순방문자수", b["uv"][d])
            if d in b["visit"]:
                t = set_value(t, f"{blog} 방문횟수", b["visit"][d])
            path.write_text(t, encoding="utf-8")
        r = b.get("rank") or {}
        if r.get("date") in window:
            path = make_new_input(r["date"], exist_ok=True)
            t = path.read_text(encoding="utf-8")
            for row in r.get("rows", []):
                if any(w.lower() in row["title"].lower() for w in ACC_WORDS):
                    t = set_post_views(t, blog, row["title"], row["views"])
            path.write_text(t, encoding="utf-8")
        print(f"[넣음] {blog}: {len(dates)}일, 조회수 순위 {r.get('date')} ({len(r.get('rows', []))}개 글 중 ACC 글만)")


# ---------- 입력 파일 읽기 ----------
def num(s):
    s = (s or "").replace(",", "").strip()
    return int(s) if re.fullmatch(r"\d+", s) else None


def parse_input(path):
    d = {"posts": [], "blogs": {b: {} for b in BLOGS}, "memo": ""}
    section = ""
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    memo = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("## "):
            section = s[3:]
            continue
        if section.startswith("메모"):
            if s:
                memo.append(s)
            continue
        if s.startswith("- ") and "|" in s:
            parts = [p.strip() for p in s[2:].split("|")]
            if len(parts) >= 3 and parts[1] and parts[1] != "글 제목":
                d["posts"].append({"blog": parts[0], "title": parts[1], "views": num(parts[2])})
            continue
        m = re.match(r"([^:]+):\s*(.*)$", s)
        if not m:
            continue
        key, val = m.group(1).strip(), m.group(2).strip()
        if key == "날짜":
            d["date"] = val
            continue
        bm = re.match(r"(\S+)\s+(순방문자수|방문횟수)$", key)
        if bm and bm.group(1) in d["blogs"]:
            d["blogs"][bm.group(1)][bm.group(2)] = num(val)
        else:
            d[key] = num(val)
    d["memo"] = " / ".join(memo)
    d.setdefault("date", path.stem)
    return d


# ---------- 채널 취합 ----------
def read_channel_rows():
    if not CHANNELS_TSV.exists():
        return []
    lines = [l for l in CHANNELS_TSV.read_text(encoding="utf-8").splitlines() if l.strip()]
    head = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        r = dict(zip(head, (c.strip() for c in line.split("\t"))))
        for m in METRICS:
            r[m] = num(r.get(m))
        rows.append(r)
    return rows


def channel_section(days):
    """채널별 요약 + 게시물별 반응. 블로그 ACC 글 조회수는 inputs/, 나머지는 channels.tsv."""
    rows = read_channel_rows()
    seen = {(r["날짜"], r["채널"], r["게시물"]) for r in rows}
    for d in days:
        for p in d["posts"]:
            key = (d["date"], SHEET_BLOG_NAME.get(p["blog"], p["blog"]), p["title"])
            if p["views"] is not None and key not in seen:
                rows.append({"날짜": key[0], "채널": key[1], "게시물": key[2], "조회수": p["views"]})

    L = ["---\n\n## 0. 전체 채널 요약\n",
         "| 채널 | 순방문자 (일별 합) | " + " | ".join(METRICS) + " | 마지막 기록일 |",
         "|---|---:|" + "---:|" * len(METRICS) + "---|"]
    channels = CHANNELS + sorted({r["채널"] for r in rows} - set(CHANNELS))
    for c in channels:
        mine = [r for r in rows if r["채널"] == c]
        uv, dates = None, [r["날짜"] for r in mine]
        for b, name in SHEET_BLOG_NAME.items():
            if name == c:
                uv = total(d["blogs"][b].get("순방문자수") for d in days)
                dates += [d["date"] for d in days if d["blogs"][b].get("순방문자수") is not None]
        L.append(f"| {c} | {f(uv)} | " + " | ".join(f(total(r.get(m) for r in mine)) for m in METRICS)
                 + f" | {max(dates) if dates else '-'} |")
    L.append("\n※ '-'는 입력 안 됨(0이 아님). 조회수·공감 등은 기록해 둔 게시물만 더한 값이라 채널 전체 수치가 아닙니다.\n")
    L.append("### 게시물별 (기록한 날짜 합)\n")
    L.append("| 채널 | 게시물 | " + " | ".join(METRICS) + " | 마지막 기록일 |")
    L.append("|---|---|" + "---:|" * len(METRICS) + "---|")
    posts = {}
    for r in rows:
        posts.setdefault((r["채널"], r["게시물"]), []).append(r)
    for (c, t), rs in sorted(posts.items(), key=lambda kv: -(total(r.get("조회수") for r in kv[1]) or 0)):
        L.append(f"| {c} | {t} | " + " | ".join(f(total(r.get(m) for r in rs)) for m in METRICS)
                 + f" | {max(r['날짜'] for r in rs)} |")
    return "\n".join(L) + "\n"


def detail_section():
    """post-*.md (게시물 상세 기록)를 그대로 이어 붙임. 제목 단계만 두 칸 내림."""
    notes = sorted(HERE.glob("post-*.md"))
    if not notes:
        return ""
    body = "\n\n".join(re.sub(r"^(#+)", r"##\1", n.read_text(encoding="utf-8").strip(), flags=re.M) for n in notes)
    return f"\n---\n\n## 5. 게시물 상세\n\n{body}\n"


# ---------- 표 만들기 ----------
def f(v):
    return "-" if v is None else f"{v:,}"


def rate(a, b):
    return "-" if not a or b is None else f"{b / a * 100:.1f}%"


def total(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) if vals else None


def build(days):
    L = []
    w = L.append
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    w("# OUR ACC JOURNEY 채널 인사이트\n")
    w(f"> 자동 생성 파일입니다. 직접 고치지 말고 `inputs/`를 고친 뒤 `update_blog_insight.py`를 다시 돌리세요. 마지막 갱신: {now}")
    w("> 출처: 노출·글별 조회수 = 네이버 블로그 통계(ego-browser 매일 9:30 자동 수집, `stats-latest.json`), 방문·행동 = admin 시트 `방문`·`추천+설문`·`이벤트` 탭(직접 입력). 블로그 밖 채널·게시물별 수치 = `channels.tsv`(직접 입력), 게시물 상세 = `post-*.md`. 빈 칸(-) = 입력 안 됨.\n")
    if not days:
        w("아직 입력된 날이 없습니다. `python3 update_blog_insight.py --new`로 오늘 입력 파일을 만드세요.")
        return "\n".join(L) + "\n"

    for d in days:
        d["순방문자"] = total(d["blogs"][b].get("순방문자수") for b in BLOGS)

    w(channel_section(days))

    # 1. 퍼널 전환
    w("---\n\n## 1. 퍼널 전환 분석\n")
    w("단계: 블로그 순방문자(두 블로그 합) → 링크 방문(`?src=blog`) → 시작하기 → 추천 결과 → 설문 제출\n")
    tot = {k: total(d.get(k) for d in days) for k in FUNNEL}
    w("**누적**\n")
    w("| 단계 | 사람 수 | 이전 단계 대비 | 순방문자 대비 |")
    w("|---|---:|---:|---:|")
    for i, k in enumerate(FUNNEL):
        prev = rate(tot[FUNNEL[i - 1]], tot[k]) if i else "-"
        w(f"| {k} | {f(tot[k])} | {prev} | {rate(tot[FUNNEL[0]], tot[k]) if i else '100%'} |")
    w("\n**일별**\n")
    w("| 날짜 | " + " | ".join(FUNNEL) + " | 순방문자→링크 | 링크→추천 | 추천→설문 |")
    w("|---|" + "---:|" * (len(FUNNEL) + 3))
    for d in days:
        w(f"| {d['date']} | " + " | ".join(f(d.get(k)) for k in FUNNEL)
          + f" | {rate(d.get('순방문자'), d.get('링크 방문'))} | {rate(d.get('링크 방문'), d.get('추천 결과'))}"
          + f" | {rate(d.get('추천 결과'), d.get('설문 제출'))} |")
    w("\n※ 두 블로그가 같은 링크를 써서 링크 방문 이후는 블로그별로 나눌 수 없습니다.\n")

    # 2. 노출
    w("---\n\n## 2. 노출 (admin `일별 노출` 탭 형식)\n")
    w("| 날짜 | blog | 순방문자수 | 방문 횟수 |")
    w("|---|---|---:|---:|")
    for d in days:
        for b in BLOGS:
            x = d["blogs"][b]
            w(f"| {d['date']} | {b} | {f(x.get('순방문자수'))} | {f(x.get('방문횟수'))} |")
    for b in BLOGS:
        w(f"\n- {b} 누적 순방문자수: {f(total(d['blogs'][b].get('순방문자수') for d in days))}")
    w("")

    # 3. 방문
    w("---\n\n## 3. 방문 (admin `방문` 탭, 유입 경로 blog)\n")
    w("| 날짜 | 링크 방문 | 순방문자 대비 |")
    w("|---|---:|---:|")
    for d in days:
        w(f"| {d['date']} | {f(d.get('링크 방문'))} | {rate(d.get('순방문자'), d.get('링크 방문'))} |")
    w("")

    # 4. 행동
    w("---\n\n## 4. 행동\n")
    w("**서비스 안 행동 (admin `추천+설문`·`이벤트` 탭, 유입 경로 blog)**\n")
    w("| 날짜 | 시작하기 | 추천 결과 | 설문 제출 | 메모 |")
    w("|---|---:|---:|---:|---|")
    for d in days:
        w(f"| {d['date']} | {f(d.get('시작하기'))} | {f(d.get('추천 결과'))} | {f(d.get('설문 제출'))} | {d['memo'] or ''} |")
    w("\n**ACC 관련 글 조회수 (네이버 블로그 통계 > 조회수 순위)**\n")
    agg = {}
    for d in days:
        for p in d["posts"]:
            key = (p["blog"], p["title"])
            a = agg.setdefault(key, {"sum": 0, "days": 0, "last": None})
            if p["views"] is not None:
                a["sum"] += p["views"]
                a["days"] += 1
                a["last"] = d["date"]
    w("| 블로그 | 글 제목 | 누적 조회수 | 입력된 날 수 | 마지막 입력일 |")
    w("|---|---|---:|---:|---|")
    for (b, t), a in sorted(agg.items(), key=lambda kv: -kv[1]["sum"]):
        w(f"| {b} | {t} | {f(a['sum']) if a['days'] else '-'} | {a['days']} | {a['last'] or '-'} |")
    return "\n".join(L) + "\n"


def sheet_rows(days):
    """시트 '일별 노출' 탭 형식: 날짜 | blog | 순방문자수 (박대식과 같은 열).
    매번 전체 날짜를 다시 만들어서, 빠진 날도 다음 실행 때 채워짐. 숫자가 빈 날은 뺌."""
    rows = ["날짜\tblog\t순방문자수"]
    for d in days:
        for b in BLOGS:
            v = d["blogs"][b].get("순방문자수")
            if v is not None:
                rows.append(f"{d['date']}\t{SHEET_BLOG_NAME[b]}\t{v}")
    return "\n".join(rows) + "\n"


def write_split(full):
    """blog-insight.md 를 '## 1.'~'## 4.' 칸별로 나눠 각 파일에 저장 (머리말은 모든 파일에 붙임)."""
    import re as _re
    parts = _re.split(r"\n---\n\n(?=## \d\. )", full)
    head = parts[0].rstrip()
    found = {}
    for part in parts[1:]:
        n = part[3]
        found[n] = part
    for n, name in SPLIT_FILES.items():
        body = found.get(n, "아직 입력된 날이 없습니다.\n")
        nav = " · ".join(f"[{v[:-3]}]({v})" for v in SPLIT_FILES.values())
        (HERE / name).write_text(f"{head}\n\n> 분류: {nav} · [전체](blog-insight.md)\n\n{body.rstrip()}\n", encoding="utf-8")
    print("갱신: " + ", ".join(SPLIT_FILES.values()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", action="store_true", help="오늘 입력 파일 만들기")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--ingest", nargs="?", const=str(HERE / "stats-latest.json"),
                    help="ego-browser 수집 결과(stats-latest.json)를 입력 파일에 넣고 다시 정리")
    a = ap.parse_args()
    if a.new:
        make_new_input(a.date)
        return
    if a.ingest:
        ingest(a.ingest)
    files = sorted(p for p in INPUTS.glob("*.md") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.stem))
    days = sorted((parse_input(p) for p in files), key=lambda d: d["date"])
    full = build(days)
    write_split(re.sub(r"\n---\n\n## 0\. .*?(?=\n---\n\n## 1\. )", "", full, flags=re.S))
    OUT.write_text(full + detail_section(), encoding="utf-8")
    SHEET_TSV.write_text(sheet_rows(days), encoding="utf-8")
    print(f"갱신: {OUT} ({len(days)}일)")
    print(f"갱신: {SHEET_TSV} (시트 '일별 노출' 탭에 붙여 넣을 줄)")


if __name__ == "__main__":
    main()
