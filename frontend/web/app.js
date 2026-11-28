// Gita Guidance: front end. No framework, no build step, no network beyond this machine.

const main = document.getElementById("main");

/* ---------------- tiny DOM helper (text is always set as text, never as HTML) ---------------- */
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "style" && typeof v === "object") for (const [p, val] of Object.entries(v)) el.style.setProperty(p, val);
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid.nodeType ? kid : String(kid));
  return el;
}
const svgUse = (id, cls) => {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 32 32"); s.setAttribute("aria-hidden", "true"); if (cls) s.setAttribute("class", cls);
  const u = document.createElementNS("http://www.w3.org/2000/svg", "use"); u.setAttribute("href", `#${id}`);
  s.append(u); return s;
};
const delay = (s) => ({ "--d": `${s}s` });

/* ---------------- settings ---------------- */
const DEFAULTS = { translit: true, translation: true, theme: "auto", size: "normal" };
const settings = { ...DEFAULTS, ...JSON.parse(localStorage.getItem("gita.settings") || "{}") };
function applySettings() {
  const root = document.documentElement;
  if (settings.theme === "auto") delete root.dataset.theme; else root.dataset.theme = settings.theme;
  root.dataset.size = settings.size;
  document.querySelectorAll(".translit").forEach((e) => (e.hidden = !settings.translit));
  document.querySelectorAll(".translation").forEach((e) => (e.hidden = !settings.translation));
  localStorage.setItem("gita.settings", JSON.stringify(settings));
}
function initSettings() {
  const dlg = document.getElementById("settings");
  const tl = document.getElementById("opt-translit"), tr = document.getElementById("opt-translation");
  document.getElementById("open-settings").addEventListener("click", () => {
    tl.checked = settings.translit; tr.checked = settings.translation;
    dlg.querySelector(`input[name=theme][value=${settings.theme}]`).checked = true;
    dlg.querySelector(`input[name=size][value=${settings.size}]`).checked = true;
    dlg.showModal();
  });
  tl.addEventListener("change", () => { settings.translit = tl.checked; applySettings(); });
  tr.addEventListener("change", () => { settings.translation = tr.checked; applySettings(); });
  dlg.querySelectorAll("input[name=theme]").forEach((r) => r.addEventListener("change", () => { settings.theme = r.value; applySettings(); }));
  dlg.querySelectorAll("input[name=size]").forEach((r) => r.addEventListener("change", () => { settings.size = r.value; applySettings(); }));
  applySettings();
}

/* ---------------- api ---------------- */
async function api(path, body) {
  const res = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  if (!res.ok) throw new Error(`${res.status}`);
  return res.json();
}

/* ---------------- shared pieces ---------------- */
const LISTENER = { Krishna: "Arjuna", Arjuna: "Krishna", Sanjaya: "Dhritarashtra", Dhritarashtra: "Sanjaya", Duryodhana: "Drona" };
function speakerLine(v) {
  if (!v.speaker) return null;
  const to = LISTENER[v.speaker];
  return to ? `${v.speaker} speaks to ${to}` : `${v.speaker} speaks`;
}

function sanskritBlock(text) {
  const lines = text.split("\n");
  const kids = [];
  lines.forEach((ln, i) => {
    const isUvaca = i === 0 && /उवाच\s*$/.test(ln);
    const last = i === lines.length - 1;
    if (isUvaca) kids.push(h("span", { class: "uvaca" }, ln));
    else { kids.push(last ? `${ln} ॥` : ln); if (!last) kids.push(h("br")); }
  });
  return h("p", { class: "sanskrit", lang: "sa" }, kids);
}

let audio;
function listenButton(src) {
  if (!src) return null;
  const btn = h("button", { type: "button", "aria-pressed": "false" }, "♪ Listen to the recitation");
  btn.addEventListener("click", () => {
    if (audio && audio.dataset.src === src && !audio.paused) { audio.pause(); return; }
    if (audio) audio.pause();
    audio = new Audio(src); audio.dataset.src = src;
    audio.addEventListener("play", () => { btn.textContent = "❚❚ Pause"; btn.setAttribute("aria-pressed", "true"); });
    const reset = () => { btn.textContent = "♪ Listen to the recitation"; btn.setAttribute("aria-pressed", "false"); };
    audio.addEventListener("pause", reset); audio.addEventListener("ended", reset);
    audio.play().catch(reset);
  });
  return h("div", { class: "listen" }, btn);
}

