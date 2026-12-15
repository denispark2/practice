"""기존 수집 글에 사용자 요청 속성 태그 27개를 붙인다 (2026-12-15, 신희연 · Claude 보조).

storelist.md `## 수집한 글`의 각 행 원문을 다시 열어(attribute_tags.detect) 속성 태그만 다시 판정하고,
그 행의 분류 태그 칸에서 메뉴 · 동행 태그는 그대로 두고 속성 태그만 바꿔 적는다. 검색 API는 쓰지 않는다.
원문은 판정할 때만 읽고 저장하지 않는다. 글이 열리지 않으면 그 행은 건드리지 않는다.
판정 결과(수집 ID → 속성 키)는 run-dir/attrs.json에 남겨 다시 실행할 때 이어서 한다 (runs/는 Git 제외).

실행: python3 retag_attributes.py --run-dir runs/<날짜>-retag [--workers 4]
"""
import argparse, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect_daily as cd  # noqa: E402
from attribute_tags import detect  # noqa: E402
from storelist_tags import ATTR, ko_cell, keys  # noqa: E402

ROW = re.compile(r'^\| ([A-Z]\d{4}-\d{3}) \| ([^|]*) \| ([^|]*) \| ([^|]*) \| (.*)$')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    run = Path(a.run_dir); run.mkdir(parents=True, exist_ok=True)
    cache_f = run / 'attrs.json'
    cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
    kind = {s['name']: s['kind'] for s in cd.load_stores()}
    text = cd.STORELIST.read_text()
    head, sep, tail = text.partition('\n## 누적 장소')
    todo = []
    for line in head.splitlines():
        m = ROW.match(line)
        if not m or m.group(1) in cache or m.group(3).strip() not in kind: continue
        url = re.search(r'https?://[^\s)]+', m.group(5))
        if url: todo.append((m.group(1), url.group(0), kind[m.group(3).strip()]))

    def one(job):
        pid, url, k = job
        body, _ = cd.fetch_post(url); time.sleep(0.3)
        if not body or len(body) < 300: return pid, None
        return pid, detect(body, k)

    done = 0
    with ThreadPoolExecutor(a.workers) as ex:
        for pid, attrs in ex.map(one, todo):
            cache[pid] = attrs; done += 1
            if done % 50 == 0:
                cache_f.write_text(json.dumps(cache, ensure_ascii=False))
                print(json.dumps({'progress': done, 'of': len(todo)}), file=sys.stderr, flush=True)
    cache_f.write_text(json.dumps(cache, ensure_ascii=False))

    out, changed = [], 0
    for line in head.splitlines():
        m = ROW.match(line)
        if m and cache.get(m.group(1)) is not None:
            base = [t for t in keys(m.group(4)) if t not in ATTR]
            cell = ko_cell(base + cache[m.group(1)])
            if cell != m.group(4).strip():
                line = f"| {m.group(1)} | {m.group(2)} | {m.group(3)} | {cell} | {m.group(5)}"; changed += 1
        out.append(line)
    cd.STORELIST.write_text('\n'.join(out) + ('\n' if head.endswith('\n') else '') + sep + tail)
    import storelist_places
    storelist_places.main()
    counts = {}
    for v in cache.values():
        for k in v or []: counts[k] = counts.get(k, 0) + 1
    print(json.dumps({'checked': len(cache), 'unavailable': sum(v is None for v in cache.values()), 'rows_changed': changed,
                      'tag_posts': dict(sorted(counts.items(), key=lambda x: -x[1]))}, ensure_ascii=False))


if __name__ == '__main__':
    main()
