// 먹어도 될까? — 메뉴판 사진을 번역하고 내 식이 조건과 맞는지 알려 주는 앱
// 사진 + 식이 조건을 Claude API(Messages)로 보내고, 정해진 JSON 형식으로 결과를 받는다.

const SDK_URL = "https://esm.sh/@anthropic-ai/sdk@0.39.0";
const MODEL = "claude-opus-5-5";

const DIETS = [
  { id: "crustacean", label: "갑각류 (새우·게)" },
  { id: "shellfish", label: "조개·굴" },
  { id: "fish", label: "생선" },
  { id: "peanut", label: "땅콩" },
  { id: "treenut", label: "견과류" },
  { id: "milk", label: "우유·유제품" },
  { id: "egg", label: "달걀" },
  { id: "wheat", label: "밀·글루텐" },
  { id: "soy", label: "대두" },
  { id: "sesame", label: "참깨" },
  { id: "pork", label: "돼지고기" },
  { id: "beef", label: "소고기" },
  { id: "alcohol", label: "술·알코올" },
  { id: "vegetarian", label: "채식 (고기·생선 X)" },
  { id: "vegan", label: "비건 (동물성 X)" },
];

const KEYS = { diet: "menucheck.diet", custom: "menucheck.custom", apiKey: "menucheck.apiKey" };

// 브라우저 저장소는 막혀 있을 수 있으니 항상 try/catch
const store = {
  get(key, fallback) {
    try {
      const v = localStorage.getItem(key);
      return v === null ? fallback : JSON.parse(v);
    } catch {
      return fallback;
    }
  },
  set(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* 저장 못 해도 앱은 동작 */ }
  },
  remove(key) {
    try { localStorage.removeItem(key); } catch { /* 무시 */ }
  },
};

const $ = (id) => document.getElementById(id);
let imageBase64 = null;

// ---------- 1. 식이 조건 ----------
function renderChips() {
  const selected = new Set(store.get(KEYS.diet, []));
  const wrap = $("chips");
  wrap.replaceChildren();
  for (const d of DIETS) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip";
    b.textContent = d.label;
    b.setAttribute("aria-pressed", String(selected.has(d.id)));
    b.addEventListener("click", () => {
      const now = new Set(store.get(KEYS.diet, []));
      if (now.has(d.id)) now.delete(d.id); else now.add(d.id);
      store.set(KEYS.diet, [...now]);
      b.setAttribute("aria-pressed", String(now.has(d.id)));
    });
    wrap.append(b);
  }
  $("customDiet").value = store.get(KEYS.custom, "");
}

function currentRestrictions() {
  const ids = new Set(store.get(KEYS.diet, []));
  const list = DIETS.filter((d) => ids.has(d.id)).map((d) => d.label);
  const custom = $("customDiet").value.trim();
  if (custom) list.push(custom);
  return list;
}

// ---------- 2. 사진 ----------
// 큰 사진은 긴 변 1568px로 줄여 JPEG로 보낸다 (전송량·비용 절약)
async function loadPhoto(file) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => reject(new Error("사진을 열 수 없어요."));
      i.src = url;
    });
    const max = 1568;
    const scale = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(img.naturalWidth * scale);
    canvas.height = Math.round(img.naturalHeight * scale);
    canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
    const dataUrl = canvas.toDataURL("image/jpeg", 0.85);
    imageBase64 = dataUrl.split(",")[1];
    $("preview").src = dataUrl;
    $("preview").hidden = false;
    $("analyze").disabled = false;
    setStatus("");
  } finally {
    URL.revokeObjectURL(url);
  }
}