function scripture(v, d = 0.4) {
  return h("article", { class: "scripture reveal", style: delay(d), "aria-label": `Bhagavad Gita ${v.ref}` },
    h("p", { class: "ref" }, `Bhagavad Gita · ${v.ref}`),
    h("p", { class: "speaker" }, speakerLine(v) || v.chapter_name),
    sanskritBlock(v.sanskrit),
    h("p", { class: "translit", lang: "sa-Latn", hidden: !settings.translit }, v.transliteration),
    h("p", { class: "translation", hidden: !settings.translation }, `“${v.translation}”`),
    listenButton(v.audio),
  );
}

function bridge(d, label = "guidance for you") {
  return h("div", { class: "bridge", "aria-hidden": "true" },
    h("div", { class: "line", style: delay(d) }),
    h("span", { class: "reveal", style: delay(d + 0.9) }, svgUse("diya")),
    h("span", { class: "label reveal", style: delay(d + 1.1) }, label));
}

function contextDetails(v) {
  const body = h("div", { class: "body" }, h("p", { class: "hint" }, "Opening…"));
  const det = h("details", { class: "more" }, h("summary", {}, "Read the verses around it"), body);
  let loaded = false;
  det.addEventListener("toggle", async () => {
    if (!det.open || loaded) return;
    loaded = true;
    try {
      const ctx = await api(`/api/verse/${v.ref}/context?radius=2`);
      body.replaceChildren(h("ul", { class: "ctx" }, ctx.map((c) =>
        h("li", { class: c.ref === v.ref ? "here" : null },
          h("a", { href: `#/verse/${c.ref}` }, h("span", { class: "r" }, c.ref), c.translation)))));
    } catch { body.replaceChildren(h("p", { class: "hint" }, "Couldn't open the surrounding verses.")); }
  });
  return det;
}

function guidanceBlock(v, d) {
  const g = v.guidance;
  const parts = [];
  if (g) {
    parts.push(
      h("section", { class: "reveal", style: delay(d) }, h("h2", {}, "In the Gita"), h("p", {}, g.situation)),
      h("section", { class: "reveal", style: delay(d + 0.45) }, h("h2", {}, "What Krishna told Arjuna"),
        h("p", {}, g.krishna_advice),
        g.advice_refs.some((r) => r.ref !== v.ref) ? h("div", { class: "cites" }, g.advice_refs.filter((r) => r.ref !== v.ref).map((r) =>
          h("a", { class: "chip", href: `#/verse/${r.ref}`, title: r.translation }, r.ref))) : null),
      h("section", { class: "reveal", style: delay(d + 0.9) }, h("h2", {}, "What this means for you"), h("p", {}, g.for_you)),
      h("section", { class: "reveal", style: delay(d + 1.35) }, h("h2", {}, "What you can do"),
        h("ol", { class: "steps" }, g.what_to_do.map((s) => h("li", {}, s)))),
    );
  }
  parts.push(h("div", { class: "reveal", style: delay(d + (g ? 1.8 : 0.3)) },
    h("details", { class: "more" }, h("summary", {}, "What this verse means"), h("div", { class: "body" }, h("p", {}, v.explanation))),
    contextDetails(v)));
  return h("div", { class: "guidance" }, parts);
}

function supportPanel(s) {
  return h("aside", { class: "support reveal", style: delay(0.2), role: "note", "aria-label": "Support" },
    h("p", {}, s.message),
    s.regions.map((r) => [h("h3", {}, r.region), h("ul", {}, r.lines.map((l) =>
      h("li", {}, h("span", {}, l.name),
        l.number ? h("a", { href: `tel:${l.number.replace(/[^\d+]/g, "")}` }, l.number) : null)))]),
    h("p", { class: "then" }, "When you are ready, here is a verse that may help you hold on."));
}

/* ---------------- views ---------------- */
const EXAMPLES = [
  "I'm afraid my work will come to nothing",
  "I can't let go of my anger",
  "I lost someone I love",
  "I don't know what to do with my life",
  "I keep comparing myself to others",
  "My mind won't stop racing",
];

