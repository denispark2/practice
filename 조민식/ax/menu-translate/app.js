// 메뉴판 번역 — 외국어 메뉴판 사진을 우리말 메뉴판으로 옮겨 준다.
// API 키가 있으면 Claude API로 바로, 없으면 프롬프트 복사 → 다른 AI 앱 → 답 붙여넣기.

const SDK_URL = "https://esm.sh/@anthropic-ai/sdk@0.39.0";
const MODEL = "claude-opus-5-5";
const KEY_STORE = "menutranslate.apiKey";

const store = {
  get(key, fallback) {
    try { const v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); } catch { return fallback; }
  },
  set(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* 무시 */ } },
  remove(key) { try { localStorage.removeItem(key); } catch { /* 무시 */ } },
};

const $ = (id) => document.getElementById(id);
let imageBase64 = null;
let photoCanvas = null; // 줄인 메뉴판 사진 (복사하기에 씀)

// ---------- 사진 (긴 변 1568px JPEG로 줄임) ----------
async function loadPhoto(file) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => reject(new Error("사진을 열 수 없어요."));
      i.src = url;
    });
    const scale = Math.min(1, 1568 / Math.max(img.naturalWidth, img.naturalHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(img.naturalWidth * scale);
    canvas.height = Math.round(img.naturalHeight * scale);
    canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
    const dataUrl = canvas.toDataURL("image/jpeg", 0.85);
    imageBase64 = dataUrl.split(",")[1];
    photoCanvas = canvas;
    setImageState("");
    $("preview").src = dataUrl;
    $("preview").hidden = false;
    $("analyze").disabled = false;
    setStatus("");
  } finally {
    URL.revokeObjectURL(url);
  }
}

// ---------- 결과 형식 ----------
const ITEM = {
  type: "object",
  properties: {
    original: { type: "string", description: "메뉴판에 적힌 원래 이름" },
    name_ko: { type: "string", description: "우리말 이름 (음식 이름은 읽는 소리 + 뜻, 예: 오야코동(닭고기 달걀 덮밥))" },
    description_ko: { type: "string", description: "어떤 음식인지 한 문장. 메뉴판에 설명이 있으면 그것을 옮김" },
    price: { type: "string", description: "메뉴판에 적힌 가격 그대로 (없으면 빈 문자열)" },
    dish_en: { type: "string", description: "이 음식의 일반적인 영어 이름 (위키백과 사진 검색용, 예: Oyakodon)" },
    order_local: { type: "string", description: "이 메뉴를 하나 주문하는 짧고 공손한 문장 (메뉴판 언어)" },
    order_ko: { type: "string", description: "order_local을 그대로 우리말로 옮긴 문장" },
  },
  required: ["original", "name_ko", "description_ko", "price", "dish_en", "order_local", "order_ko"],
  additionalProperties: false,
};

const SCHEMA = {
  type: "object",
  properties: {
    language: { type: "string", description: "메뉴판 언어 이름 (우리말, 예: 일본어)" },
    lang_code: { type: "string", description: "메뉴판 언어 코드 (ISO 639-1, 예: ja)" },
    restaurant: { type: "string", description: "가게 이름을 우리말로 (원문 병기). 없으면 빈 문자열" },
    sections: {
      type: "array",
      items: {
        type: "object",
        properties: {
          title_original: { type: "string", description: "메뉴판의 구분 이름 원문 (없으면 빈 문자열)" },
          title_ko: { type: "string", description: "구분 이름 우리말 (없으면 '메뉴')" },
          items: { type: "array", items: ITEM },
        },
        required: ["title_original", "title_ko", "items"],
        additionalProperties: false,
      },
    },
    note_ko: { type: "string", description: "읽기 어려운 부분 등 안내 (없으면 빈 문자열)" },
  },
  required: ["language", "lang_code", "restaurant", "sections", "note_ko"],
  additionalProperties: false,
};