// ---------- 3. Claude 호출 ----------
const SCHEMA = {
  type: "object",
  properties: {
    language: { type: "string", description: "메뉴판 언어 이름 (한국어, 예: 일본어)" },
    items: {
      type: "array",
      items: {
        type: "object",
        properties: {
          original: { type: "string", description: "메뉴판에 적힌 원래 메뉴 이름" },
          name_ko: { type: "string", description: "한국어 메뉴 이름" },
          description_ko: { type: "string", description: "어떤 음식인지 한 문장 (한국어)" },
          likely_ingredients: { type: "array", items: { type: "string" }, description: "보통 들어가는 재료 (한국어)" },
          verdict: { type: "string", enum: ["ok", "check", "avoid"] },
          reason_ko: { type: "string", description: "판정 이유 한 문장 (한국어)" },
          question_local: { type: "string", description: "직원에게 물을 짧고 공손한 질문 (메뉴판 언어)" },
          question_ko: { type: "string", description: "question_local을 그대로 한국어로 다시 옮긴 문장" },
        },
        required: ["original", "name_ko", "description_ko", "likely_ingredients", "verdict", "reason_ko", "question_local", "question_ko"],
        additionalProperties: false,
      },
    },
    note_ko: { type: "string", description: "전체 안내 한두 문장 (한국어). 없으면 빈 문자열" },
  },
  required: ["language", "items", "note_ko"],
  additionalProperties: false,
};

const SYSTEM = `당신은 해외에서 식당에 간 한국인 여행자를 돕는 메뉴판 도우미입니다.
사진 속 메뉴판에서 메뉴를 하나씩 읽고, 한국어로 옮기고, 여행자의 식이 조건과 맞는지 판정합니다.

판정 기준:
- avoid: 그 요리에 보통 여행자가 피하는 재료가 들어간다 (예: 새우튀김 + 갑각류).
- check: 들어갈 수도 있다. 국물·소스·튀김 기름·양념처럼 보이지 않게 들어가는 경우, 또는 메뉴 이름만으로 알 수 없는 경우.
- ok: 일반적인 조리법에서 피하는 재료가 분명히 없다.
- 조건이 하나도 없으면 모두 ok로 두고, reason_ko에 "식이 조건 없음"이라고 쓴다.
- 확실하지 않으면 ok가 아니라 check를 고른다. 이 결과는 알레르기와 관련될 수 있다.

question_local은 메뉴판 언어로, 직원에게 그 메뉴에 피하는 재료가 들어가는지 묻는 짧고 공손한 한 문장이다.
question_ko는 question_local을 덧붙이거나 빼지 말고 그대로 한국어로 다시 옮긴 문장이다.
메뉴가 너무 많으면 사진에서 읽히는 메뉴를 최대 25개까지만 다룬다.
사진이 메뉴판이 아니거나 글자를 읽을 수 없으면 items를 빈 배열로 두고 note_ko에 이유를 쓴다.`;

function userText(restrictions) {
  const list = restrictions.length ? restrictions.map((r) => `- ${r}`).join("\n") : "- (없음)";
  return `내 식이 조건:\n${list}\n\n이 메뉴판을 읽고 정해진 형식으로 답해 주세요.`;
}

async function analyze() {
  const apiKey = store.get(KEYS.apiKey, "");
  if (!apiKey) {
    setStatus("API 키가 없어요. 아래 '키 없이 쓰기'를 이용하거나 ⚙ 설정에서 키를 넣어 주세요.", true);
    $("nokey").scrollIntoView({ behavior: "smooth", block: "start" });
    return;
  }
  if (!imageBase64) return;

  const restrictions = currentRestrictions();
  setBusy(true);
  setStatus("메뉴판을 읽는 중이에요… (보통 10~40초)");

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
      // 안전 판단으로 거절되면 서버가 다른 모델로 자동 재시도
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: "default",
      output_config: {
        effort: "medium",
        format: { type: "json_schema", schema: SCHEMA },
      },
      system: SYSTEM,
      messages: [
        {
          role: "user",
          content: [
            { type: "image", source: { type: "base64", media_type: "image/jpeg", data: imageBase64 } },
            { type: "text", text: userText(restrictions) },
          ],
        },
      ],
    });

    if (response.stop_reason === "refusal") {
      setStatus("이 사진은 분석할 수 없다는 답이 왔어요. 다른 사진으로 해 보세요.", true);
      return;
    }
    if (response.stop_reason === "max_tokens") {
      setStatus("메뉴가 너무 많아 끝까지 읽지 못했어요. 메뉴판 일부만 찍어서 다시 해 보세요.", true);
      return;
    }

    const text = response.content.filter((b) => b.type === "text").map((b) => b.text).join("");
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      setStatus("결과를 읽지 못했어요. 다시 시도해 주세요.", true);
      return;
    }
    renderResult(normalize(data), restrictions, "");
    setStatus("");
  } catch (err) {
    if (err instanceof Anthropic.AuthenticationError) {
      setStatus("API 키가 맞지 않아요. ⚙ 설정에서 키를 확인해 주세요.", true);
    } else if (err instanceof Anthropic.RateLimitError) {
      setStatus("요청이 너무 많아요. 잠시 뒤에 다시 시도해 주세요.", true);
    } else if (err instanceof Anthropic.APIConnectionError) {
      setStatus("서버에 연결하지 못했어요. 인터넷 연결을 확인해 주세요.", true);
    } else if (err instanceof Anthropic.APIError) {
      setStatus(`오류가 났어요 (${err.status ?? "?"}). 잠시 뒤에 다시 시도해 주세요.`, true);
    } else {
      setStatus("알 수 없는 오류가 났어요. 다시 시도해 주세요.", true);
    }
    console.error(err);
  } finally {
    setBusy(false);
  }
}