async function viewHome() {
  const ta = h("textarea", { id: "q", rows: 3, maxlength: 600, "aria-label": "What weighs on your mind?",
    placeholder: "Tell me what you're going through, in your own words…" });
  const btn = h("button", { class: "btn", type: "submit", disabled: true }, "Seek guidance");
  const grow = () => { ta.style.height = "auto"; ta.style.height = `${ta.scrollHeight}px`; btn.disabled = ta.value.trim().length < 2; };
  ta.addEventListener("input", grow);
  ta.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } });
  const form = h("form", { class: "ask reveal", style: delay(0.35), onsubmit: (e) => {
    e.preventDefault(); const q = ta.value.trim(); if (q.length >= 2) location.hash = `#/ask?q=${encodeURIComponent(q)}`;
  } }, ta, btn);
  const daily = h("section", { class: "daily reveal", style: delay(1.1), "aria-label": "Verse for today" });
  main.replaceChildren(h("div", { class: "home" },
    h("div", { class: "reveal", style: delay(0) }, svgUse("diya", "diya-lg")),
    h("h1", { class: "reveal", style: delay(0.1) }, "What weighs on your mind?"),
    h("p", { class: "sub reveal", style: delay(0.2) }, "Ask as Arjuna asked. The Gita answers."),
    form,
    h("p", { class: "hint reveal", style: delay(0.5) }, "Press Enter to ask · Shift + Enter for a new line"),
    h("ul", { class: "examples reveal", style: delay(0.7), "aria-label": "Examples" }, EXAMPLES.map((x) =>
      h("li", {}, h("a", { class: "chip", href: `#/ask?q=${encodeURIComponent(x)}` }, x)))),
    daily));
  setTimeout(() => ta.focus({ preventScroll: true }), 400);
  try {
    const v = await api("/api/daily");
    daily.append(h("h2", {}, "Verse for today"),
      h("p", { class: "sa", lang: "sa" }, v.sanskrit.split("\n").filter((l) => !/उवाच\s*$/.test(l)).join(" ")),
      h("p", { class: "en" }, `“${v.translation}”`),
      h("a", { href: `#/verse/${v.ref}` }, `Bhagavad Gita ${v.ref}`));
  } catch { /* the home page works without it */ }
}

async function viewAsk(q) {
  if (!q) { location.hash = "#/"; return; }
  document.title = "Gita Guidance";
  main.replaceChildren(h("div", { class: "breath", role: "status", "aria-live": "polite" },
    h("div", { class: "circle" }), h("p", {}, "Take a slow breath…")));
  const started = performance.now();
  let res;
  try { res = await api("/api/ask", { question: q }); }
  catch { main.replaceChildren(errorView("Something went wrong while searching. Please try again.")); return; }
  const wait = Math.max(0, 1400 - (performance.now() - started));   // an unhurried pause, even when search is instant
  await new Promise((r) => setTimeout(r, matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : wait));

  const v = res.answer;
  const base = res.crisis ? 0.9 : 0.4;
  main.replaceChildren(h("div", { class: "fade" },
    h("p", { class: "question reveal", style: delay(0) }, res.question),
    res.crisis ? supportPanel(res.support) : null,
    res.low_confidence ? h("p", { class: "notice reveal", style: delay(0.2) },
      "I couldn't find a verse that speaks directly to this. Here is one that may still help; you can also try describing what you are feeling.") : null,
    scripture(v, base),
    bridge(base + 1.6),
    guidanceBlock(v, base + 2.9),
    res.related.length ? h("section", { class: "related reveal", style: delay(base + 5) },
      h("h2", {}, "Also speaks to this"),
      res.related.map((r) => h("a", { href: `#/verse/${r.ref}` }, h("span", { class: "r" }, r.ref), r.translation))) : null,
    h("div", { class: "again reveal", style: delay(base + 5.3) }, h("a", { class: "btn quiet", href: "#/" }, "Ask another question")),
  ));
  document.title = `Bhagavad Gita ${v.ref} · Gita Guidance`;
}

async function viewVerse(ref) {
  let v;
  try { v = await api(`/api/verse/${encodeURIComponent(ref)}`); }
  catch { main.replaceChildren(errorView(`There is no verse ${ref}.`)); return; }
  document.title = `Bhagavad Gita ${v.ref} · Gita Guidance`;
  const [c, n] = v.ref.split(".").map(Number);
  main.replaceChildren(h("div", { class: "fade" },
    scripture(v, 0),
    bridge(0.8, v.guidance ? "guidance" : "about this verse"),
    guidanceBlock(v, 1.6),
    h("nav", { class: "pager", "aria-label": "Verse navigation" },
      h("a", { href: `#/verse/${c}.${n - 1}`, hidden: n <= 1 }, `← ${c}.${n - 1}`),
      h("a", { href: `#/chapter/${c}` }, `Chapter ${c}`),
      h("a", { href: `#/verse/${c}.${n + 1}`, "data-next": "" }, `${c}.${n + 1} →`)),
  ));
}