const SYSTEM = `당신은 해외 식당에 간 한국인을 돕는 메뉴판 번역가입니다.
사진 속 메뉴판을 처음부터 끝까지 읽고 우리말 메뉴판으로 옮깁니다.

- 메뉴판의 구분(예: 식사, 음료)을 그대로 살려 sections로 나눕니다. 구분이 없으면 하나로 둡니다.
- name_ko는 한국 사람이 이해하기 쉽게 씁니다. 널리 알려진 이름은 소리대로 쓰고 괄호에 뜻을 붙입니다 (예: 오야코동(닭고기 달걀 덮밥)).
- description_ko는 처음 보는 사람도 어떤 음식인지 알 수 있게 한 문장으로 씁니다. 메뉴판에 설명이 있으면 그것을 옮깁니다.
- price는 메뉴판에 적힌 그대로 씁니다. 환율로 바꾸지 않습니다.
- dish_en은 그 음식의 널리 쓰이는 영어 이름입니다 (위키백과에서 대표 사진을 찾는 데 씀). 음료처럼 일반 이름이 없으면 가장 가까운 일반 이름을 씁니다.
- order_local은 그 메뉴를 하나 주문하는 짧고 공손한 문장(메뉴판 언어)이고, order_ko는 그 문장을 덧붙이거나 빼지 말고 우리말로 옮긴 것입니다.
- 읽히지 않는 글자는 지어내지 말고 note_ko에 적습니다.
- 메뉴가 너무 많으면 읽히는 순서대로 최대 40개까지만 다룹니다.
- 사진이 메뉴판이 아니면 sections를 빈 배열로 두고 note_ko에 이유를 씁니다.`;

const USER_TEXT = "이 메뉴판을 우리말로 옮겨 주세요.";

// ---------- API로 번역 ----------
async function analyze() {
  const apiKey = store.get(KEY_STORE, "");
  if (!apiKey) {
    setStatus("API 키가 없어요. 아래 '키 없이 쓰기'를 이용하거나 ⚙ 설정에서 키를 넣어 주세요.", true);
    $("nokey").scrollIntoView({ behavior: "smooth", block: "start" });
    return;
  }
  if (!imageBase64) return;

  setBusy(true);
  setStatus("메뉴판을 번역하는 중이에요… (보통 10~40초)");

  let Anthropic;
  try {
    ({ default: Anthropic } = await import(SDK_URL));
  } catch {
    setBusy(false);
    setStatus("필요한 파일을 불러오지 못했어요. 인터넷 연결을 확인해 주세요.", true);
    return;
  }

  try {
    const client = new Anthropic({ apiKey, dangerouslyAllowBrowser: true });
    const response = await client.beta.messages.create({
      model: MODEL,
      max_tokens: 16000,
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: "default",
      output_config: { effort: "medium", format: { type: "json_schema", schema: SCHEMA } },
      system: SYSTEM,
      messages: [{
        role: "user",
        content: [
          { type: "image", source: { type: "base64", media_type: "image/jpeg", data: imageBase64 } },
          { type: "text", text: USER_TEXT },
        ],
      }],
    });

    if (response.stop_reason === "refusal") {
      setStatus("이 사진은 번역할 수 없다는 답이 왔어요. 다른 사진으로 해 보세요.", true);
      return;
    }
    if (response.stop_reason === "max_tokens") {
      setStatus("메뉴가 너무 많아 끝까지 옮기지 못했어요. 메뉴판 일부만 찍어서 다시 해 보세요.", true);
      return;
    }
    const text = response.content.filter((b) => b.type === "text").map((b) => b.text).join("");
    let data;
    try { data = JSON.parse(text); } catch {
      setStatus("결과를 읽지 못했어요. 다시 시도해 주세요.", true);
      return;
    }
    renderResult(normalize(data), "");
    setStatus("");
  } catch (err) {
    if (err instanceof Anthropic.AuthenticationError) setStatus("API 키가 맞지 않아요. ⚙ 설정에서 키를 확인해 주세요.", true);
    else if (err instanceof Anthropic.RateLimitError) setStatus("요청이 너무 많아요. 잠시 뒤에 다시 시도해 주세요.", true);
    else if (err instanceof Anthropic.APIConnectionError) setStatus("서버에 연결하지 못했어요. 인터넷 연결을 확인해 주세요.", true);
    else if (err instanceof Anthropic.APIError) setStatus(`오류가 났어요 (${err.status ?? "?"}). 잠시 뒤에 다시 시도해 주세요.`, true);
    else setStatus("알 수 없는 오류가 났어요. 다시 시도해 주세요.", true);
    console.error(err);
  } finally {
    setBusy(false);
  }
}

// ---------- 키 없이: 프롬프트 복사 → 답 붙여넣기 ----------
const ANSWER_SHAPE = `{
  "language": "메뉴판 언어 (예: 일본어)",
  "lang_code": "메뉴판 언어 코드 (예: ja)",
  "restaurant": "가게 이름 우리말(원문) 또는 빈 문자열",
  "sections": [
    {
      "title_original": "구분 이름 원문",
      "title_ko": "구분 이름 우리말",
      "items": [
        {
          "original": "원래 메뉴 이름",
          "name_ko": "우리말 이름",
          "description_ko": "어떤 음식인지 한 문장",
          "price": "메뉴판 가격 그대로",
          "dish_en": "이 음식의 일반적인 영어 이름 (예: Oyakodon)",
          "order_local": "이 메뉴 하나 주문하는 문장 (메뉴판 언어)",
          "order_ko": "order_local을 우리말로 옮긴 문장"
        }
      ]
    }
  ],
  "note_ko": "안내 (없으면 빈 문자열)"
}`;