// ---------- 4. 결과 ----------
const VERDICT = {
  avoid: { cls: "avoid", label: "🔴 피하세요" },
  check: { cls: "check", label: "🟡 확인 필요" },
  ok: { cls: "ok", label: "🟢 괜찮아 보임" },
};

function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text; // 모델 출력은 항상 textContent로 (HTML로 넣지 않음)
  return n;
}

// tag: "" (API 분석) · "예시" · "붙여넣음"
function renderResult(data, restrictions, tag) {
  const box = $("result");
  box.replaceChildren();
  const items = Array.isArray(data.items) ? data.items : [];

  const counts = { avoid: 0, check: 0, ok: 0 };
  for (const it of items) if (counts[it.verdict] !== undefined) counts[it.verdict]++;

  const summary = el("div", "summary");
  summary.append(el("span", "lang", `${data.language || "언어 확인 못 함"} 메뉴 ${items.length}개`));
  if (tag) summary.append(el("span", "demo-tag", tag));
  summary.append(el("span", "", `🔴 ${counts.avoid} · 🟡 ${counts.check} · 🟢 ${counts.ok}`));
  box.append(summary);

  const cond = restrictions.length ? restrictions.join(", ") : "없음";
  box.append(el("p", "note", `내 식이 조건: ${cond}`));
  if (data.note_ko) box.append(el("p", "note", data.note_ko));

  for (const it of items) {
    const v = VERDICT[it.verdict] || VERDICT.check;
    const card = el("article", `item ${v.cls}`);

    const head = el("div", "item-head");
    const names = el("div", "names");
    names.append(el("p", "original", it.original || ""), el("p", "name-ko", it.name_ko || ""));
    head.append(names, el("span", `badge ${v.cls}`, v.label));
    card.append(head);

    if (it.description_ko) card.append(el("p", "desc", it.description_ko));
    if (Array.isArray(it.likely_ingredients) && it.likely_ingredients.length) {
      const ul = el("ul", "ings");
      ul.setAttribute("aria-label", "들어갈 수 있는 재료");
      for (const ing of it.likely_ingredients) ul.append(el("li", "", ing));
      card.append(ul);
    }
    if (it.reason_ko) card.append(el("p", "reason", it.reason_ko));

    if (it.question_local) {
      const ask = el("button", "ghost ask", "🙋 직원에게 물어보기");
      ask.type = "button";
      ask.addEventListener("click", () => showToStaff(it.question_local, it.question_ko));
      card.append(ask);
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

// ---------- 예시 (API 키 없이 시연) ----------
const DEMO = {
  language: "일본어",
  note_ko: "예시 데이터예요. 실제 메뉴판 사진을 분석한 결과가 아니에요.",
  items: [
    {
      original: "豚骨ラーメン", name_ko: "돈코츠 라멘", description_ko: "돼지 뼈를 오래 끓인 진한 국물의 라멘",
      likely_ingredients: ["돼지 뼈 국물", "차슈(돼지고기)", "밀면", "파"], verdict: "avoid",
      reason_ko: "국물과 고명에 돼지고기가 들어가요.",
      question_local: "このラーメンに豚肉は入っていますか？", question_ko: "이 라멘에 돼지고기가 들어가나요?",
    },
    {
      original: "海老天丼", name_ko: "새우튀김 덮밥", description_ko: "새우튀김을 밥 위에 올리고 달짝지근한 소스를 뿌린 덮밥",
      likely_ingredients: ["새우", "튀김옷(밀가루·달걀)", "간장 소스", "밥"], verdict: "avoid",
      reason_ko: "주재료가 새우(갑각류)예요.",
      question_local: "エビ以外の天ぷらに変えられますか？", question_ko: "새우가 아닌 다른 튀김으로 바꿀 수 있나요?",
    },
    {
      original: "鶏の唐揚げ", name_ko: "닭튀김(가라아게)", description_ko: "간장·생강으로 밑간한 닭고기를 튀긴 요리",
      likely_ingredients: ["닭고기", "간장", "생강", "전분"], verdict: "check",
      reason_ko: "재료에는 없지만 새우튀김과 같은 기름에 튀길 수 있어요.",
      question_local: "エビと同じ油で揚げていますか？", question_ko: "새우와 같은 기름에 튀기나요?",
    },
    {
      original: "味噌汁", name_ko: "된장국(미소시루)", description_ko: "일본식 된장을 푼 맑은 국",
      likely_ingredients: ["된장", "가쓰오부시 육수", "두부", "미역"], verdict: "check",
      reason_ko: "육수에 해산물이 쓰일 수 있어 확인이 필요해요.",
      question_local: "お味噌汁のだしにエビは使っていますか？", question_ko: "된장국 육수에 새우를 쓰나요?",
    },
    {
      original: "枝豆", name_ko: "풋콩(에다마메)", description_ko: "삶은 풋콩에 소금을 뿌린 안주",
      likely_ingredients: ["풋콩", "소금"], verdict: "ok",
      reason_ko: "보통 콩과 소금만 들어가요.",
      question_local: "枝豆には塩以外に何か入っていますか？", question_ko: "풋콩에 소금 말고 다른 게 들어가나요?",
    },
  ],
};

function showDemo() {
  const restrictions = currentRestrictions();
  const shown = restrictions.length ? restrictions : ["갑각류 (새우·게)", "돼지고기"];
  renderResult(DEMO, shown, "예시");
  setStatus(restrictions.length ? "예시는 '갑각류 · 돼지고기' 기준으로 만든 결과예요." : "");
}

// ---------- 키 없이 쓰기: 프롬프트 복사 → 다른 AI 앱 → 답 붙여넣기 ----------
const ANSWER_SHAPE = `{
  "language": "메뉴판 언어 이름 (예: 일본어)",
  "items": [
    {
      "original": "메뉴판에 적힌 원래 이름",
      "name_ko": "한국어 이름",
      "description_ko": "어떤 음식인지 한 문장",
      "likely_ingredients": ["보통 들어가는 재료"],
      "verdict": "ok, check, avoid 중 하나",
      "reason_ko": "판정 이유 한 문장",
      "question_local": "직원에게 물을 질문 (메뉴판 언어)",
      "question_ko": "question_local을 그대로 한국어로 옮긴 문장"
    }
  ],
  "note_ko": "전체 안내 (없으면 빈 문자열)"
}`;

function buildCopyPrompt(restrictions) {
  return `${SYSTEM}

첨부한 사진이 메뉴판이에요.
${userText(restrictions)}

답 형식: 다른 설명 없이 아래 모양의 JSON 하나만 코드 블록으로 답해 주세요.
${ANSWER_SHAPE}`;
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // 클립보드 권한이 없을 때: 보이는 칸을 선택해서 복사
    const ta = $("promptText");
    ta.closest("details").open = true;
    ta.focus();
    ta.select();
    try { return document.execCommand("copy"); } catch { return false; }
  }
}

async function onCopyPrompt() {
  const prompt = buildCopyPrompt(currentRestrictions());
  $("promptText").value = prompt;
  const ok = await copyText(prompt);
  $("copyState").textContent = ok ? "복사했어요 ✓" : "아래 '프롬프트 직접 보기'에서 길게 눌러 복사해 주세요";
}

// 답에서 JSON만 꺼낸다 (코드 블록 · 앞뒤 설명 허용)
function extractJson(text) {
  const fence = text.match(/```(?:json)?\s*([\s\S]*?)```/i);
  const s = fence ? fence[1] : text;
  const start = s.indexOf("{");
  const end = s.lastIndexOf("}");
  if (start < 0 || end <= start) throw new Error("no json");
  return JSON.parse(s.slice(start, end + 1));
}

const str = (v) => (typeof v === "string" ? v : v == null ? "" : String(v));

function normVerdict(v) {
  const s = str(v).trim().toLowerCase();
  if (s.includes("avoid") || s.includes("🔴") || s.includes("피하")) return "avoid";
  // '괜찮지 않음' 같은 말이 ok로 잡히지 않게, 정확히 맞을 때만 ok
  if (s === "ok" || s.includes("🟢") || /^괜찮(음|아 보임)?$/.test(s)) return "ok";
  return "check"; // 모르면 항상 '확인 필요'
}

// API 결과든 붙여넣은 결과든 같은 모양으로 맞춘다
function normalize(data) {
  const items = Array.isArray(data && data.items) ? data.items : [];
  return {
    language: str(data && data.language),
    note_ko: str(data && data.note_ko),
    items: items.filter((it) => it && typeof it === "object").map((it) => ({
      original: str(it.original),
      name_ko: str(it.name_ko),
      description_ko: str(it.description_ko),
      likely_ingredients: Array.isArray(it.likely_ingredients) ? it.likely_ingredients.map(str).filter(Boolean) : [],
      verdict: normVerdict(it.verdict),
      reason_ko: str(it.reason_ko),
      question_local: str(it.question_local),
      question_ko: str(it.question_ko),
    })),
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
  try {
    data = normalize(extractJson(text));
  } catch {
    s.textContent = "답에서 결과를 찾지 못했어요. 답 전체를 그대로 복사했는지 확인해 주세요.";
    s.classList.add("error");
    return;
  }
  if (!data.items.length && !data.note_ko) {
    s.textContent = "답에 메뉴가 없어요. 사진을 첨부했는지 확인해 주세요.";
    s.classList.add("error");
    return;
  }
  s.textContent = "";
  renderResult(data, currentRestrictions(), "붙여넣음");
}

// ---------- 설정 ----------
function openSettings() {
  $("apiKey").value = store.get(KEYS.apiKey, "");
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
  $("analyze").textContent = busy ? "분석 중…" : "분석하기";
  $("photo").disabled = busy;
}

// ---------- 연결 ----------
renderChips();
$("customDiet").addEventListener("input", (e) => store.set(KEYS.custom, e.target.value));
$("photo").addEventListener("change", (e) => {
  const f = e.target.files && e.target.files[0];
  if (f) loadPhoto(f).catch((err) => setStatus(err.message, true));
});
$("analyze").addEventListener("click", analyze);
$("demo").addEventListener("click", showDemo);
$("copyPrompt").addEventListener("click", onCopyPrompt);
$("showPasted").addEventListener("click", onShowPasted);
$("openSettings").addEventListener("click", openSettings);
$("settings").addEventListener("close", () => {
  if ($("settings").returnValue === "save") {
    const k = $("apiKey").value.trim();
    if (k) { store.set(KEYS.apiKey, k); setStatus("API 키를 저장했어요."); }
  }
});
$("deleteKey").addEventListener("click", () => {
  store.remove(KEYS.apiKey);
  $("apiKey").value = "";
  setStatus("API 키를 지웠어요.");
});
$("closeShow").addEventListener("click", () => { $("show").hidden = true; });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") $("show").hidden = true; });

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => { /* 설치 기능만 빠지고 앱은 동작 */ });
}
