// 주간 푸드 광고 동향 수집 스크립트 (ego-browser 전용)
// 실행 (Bash): ego-browser nodejs < "D:/ADS_team4/정선아/ax/ad-trend/collect.mjs"
// 결과: raw/<연도>-w<주차>.json
// 태그 달기와 리포트는 guide.md 순서대로 에이전트가 이어서 한다.

const fs = await import("node:fs/promises");
const BASE = "D:/ADS_team4/정선아/ax/ad-trend";
const KEYWORDS = ["밀키트", "신메뉴"];
const SCROLLS = 3; // 화면이 검색어당 광고 30개까지만 불러온다 (2026-11-26 확인)

function isoWeek(d) {
  const t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
  const day = t.getUTCDay() || 7;
  t.setUTCDate(t.getUTCDate() + 4 - day);
  const y = t.getUTCFullYear();
  const w = Math.ceil(((t - Date.UTC(y, 0, 1)) / 86400000 + 1) / 7);
  return `${y}-w${String(w).padStart(2, "0")}`;
}
const now = new Date();
const WEEK = isoWeek(now);
const TODAY = now.toLocaleDateString("sv-SE"); // YYYY-MM-DD
await fs.mkdir(`${BASE}/raw`, { recursive: true });

const task = await taskSpace(`ad-trend ${WEEK} ${Date.now()}`);
const page = task.page("p1");
const result = { week: WEEK, collectedAt: TODAY, meta: [], youtube: null, datalab: null, errors: [] };

// 1) 메타 광고 라이브러리
for (const q of KEYWORDS) {
  const url =
    "https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=KR&media_type=all&search_type=keyword_unordered&q=" +
    encodeURIComponent(q);
  try {
    await page.goto(url, { timeout: 60000 });
    await page.waitForTimeout(6000);
    await page.mouse.move(600, 500);
    for (let i = 0; i < SCROLLS; i++) {
      await page.mouse.wheel(0, 3000);
      await page.waitForTimeout(1500);
    }
    const r = await page.evaluate(() => {
      const t = document.body.innerText;
      const total = (t.match(/결과\s*~?[\d,.]+\s*(만)?개/) || [""])[0];
      const lines = t.split("\n").map((s) => s.replace(/\u200b/g, "").trim()).filter(Boolean);
      const idx = [];
      lines.forEach((l, i) => { if (/^라이브러리 ID:/.test(l)) idx.push(i); });
      const ads = idx.map((start, k) => {
        const end = k + 1 < idx.length ? idx[k + 1] : lines.length;
        let seg = lines.slice(start, end);
        if (seg[seg.length - 1] === "활성" || seg[seg.length - 1] === "비활성") seg = seg.slice(0, -1);
        const id = seg[0].replace("라이브러리 ID:", "").trim();
        const startDate = (seg.find((x) => /에 게재 시작함$/.test(x)) || "").replace("에 게재 시작함", "").trim();
        const multi = seg.some((x) => x.includes("여러 버전"));
        const adIdx = seg.indexOf("광고");
        const advertiser = adIdx > 0 ? seg[adIdx - 1] : "";
        const body = adIdx >= 0 ? seg.slice(adIdx + 1) : [];
        const timeIdx = body.findIndex((x) => /^0:00 \/ \d+:\d+$/.test(x));
        const video = timeIdx >= 0 ? body[timeIdx].replace("0:00 / ", "") : "";
        const domIdx = body.findIndex((x) => /^[A-Z0-9][A-Z0-9.-]*\.[A-Z]{2,}(\/.*)?$/.test(x));
        const copyEnd = [timeIdx, domIdx].filter((x) => x >= 0).sort((a, b) => a - b)[0] ?? body.length;
        const copy = body.slice(0, copyEnd).join("\n").slice(0, 600);
        const tail = body.slice(copyEnd).filter((x) => !/^0:00 \/ /.test(x));
        const cta = tail.length ? tail[tail.length - 1] : "";
        const domain = domIdx >= 0 ? body[domIdx] : "";
        const hashtags = [...new Set(copy.match(/#[^\s#]+/g) || [])];
        return { id, startDate, multi, advertiser, copy, video, domain, cta, hashtags };
      });
      return { total, ads };
    });
    result.meta.push({ keyword: q, ...r });
  } catch (e) {
    result.errors.push({ step: `meta:${q}`, error: String(e).slice(0, 300) });
  }
}

// 2) 유튜브 쇼츠 인기 음원 (한국, 주간)
try {
  await page.goto("https://charts.youtube.com/charts/TopShortsSongs/kr/weekly", { timeout: 60000 });
  await page.waitForTimeout(6000);
  result.youtube = await page.evaluate(() => {
    const t = document.body.innerText;
    const period = (t.match(/\d+월 \d+\s*[–-]\s*\d+,\s*\d{4}/) || [""])[0];
    const rows = [...document.querySelectorAll("ytmc-entry-row")].slice(0, 20).map((r) =>
      r.innerText.split("\n").map((s) => s.trim()).filter(Boolean)
    );
    return { period, rows, rawText: rows.length ? "" : t.slice(0, 4000) };
  });
} catch (e) {
  result.errors.push({ step: "youtube", error: String(e).slice(0, 300) });
}

// 3) 네이버 데이터랩: 2026-11-26 현재 자동 조회가 안 돼서 뺐다 (조회 버튼이 화면 밖, 캡처 무응답).
//    고치기 전까지 리포트에는 "확인 못 함"으로 적는다. guide.md "다음에 고칠 것" 참고.
result.datalab = { status: "확인 못 함" };

await fs.writeFile(`${BASE}/raw/${WEEK}.json`, JSON.stringify(result, null, 1), "utf8");
console.log(JSON.stringify({
  taskSpaceId: task.spaceId,
  file: `${BASE}/raw/${WEEK}.json`,
  meta: result.meta.map((m) => ({ keyword: m.keyword, total: m.total, ads: m.ads.length })),
  youtubeRows: result.youtube?.rows?.length ?? 0,
  errors: result.errors,
}, null, 1));
await task.finish({ keep: [] });