function buildCopyPrompt() {
  return `${SYSTEM}

첨부한 사진이 메뉴판이에요. ${USER_TEXT}

답 형식: 다른 설명 없이 아래 모양의 JSON 하나만 코드 블록으로 답해 주세요.
${ANSWER_SHAPE}`;
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = $("promptText");
    ta.closest("details").open = true;
    ta.focus();
    ta.select();
    try { return document.execCommand("copy"); } catch { return false; }
  }
}

// 메뉴판 사진을 클립보드에 이미지로 복사 (브라우저는 PNG만 받는 경우가 많음)
function setImageState(msg, isError = false) {
  const s = $("imageState");
  s.textContent = msg;
  s.classList.toggle("error", isError);
}

async function onCopyImage() {
  if (!photoCanvas) {
    setImageState("먼저 위에서 메뉴판 사진을 골라 주세요", true);
    $("photo").closest(".card").scrollIntoView({ behavior: "smooth", block: "start" });
    return;
  }
  if (!navigator.clipboard || typeof navigator.clipboard.write !== "function" || typeof ClipboardItem === "undefined") {
    setImageState("이 브라우저는 사진 복사를 지원하지 않아요. 사진을 직접 첨부해 주세요", true);
    return;
  }
  const blobPromise = new Promise((resolve, reject) =>
    photoCanvas.toBlob((b) => (b ? resolve(b) : reject(new Error("toBlob"))), "image/png"));
  try {
    // Safari는 클릭과 같은 순간에 write를 불러야 해서 Promise를 그대로 넘긴다
    await navigator.clipboard.write([new ClipboardItem({ "image/png": blobPromise })]);
  } catch {
    try {
      const blob = await blobPromise;
      await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
    } catch {
      setImageState("사진을 복사하지 못했어요. 사진을 직접 첨부해 주세요", true);
      return;
    }
  }
  setImageState("사진을 복사했어요 ✓");
}

async function onCopyPrompt() {
  const prompt = buildCopyPrompt();
  $("promptText").value = prompt;
  const ok = await copyText(prompt);
  $("copyState").textContent = ok ? "복사했어요 ✓" : "아래 '프롬프트 직접 보기'에서 길게 눌러 복사해 주세요";
}

function extractJson(text) {
  const fence = text.match(/```(?:json)?\s*([\s\S]*?)```/i);
  const s = fence ? fence[1] : text;
  const start = s.indexOf("{");
  const end = s.lastIndexOf("}");
  if (start < 0 || end <= start) throw new Error("no json");
  return JSON.parse(s.slice(start, end + 1));
}

const str = (v) => (typeof v === "string" ? v : v == null ? "" : String(v));

function normItem(it) {
  return {
    original: str(it.original),
    name_ko: str(it.name_ko),
    description_ko: str(it.description_ko),
    price: str(it.price),
    dish_en: str(it.dish_en),
    order_local: str(it.order_local),
    order_ko: str(it.order_ko),
  };
}

// 구분 없이 items만 온 답도 받아 준다
function normalize(data) {
  const d = data && typeof data === "object" ? data : {};
  let sections = Array.isArray(d.sections) ? d.sections : [];
  if (!sections.length && Array.isArray(d.items)) sections = [{ title_original: "", title_ko: "메뉴", items: d.items }];
  return {
    language: str(d.language),
    lang_code: langCodeOf(str(d.lang_code), str(d.language)),
    restaurant: str(d.restaurant),
    note_ko: str(d.note_ko),
    sections: sections
      .filter((s) => s && typeof s === "object")
      .map((s) => ({
        title_original: str(s.title_original),
        title_ko: str(s.title_ko) || "메뉴",
        items: (Array.isArray(s.items) ? s.items : []).filter((it) => it && typeof it === "object").map(normItem),
      }))
      .filter((s) => s.items.length),
  };
}