async function viewChapters() {
  document.title = "Browse · Gita Guidance";
  const list = await api("/api/chapters");
  main.replaceChildren(h("div", { class: "fade" },
    h("h1", { class: "page-title" }, "The Bhagavad Gita"),
    h("p", { class: "page-sub" }, "Eighteen chapters, seven hundred verses"),
    h("ul", { class: "chapters" }, list.map((c) => h("li", {},
      h("a", { href: `#/chapter/${c.number}` },
        h("span", { class: "n" }, c.number),
        h("span", { class: "nm" }, c.name_translit, h("small", {}, c.name_en)),
        h("span", { class: "c" }, `${c.verses_count} verses`)))))));
}

async function viewChapter(n) {
  let c;
  try { c = await api(`/api/chapters/${n}`); }
  catch { main.replaceChildren(errorView(`There is no chapter ${n}.`)); return; }
  document.title = `Chapter ${c.number} · Gita Guidance`;
  main.replaceChildren(h("div", { class: "fade" },
    h("h1", { class: "page-title" }, `${c.number}. ${c.name_translit}`),
    h("p", { class: "page-sub" }, c.name_en),
    c.summary_en ? h("p", { class: "summary" }, c.summary_en) : null,
    h("ul", { class: "verses" }, c.verses.map((v) => h("li", {},
      h("a", { href: `#/verse/${v.ref}` }, h("span", { class: "r" }, v.ref), v.translation)))),
    h("nav", { class: "pager" },
      c.number > 1 ? h("a", { href: `#/chapter/${c.number - 1}` }, `← Chapter ${c.number - 1}`) : h("span"),
      c.number < 18 ? h("a", { href: `#/chapter/${c.number + 1}` }, `Chapter ${c.number + 1} →`) : h("span")),
  ));
}

function viewAbout() {
  document.title = "About · Gita Guidance";
  main.replaceChildren(h("div", { class: "prose fade" },
    h("h1", { class: "page-title" }, "About"),
    h("p", {}, "Gita Guidance listens to what you are going through and finds the verse of the Bhagavad Gita that speaks to it. It then tells you the moment in the Gita that mirrors your situation, what Krishna advised Arjuna, what that means for you, and a few things you can do."),
    h("h2", {}, "Private by design"),
    h("p", {}, "Everything runs on this computer. Your questions are never sent anywhere, and nothing you type is stored."),
    h("h2", {}, "The verses"),
    h("p", {}, "The Sanskrit text, transliteration and recitations come from the open gita/gita dataset. The English translations and the guidance were written for this project to be neutral, not following any single school, and were checked against seven published translations."),
    h("h2", {}, "A gentle note"),
    h("p", {}, "These are reflections drawn from scripture, not professional advice. If you are in crisis or thinking of harming yourself, please contact a helpline or someone you trust. In India you can call Tele-MANAS on 14416, free, at any hour."),
    h("p", {}, h("a", { href: "#/" }, "← Back to asking")),
  ));
}

function errorView(msg) {
  return h("div", { class: "breath fade" }, h("p", {}, msg), h("p", {}, h("a", { href: "#/" }, "Return home")));
}

/* ---------------- router ---------------- */
async function route() {
  const hash = location.hash.slice(1) || "/";
  const [path, qs] = hash.split("?");
  const params = new URLSearchParams(qs || "");
  if (audio) audio.pause();
  window.scrollTo({ top: 0 });
  try {
    if (path === "/" || path === "") await viewHome();
    else if (path === "/ask") await viewAsk(params.get("q"));
    else if (path.startsWith("/verse/")) await viewVerse(decodeURIComponent(path.slice(7)));
    else if (path === "/chapters") await viewChapters();
    else if (path.startsWith("/chapter/")) await viewChapter(Number(path.slice(9)));
    else if (path === "/about") viewAbout();
    else main.replaceChildren(errorView("This page doesn't exist."));
  } catch {
    main.replaceChildren(errorView("Couldn't reach the Gita Guidance server. Is it running?"));
  }
  if (path !== "/") main.focus({ preventScroll: true });
}

initSettings();
window.addEventListener("hashchange", route);
route();
