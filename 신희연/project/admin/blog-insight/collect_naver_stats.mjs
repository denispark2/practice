// 네이버 블로그 통계 수집 (ego-browser 전용, 신희연)
// 실행: ego-browser nodejs < "신희연/project/admin/blog-insight/collect_naver_stats.mjs"
// ego-browser(로그인된 네이버)에서 두 블로그의 순방문자수 · 방문 횟수(최근 15일) · 어제 조회수 순위를 읽어
// stats-latest.json 에 저장합니다. 그 다음 update_blog_insight.py --ingest 가 입력 파일에 채웁니다.
// 로그인·비밀번호 입력은 하지 않습니다. 로그인이 안 된 블로그는 status: "login_required"로 남깁니다.

const OUT = "/Users/siniyeoni/Documents/★ 희연취업/2026 취준/CJ 올리브네트웍스 AX 부트캠프/data/신희연/project/admin/blog-insight/stats-latest.json";
const BLOGS = ["seminiyeon", "0228heeyeon"];
const STAT = "https://blog.stat.naver.com/blog";

const fs = await import("node:fs/promises");
const task = await taskSpace("naver blog stats daily " + new Date().toISOString().slice(0, 16));
const page = task.page("p1");

async function readText(url) {
  await page.goto(url, { timeout: 30000 });
  await page.waitForFunction(
    () => !document.body.innerText.includes("데이터를 불러오고 있습니다"),
    undefined, { timeout: 15000 },
  ).catch(() => {});
  await page.waitForTimeout(1500);
  return { url: await page.url(), text: await page.evaluate(() => document.body.innerText) };
}

// "2026.12.09. (수)\t12" 같은 줄 → { "2026-12-09": 12 }  (첫 번째 숫자 칸 = 전체)
function parseDaily(text) {
  const out = {};
  for (const m of text.matchAll(/(\d{4})\.(\d{2})\.(\d{2})\. \([^)]+\)\t([\d,]+)/g)) {
    out[`${m[1]}-${m[2]}-${m[3]}`] = Number(m[4].replace(/,/g, ""));
  }
  return out;
}

// 조회수 순위: "순위\t제목\t조회수\t타입\t작성일"
function parseRank(text) {
  const date = (text.match(/(\d{4})\.(\d{2})\.(\d{2})\./) || []).slice(1).join("-");
  const rows = [];
  for (const line of text.split("\n")) {
    const c = line.split("\t").map((s) => s.trim());
    if (c.length >= 3 && /^\d+$/.test(c[0]) && /^[\d,]+$/.test(c[2])) {
      rows.push({ rank: Number(c[0]), title: c[1], views: Number(c[2].replace(/,/g, "")), written: c[4] || "" });
    }
  }
  return { date, rows };
}

const result = { collected_at: new Date().toISOString(), blogs: {} };
for (const id of BLOGS) {
  // 주인 확인: 통계 화면(blog.stat)은 주인이 아니어도 0을 보여 줌 → 관리 화면이 열리는지로 확인
  await page.goto(`https://admin.blog.naver.com/${id}/stat/uv`, { timeout: 30000 });
  if (/nidlogin|nid\.naver\.com/.test(await page.url())) {
    result.blogs[id] = { status: "login_required" };
    continue;
  }
  const uv = await readText(`${STAT}/visit/uv?blogId=${id}&isIE8=false`);
  if (!uv.text.includes("순방문자수")) {
    result.blogs[id] = { status: "page_changed" };
    continue;
  }
  const visit = await readText(`${STAT}/visit/visit?blogId=${id}&isIE8=false`);
  const rank = await readText(`${STAT}/rank/cv/content?blogId=${id}&isIE8=false`);
  result.blogs[id] = {
    status: "ok",
    uv: parseDaily(uv.text),
    visit: parseDaily(visit.text),
    rank: parseRank(rank.text),
  };
}

await fs.writeFile(OUT, JSON.stringify(result, null, 2), "utf-8");
console.log(JSON.stringify(Object.fromEntries(Object.entries(result.blogs).map(([k, v]) =>
  [k, v.status === "ok" ? { days: Object.keys(v.uv).length, rankDate: v.rank.date, rankRows: v.rank.rows.length } : v.status])), null, 0));
console.log({ saved: OUT });
await task.finish({ keep: [] });