function onShowPasted() {
  const s = $("pasteStatus");
  const text = $("pasteBox").value.trim();
  s.classList.remove("error");
  if (!text) {
    s.textContent = "먼저 ChatGPT·Claude의 답을 붙여넣어 주세요.";
    s.classList.add("error");
    return;
  }
  let data;
  try { data = normalize(extractJson(text)); } catch {
    s.textContent = "답에서 번역 결과를 찾지 못했어요. 답 전체를 그대로 복사했는지 확인해 주세요.";
    s.classList.add("error");
    return;
  }
  if (!data.sections.length && !data.note_ko) {
    s.textContent = "답에 메뉴가 없어요. 사진을 첨부했는지 확인해 주세요.";
    s.classList.add("error");
    return;
  }
  s.textContent = "";
  renderResult(data, "붙여넣음");
}

// ---------- 대표 사진 (위키백과, 키 필요 없음) ----------
const LANG_BY_NAME = {
  일본어: "ja", 영어: "en", 중국어: "zh", 태국어: "th", 베트남어: "vi", 프랑스어: "fr",
  이탈리아어: "it", 스페인어: "es", 독일어: "de", 러시아어: "ru", 인도네시아어: "id", 한국어: "ko",
};

function langCodeOf(code, name) {
  const c = code.trim().toLowerCase();
  if (/^[a-z]{2,3}$/.test(c)) return c;
  return LANG_BY_NAME[name.trim()] || "";
}

const thumbCache = new Map();

// 위키백과 검색 1등 문서의 대표 사진. 없거나 실패하면 null
function wikiThumb(lang, query) {
  const key = `${lang}|${query}`;
  if (thumbCache.has(key)) return thumbCache.get(key);
  const p = (async () => {
    try {
      const url = `https://${lang}.wikipedia.org/w/api.php?action=query&format=json&origin=*`
        + `&generator=search&gsrlimit=1&gsrsearch=${encodeURIComponent(query)}`
        + "&prop=pageimages|info&inprop=url&piprop=thumbnail&pithumbsize=240";
      const res = await fetch(url);
      if (!res.ok) return null;
      const json = await res.json();
      const pages = json.query && json.query.pages;
      if (!pages) return null;
      const page = Object.values(pages)[0];
      if (!page || !page.thumbnail) return null;
      return { src: page.thumbnail.source, url: page.fullurl, title: page.title };
    } catch {
      return null;
    }
  })();
  thumbCache.set(key, p);
  return p;
}

// 영어 이름 → 원래 이름(메뉴판 언어) → 우리말 이름 순서로 찾아본다
async function findPhoto(it, langCode) {
  const koBase = it.name_ko.replace(/\(.*?\)/g, "").trim();
  const tries = [["en", it.dish_en], [langCode, it.original], ["ko", koBase]];
  for (const [lang, q] of tries) {
    if (!lang || !q || !/^[a-z]{2,3}$/.test(lang)) continue;
    const hit = await wikiThumb(lang, q);
    if (hit) return hit;
  }
  return null;
}

function attachPhoto(slot, it, langCode) {
  findPhoto(it, langCode).then((hit) => {
    if (!hit) { slot.remove(); return; }
    const a = document.createElement("a");
    a.className = "thumb";
    a.href = hit.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.title = `위키백과: ${hit.title}`;
    const img = document.createElement("img");
    img.src = hit.src;
    img.alt = `${it.name_ko} 참고 사진`;
    img.loading = "lazy";
    img.referrerPolicy = "no-referrer";
    img.onerror = () => slot.remove();
    a.append(img);
    slot.replaceChildren(a);
    slot.classList.remove("loading");
  });
}

// ---------- 결과 그리기 (모델 출력은 항상 textContent) ----------
function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
}

function renderResult(data, tag) {
  const box = $("result");
  box.replaceChildren();
  const count = data.sections.reduce((n, s) => n + s.items.length, 0);

  const summary = el("div", "summary");
  summary.append(el("span", "lang", `${data.language || "언어 확인 못 함"} 메뉴판 · ${count}개`));
  if (tag) summary.append(el("span", "demo-tag", tag));
  box.append(summary);
  if (data.restaurant) box.append(el("p", "note", `가게: ${data.restaurant}`));
  if (data.note_ko) box.append(el("p", "note", data.note_ko));
  box.append(el("p", "note", "📷 사진은 위키백과의 대표 사진이라 이 가게의 실제 음식과 다를 수 있어요. 누르면 출처가 열려요."));

  for (const sec of data.sections) {
    const card = el("section", "section-card");
    const h = el("h3", "section-title", sec.title_ko);
    if (sec.title_original) h.append(el("small", "", sec.title_original));
    card.append(h);

    for (const it of sec.items) {
      const row = el("div", "menu-row");
      const slot = el("div", "thumb-slot loading");
      row.append(slot);
      attachPhoto(slot, it, data.lang_code);
      const names = el("div", "names");
      names.append(el("p", "ko", it.name_ko || it.original), el("p", "orig", it.original));
      if (it.description_ko) names.append(el("p", "desc", it.description_ko));
      const right = el("div", "right");
      if (it.price) right.append(el("span", "price", it.price));
      if (it.order_local) {
        const b = el("button", "order", "🙋 이거 주세요");
        b.type = "button";
        b.addEventListener("click", () => showToStaff(it.order_local, it.order_ko));
        right.append(b);
      }
      names.append(right);
      row.append(names);
      card.append(row);
    }
    box.append(card);
  }

  box.hidden = false;
  box.scrollIntoView({ behavior: "smooth", block: "start" });
}

function showToStaff(local, ko) {
  $("showLocal").textContent = local;
  $("showKo").textContent = ko ? `(뜻: ${ko})` : "";
  $("show").hidden = false;
  $("closeShow").focus();
}

// ---------- 예시 ----------
const DEMO = {
  language: "일본어",
  lang_code: "ja",
  restaurant: "이자카야 사쿠라(居酒屋 さくら)",
  note_ko: "예시 데이터예요. 실제 메뉴판 사진을 번역한 결과가 아니에요.",
  sections: [
    {
      title_original: "ごはん・麺", title_ko: "밥·면",
      items: [
        { original: "豚骨ラーメン", name_ko: "돈코츠 라멘(돼지뼈 라멘)", description_ko: "돼지 뼈를 오래 끓인 진한 국물의 라멘", price: "¥950", dish_en: "Tonkotsu ramen", order_local: "豚骨ラーメンをひとつください。", order_ko: "돈코츠 라멘 하나 주세요." },
        { original: "親子丼", name_ko: "오야코동(닭고기 달걀 덮밥)", description_ko: "닭고기와 달걀을 달큰한 간장 양념에 익혀 밥에 올린 덮밥", price: "¥880", dish_en: "Oyakodon", order_local: "親子丼をひとつください。", order_ko: "오야코동 하나 주세요." },
      ],
    },
    {
      title_original: "一品料理", title_ko: "단품 요리",
      items: [
        { original: "鶏の唐揚げ", name_ko: "가라아게(일본식 닭튀김)", description_ko: "간장·생강으로 밑간한 닭고기 튀김", price: "¥650", dish_en: "Karaage", order_local: "鶏の唐揚げをひとつください。", order_ko: "가라아게 하나 주세요." },
        { original: "枝豆", name_ko: "에다마메(삶은 풋콩)", description_ko: "삶아서 소금을 뿌린 풋콩, 대표적인 술안주", price: "¥350", dish_en: "Edamame", order_local: "枝豆をひとつください。", order_ko: "에다마메 하나 주세요." },
      ],
    },
  ],
};

// ---------- 공통 ----------
function openSettings() {
  $("apiKey").value = store.get(KEY_STORE, "");
  const dlg = $("settings");
  if (typeof dlg.showModal === "function") dlg.showModal(); else dlg.setAttribute("open", "");
}
function setStatus(msg, isError = false) {
  const s = $("status");
  s.textContent = msg;
  s.classList.toggle("error", isError);
}
function setBusy(busy) {
  $("analyze").disabled = busy || !imageBase64;
  $("analyze").textContent = busy ? "번역 중…" : "번역하기";
  $("photo").disabled = busy;
}

$("photo").addEventListener("change", (e) => {
  const f = e.target.files && e.target.files[0];
  if (f) loadPhoto(f).catch((err) => setStatus(err.message, true));
});
$("analyze").addEventListener("click", analyze);
$("demo").addEventListener("click", () => renderResult(normalize(DEMO), "예시"));
$("copyImage").addEventListener("click", onCopyImage);
$("copyPrompt").addEventListener("click", onCopyPrompt);
$("showPasted").addEventListener("click", onShowPasted);
$("openSettings").addEventListener("click", openSettings);
$("settings").addEventListener("close", () => {
  if ($("settings").returnValue === "save") {
    const k = $("apiKey").value.trim();
    if (k) { store.set(KEY_STORE, k); setStatus("API 키를 저장했어요."); }
  }
});
$("deleteKey").addEventListener("click", () => {
  store.remove(KEY_STORE);
  $("apiKey").value = "";
  setStatus("API 키를 지웠어요.");
});
$("closeShow").addEventListener("click", () => { $("show").hidden = true; });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") $("show").hidden = true; });

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => { /* 설치 기능만 빠지고 앱은 동작 */ });
}
