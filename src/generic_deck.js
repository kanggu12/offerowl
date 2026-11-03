// 일반 경로 포트폴리오(16:9 덱): 프로필 한 파일로 표지, 경력 개요, 프로젝트 장, 기술 장, 끝 장을 만든다.
// 기본 덱(build_portfolio.js)은 장마다 손으로 그린 그림이라 그대로 두고, 다른 사람은 이 길로 간다. 같은 테마(portfolio/theme.css)와
// 장 꼴(Deck, h)을 쓰고, 그림은 데이터로 그리는 틀 넷(경력 시간축, 흐름도, 전후 비교 막대, 계층도)으로 그린다.
// 이름이 build_ 로 시작하지 않는 것은 일부러다(build_*.js는 문서 스크립트라 파이프라인이 끝난 판 스모크로 인자 없이 돌린다).
//   node src/generic_deck.js <프로필.json> [설정.json]   → output/<out>.html (PDF는 resume.py가 chromium으로 찍는다)
//   프로젝트 칸(docs/profile.schema.md 일반 경로 칸): points[](장 왼쪽 불릿), figure({type: "flow", steps[]} | {type: "compare", unit,
//   rows: [[이름, 전, 후]]} | {type: "layers", rows: [[계층, 내용]]}). 그림이 없는 과제는 둘째 장(경력 한눈에)의 회사 카드에 나온다
const fs = require("fs");     // 파일
const path = require("path"); // 경로
const { Deck, h } = require("./portfolio/deck"); // 기본 덱과 같은 장 꼴

// 그림 글자 폭 어림(Pretendard 13px 기준). 한글은 글자 크기만큼, 나머지는 절반 남짓
const textW = (s, size) => [...String(s)].reduce((w, c) => w + (/[ㄱ-힣]/.test(c) ? 1 : 0.56) * size, 0);
const esc = h.esc; // HTML, SVG 글 이스케이프
const CUT = []; // 그림 틀에 들지 않아 잘라 낸 글(말없이 버리지 않게 <out>_deck.cut.json으로 남기고 일반 검사가 알린다)
// 색은 테마 CSS 변수로 칠한다(색 묶음 파일을 주면 그림도 따라 바뀐다)
const svg = (w, ht, body) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${ht}" width="${w}" height="${ht}" font-family="Pretendard">${body}</svg>`;
const rect = (x, y, w, ht, fill, r = 6, extra = "") => `<rect x="${x}" y="${y}" width="${w}" height="${ht}" rx="${r}" style="fill:${fill}" ${extra}/>`;
const text = (x, y, s, o = {}) => `<text x="${x}" y="${y}" font-size="${o.size || 13}" ${o.bold ? 'font-weight="700"' : ""} text-anchor="${o.anchor || "start"}" ` +
  `dominant-baseline="middle" style="fill:${o.fill || "var(--ink)"}">${esc(s)}</text>`;

// 글을 폭에 맞춰 줄로 나눈다(그림 상자 안 글)
function wrap(s, width, size) {
  const words = String(s).split(/\s+/), lines = [];
  let cur = "";
  for (const w of words) {
    const next = cur ? cur + " " + w : w;
    if (textW(next, size) > width && cur) { lines.push(cur); cur = w; } else cur = next;
  }
  if (cur) lines.push(cur);
  return lines;
}

// 경력 시간축: 해마다 눈금, 회사마다 막대(최근이 위), 학력은 아래 옅은 막대
function timeline(roles, edu, W = 1200) {
  // 연월 읽기: '2022.03', '2022-03', '2022/3', '2022년 3월', '2022'. 못 읽으면 NaN(그 막대는 그리지 않는다. 좌표가 NaN인 상자가 아홉 곳 생겼다)
  const ym = s => { const m = String(s).match(/((?:19|20)\d{2})(?:\s*[.\-/년]\s*(\d{1,2}))?/); return m ? +m[1] + ((+m[2] || 1) - 1) / 12 : NaN; };
  const now = new Date().getFullYear() + new Date().getMonth() / 12;
  // 끝: null이면 재직 중(오늘까지), 빈 글이면 모름(시작 해의 끝까지만 짧게). 이력서 표기('2019.07 ~ ')와 어긋나 재직 중처럼 보였다
  // 끝: null이면 재직 중(오늘까지), 빈 글이거나 칸이 없으면 모름(시작 해의 끝까지만 짧게). 이력서 표기와 같은 뜻
  const endOf = (s, e) => e === null ? now : (e ? ym(e) : Math.min(now, ym(s) + 1));
  const items = [...roles.filter(r => r.start).map(r => ({ a: ym(r.start), b: endOf(r.start, r.end), name: r.org, sub: r.title || "", fill: "var(--navy)", on: "#fff" })),
                 ...edu.filter(e => e.start).map(e => ({ a: ym(e.start), b: endOf(e.start, e.end), name: e.school, sub: e.degree || "", fill: "var(--b4)", on: "var(--navy)" }))]
    .filter(it => Number.isFinite(it.a) && Number.isFinite(it.b));
  if (!items.length) return "";
  const y0 = Math.floor(Math.min(...items.map(i => i.a))), y1 = Math.ceil(Math.max(...items.map(i => i.b)));
  const L = 20, R = W - 20, X = t => L + (R - L) * (t - y0) / Math.max(1, y1 - y0);
  // 전체 높이는 MAXH를 넘지 않는다. 줄이 많으면 줄 높이를 줄인다(경력 4곳과 학력 1곳에서 표지가 바닥글을 침범했다)
  // 글자는 10px 아래로 내리지 않는다(덱 검사 '작은 글자'). 줄이 아주 많으면 높이 상한보다 글자 하한이 먼저다
  const MAXH = 200, top = 26, rowH = Math.max(18, Math.min(34, (MAXH - top - 6) / items.length - 6)), Ht = top + items.length * (rowH + 6) + 6;
  const fs = Math.max(10, Math.min(13, rowH * 0.55));
  let out = "";
  for (let y = y0; y <= y1; y++) out += `<line x1="${X(y)}" y1="${top - 6}" x2="${X(y)}" y2="${Ht}" style="stroke:var(--line)"/>` + text(X(y), 10, y, { size: 11, anchor: "middle", fill: "var(--grey)" });
  items.forEach((it, i) => {
    const y = top + i * (rowH + 6), x = X(it.a), w = Math.max(6, X(it.b) - x);
    out += rect(x, y, w, rowH, it.fill, 5);
    const label = it.name + (it.sub ? "  " + it.sub : "");
    // 막대 안에 들어가면 안에, 아니면 막대 오른쪽에(오른쪽 끝을 넘으면 왼쪽에)
    if (textW(label, fs) + 16 < w) out += text(x + 8, y + rowH / 2, label, { bold: true, fill: it.on, size: fs });
    else if (x + w + 8 + textW(label, fs) < W) out += text(x + w + 8, y + rowH / 2, label, { bold: true, fill: "var(--navy)", size: fs });
    else out += text(x - 8, y + rowH / 2, label, { bold: true, fill: "var(--navy)", anchor: "end", size: fs });
  });
  return svg(W, Ht, out);
}

// 그림 틀(split-46 오른쪽 칸)의 크기. 그림은 이 비율로 그려 틀을 채운다(작은 그림이 틀 가운데 떠 있지 않게)
const FW = 700, FH = 440;

// 흐름도: 단계 상자를 화살표로 잇는다(세로로 쌓아 틀 높이를 채운다)
function flow(steps, W = FW, Ht = FH) {
  const n = steps.length, gap = 24, boxH = (Ht - gap * (n - 1)) / n;
  let out = `<defs><marker id="ar" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--blue)"/></marker></defs>`;
  steps.forEach((s, i) => {
    const y = i * (boxH + gap), [head, body] = Array.isArray(s) ? s : [s, ""], last = i === n - 1;
    out += rect(0, y, W, boxH, last ? "var(--navy)" : "var(--band)", 8);
    out += rect(0, y, 40, boxH, last ? "var(--deep)" : "var(--b4)", 8) + text(20, y + boxH / 2, i + 1, { bold: true, size: 15, anchor: "middle", fill: last ? "#fff" : "var(--navy)" });
    // 글자 크기는 상자 높이에 맞춘다. 머리 한 줄과 본문이 상자 안에 들어갈 때까지 줄이고(하한 10), 그래도 넘치면 본문 줄을 자른다
    let hs = Math.min(15, boxH * 0.3), bs = Math.min(13, boxH * 0.26), lines = [];
    for (; ; hs *= 0.92, bs *= 0.92) {
      lines = body ? wrap(body, W - 80, bs) : [];
      if (hs + 6 + lines.length * bs * 1.35 <= boxH - 8 || bs <= 10) break;
    }
    const room = Math.max(0, Math.floor((boxH - 8 - hs - 6) / (bs * 1.35)));
    if (lines.length > room) { CUT.push(`흐름도 '${head}' 의 설명 ${lines.length - room}줄이 상자에 들지 않아 빠졌다. 단계를 줄이거나 설명을 짧게`); lines = lines.slice(0, room); }
    const block = hs + (lines.length ? 6 + lines.length * bs * 1.35 : 0), y0 = y + (boxH - block) / 2 + hs / 2;
    const hfit = Math.min(hs, (W - 80) / Math.max(1, textW(head, 1)));  // 단계 이름이 상자 폭보다 길면(영문) 줄인다
    out += text(56, y0, head, { bold: true, size: hfit, fill: last ? "#fff" : "var(--navy)" });
    lines.forEach((ln, k) => { out += text(56, y0 + hs / 2 + 6 + bs * 0.7 + k * bs * 1.35, ln, { size: bs, fill: last ? "#fff" : "var(--ink)" }); });
    // 화살 끝(refX=10)이 다음 상자 윗변에 닿게 그린다(덱 검사의 '화살표 못 닿음')
    if (!last) out += `<line x1="${W / 2}" y1="${y + boxH}" x2="${W / 2}" y2="${y + boxH + gap}" style="stroke:var(--blue)" stroke-width="2" marker-end="url(#ar)"/>`;
  });
  return svg(W, Ht, out);
}

// 전후 비교 막대: 지표마다 전(옅게)과 후(진하게) 두 막대, 끝에 값. 지표 수에 맞춰 막대 굵기를 정해 틀 높이를 채운다
function compare(fig, W = FW, Ht = FH) {
  const rows = fig.rows, unit = fig.unit || "", max = Math.max(...rows.flatMap(r => [r[1], r[2]])) || 1;
  // 지표 이름 칸은 폭의 35%까지. 넘는 이름은 글자를 줄인다(영문 이름이 길면 막대 칸이 없어졌다)
  const lab = Math.min(W * 0.35, Math.max(...rows.map(r => textW(r[0], 15))) + 18), barW = W - lab - 80;
  const labSize = n => Math.min(15, (lab - 18) / Math.max(1, textW(n, 1)));
  const rowH = (Ht - 40) / rows.length, bar = Math.min(44, rowH * 0.32);
  let out = rect(lab, 2, 14, 14, "var(--b3)", 3) + text(lab + 20, 9, fig.beforeLabel || "전", { size: 13, fill: "var(--grey)" }) +
            rect(lab + 110, 2, 14, 14, "var(--navy)", 3) + text(lab + 130, 9, fig.afterLabel || "후", { size: 13, fill: "var(--grey)" });
  out += `<line x1="${lab}" y1="30" x2="${lab}" y2="${Ht}" style="stroke:var(--line)"/>`;
  rows.forEach(([name, a, b], i) => {
    const y = 40 + i * rowH + (rowH - (bar * 2 + 8)) / 2;
    out += text(0, y + bar + 4, name, { bold: true, size: labSize(name), fill: "var(--navy)" });
    out += rect(lab, y, barW * a / max, bar, "var(--b3)", 4) + text(lab + barW * a / max + 8, y + bar / 2, a + unit, { size: 14, fill: "var(--grey)" });
    out += rect(lab, y + bar + 8, barW * b / max, bar, "var(--navy)", 4) + text(lab + barW * b / max + 8, y + bar * 1.5 + 8, b + unit, { size: 14, bold: true, fill: "var(--navy)" });
  });
  return svg(W, Ht, out);
}

// 계층도: 위에서 아래로 계층 띠, 왼쪽은 계층 이름(진한 칸), 오른쪽은 내용. 계층 수에 맞춰 틀 높이를 채운다
function layers(rows, W = FW, Ht = FH) {
  const gap = 10, rowH = (Ht - gap * (rows.length - 1)) / rows.length, lw = 190;
  let out = "";
  rows.forEach(([name, body], i) => {
    // 아래로 갈수록 옅어진다. 흰 글자가 읽히는 세 단계(짙은 남색, 남색, 강조색)까지만 쓰고 그 아래는 옅은 바탕에 남색 글자
    // (넷째 층부터 흰 글자 대비가 3 아래로 떨어졌다)
    const dark = i < 3, shade = ["var(--deep)", "var(--navy)", "var(--blue)"][i] || "var(--b4)", y = i * (rowH + gap);
    const fsz = Math.min(15, rowH * 0.36);
    // 이름이 칸보다 길면(영문) 글자를 줄이고, 10px로도 넘치면 두 줄로 나눈다(글자 여백 부족, 2026-10-30)
    const fitN = Math.min(fsz, (lw - 28) / Math.max(1, textW(name, 1)));
    const nameLines = fitN >= 10 ? [name] : wrap(name, lw - 28, 10).slice(0, 2);
    const nsz = fitN >= 10 ? fitN : 10;
    out += rect(0, y, lw, rowH, shade, 8);
    nameLines.forEach((ln, k) => { out += text(16, y + rowH / 2 + (k - (nameLines.length - 1) / 2) * nsz * 1.25, ln, { bold: true, size: nsz, fill: dark ? "#fff" : "var(--navy)" }); });
    out += rect(lw + 8, y, W - lw - 8, rowH, "var(--band)", 8);
    const bsz = Math.min(14, rowH * 0.3), room = Math.max(1, Math.floor((rowH - 6) / (bsz * 1.35)));
    const all = wrap(body || "", W - lw - 40, bsz), lines = all.slice(0, Math.min(3, room));
    if (all.length > lines.length) CUT.push(`계층도 '${name}' 의 내용 ${all.length - lines.length}줄이 칸에 들지 않아 빠졌다. 계층을 줄이거나 내용을 짧게`);
    lines.forEach((ln, k) => { out += text(lw + 24, y + rowH / 2 + (k - (lines.length - 1) / 2) * bsz * 1.35, ln, { size: bsz }); });
  });
  return svg(W, Ht, out);
}

const FIG = { flow: f => flow(f.steps), compare, layers: f => layers(f.rows) }; // 그림 종류
// 리드 문단. 기본 덱은 리드를 한 줄로 쓰는 규칙(덱 측정의 p.lede 한 줄 검사)이 있지만, 남의 글(특히 영문)은 두 줄이 되기 쉬워
// 같은 모양(.lede)의 div로 그린다. 그 검사는 p.lede 에만 걸린다
const lede = t => `<div class="lede">${h.rich(t)}</div>`;

// 그림 데이터 검사. 빈 목록, 숫자가 아닌 값, 음수, 빈 칸은 그림을 깨뜨렸다(-Infinity 좌표, 'undefined' 글자). 어느 과제의 무엇인지 적어 멈춘다
function checkFigure(p) {
  const f = p.figure, where = `과제 '${p.title}' 의 그림`;
  const list = f.type === "flow" ? f.steps : f.rows;
  if (!Array.isArray(list) || !list.length) throw new Error(`${where}: ${f.type === "flow" ? "steps" : "rows"} 가 비었다`);
  if (list.length > 8) throw new Error(`${where}: 항목은 여덟까지(${list.length})`);
  for (const r of list) {
    if (f.type === "flow" && !(typeof r === "string" ? r : Array.isArray(r) && r[0])) throw new Error(`${where}: 단계 이름이 비었다`);
    if (f.type === "layers" && !(Array.isArray(r) && r[0])) throw new Error(`${where}: 계층 이름이 비었다`);
    if (f.type === "compare" && !(Array.isArray(r) && r[0] && [r[1], r[2]].every(v => typeof v === "number" && v >= 0 && isFinite(v))))
      throw new Error(`${where}: 비교 행은 [이름, 전, 후]이고 값은 0 이상의 수`);
  }
}

// 언어별 칸({ko, en})이면 그 언어 것, 그 언어가 없으면 멈춘다(영문판에서 국문만 있는 칸이 말없이 빠졌다). 아니면 그대로
function pickLang(v, lang, where) {
  if (v && !Array.isArray(v) && typeof v === "object" && ("ko" in v || "en" in v)) {
    if (!(lang in v)) throw new Error(`${where} 에 ${lang} 글이 없다(python3 src/resume.py draft translate로 만들거나 직접 적는다)`);
    return v[lang] || [];
  }
  return v || [];
}

// 표지 아래 카드 셋: [제목, 글]
function coverCards(S, roles, lang) {
  const hl = pickLang(S.highlights, lang, "summary.highlights");
  if (hl.length) return hl.slice(0, 3).map(c => {
    const rows = c.rows || [], last = rows[rows.length - 1] || ["", ""];   // 마지막 줄(결과)
    return [c.title, [c.where, last[1]].filter(Boolean).join(". ")];
  });
  return roles.slice(0, 3).filter(r => (r.projects || []).length).map(r => [r.projects[0].title, r.org + ". " + (r.projects[0].summary || "")]);
}

function build(profilePath, cfg = {}) {
  const prof = JSON.parse(fs.readFileSync(profilePath, "utf-8"));
  if (prof.schema !== "resume-profile/0.1") throw new Error("모르는 프로필 스키마: " + prof.schema);
  const P = prof.person || {}, S = prof.summary || {}, lang = cfg.lang || "ko";
  for (const k of ["name", "email"]) if (!P[k]) throw new Error("person." + k + " 가 없다");
  const L = lang === "en" ? { ov: "Career at a glance", sk: "Skills", pj: "Projects", ph: "Phone", em: "Email", now: "Present", end: "END OF DOCUMENT" }
                          : { ov: "경력 한눈에", sk: "보유기술", pj: "프로젝트", ph: "연락처", em: "이메일", now: "재직 중", end: "END OF DOCUMENT" };
  // 이름: 영문판은 영문 이름이 앞(기본 덱과 같은 순서), 국문판은 국문 이름이 앞
  const [N1, N2] = lang === "en" && P.name_en ? [P.name_en, P.name] : [P.name, P.name_en || ""];
  const deck = new Deck({ title: P.name + " Portfolio", footer: N1 + "  " + (lang === "en" ? "Portfolio" : "포트폴리오"),
    theme: cfg.theme, lang,
    // 남의 글은 미리 다듬을 수 없어 브라우저가 줄 끝을 고르게 나누게 한다(끝줄에 한두 글자만 남는 외톨이 줄, 덱 검사). 기본 덱은 그대로
    css: "p, li, .lede, .card p { text-wrap: pretty; }" });  // 설정의 색 묶음과 언어(이력서와 같은 색, 영문판은 영문 CSS와 html lang)
  const eyebrow = (html, label) => html.replace("<!--EYEBROW-->", `<div class="eyebrow"><span>${esc(label)}</span></div>`); // 머리 위 작은 이름표
  const period = (a, b) => !a ? "" : a + " ~ " + (b === null ? L.now : (b || ""));  // 끝: null이면 재직 중, 비었거나 없으면 모름
  // 과제 순서: 설정의 projectOrder에 적은 과제를 그 순서로 앞에(이력서와 같다)
  const order = cfg.projectOrder || [];
  const ordered = ps => [...(ps || [])].map((p, i) => [p, i]).sort((x, y) => {
    const a = order.indexOf(x[0].id), b = order.indexOf(y[0].id);
    return (a < 0 ? 1e9 : a) - (b < 0 ? 1e9 : b) || x[1] - y[1];
  }).map(x => x[0]);
  const roles = (prof.roles || []).map((r, i) => [r, i]).sort((x, y) => (y[0].start || "").localeCompare(x[0].start || "") || x[1] - y[1]).map(x => x[0]);

  // 표지: 이름 판(남색)과 연락처 판, 머리 문장, 소개, 경력 시간축
  const contacts = [[L.ph, P.phone], [L.em, P.email, "mailto:" + P.email], ...(P.links || [])].filter(c => c[1]);
  deck.add({ cls: "cover", kind: "front" },
    `<div class="top"><div class="name"><div class="kind">PORTFOLIO</div><h1>${esc(N1)}${N2 ? `<small>${esc(N2)}</small>` : ""}</h1>` +
    `<div class="tag">${esc(P.tagline || "")}</div></div>` +
    `<div class="contact">${contacts.map(([k, v, l]) => `<div><b>${esc(k)}</b>${l ? `<a href="${esc(l)}">${esc(v)}</a>` : `<span>${esc(v)}</span>`}</div>`).join("")}</div></div>` +
    `<div class="rest">${S.headline ? `<p class="headline">${h.rich(S.headline)}</p>` : ""}` +
    ((t => t && !Array.isArray(t) ? lede(t) : "")(typeof S.intro === "string" ? S.intro : pickLang(S.intro, lang, "summary.intro"))) +
    // 시작 날짜를 아는 경력과 학력이 없으면 시간축은 빈 글이라 넣지 않는다(빈 글을 그림 경로로 읽어 죽었다)
    ((tl => tl ? h.fig(tl, { bare: true, natural: true }) : "")(timeline(roles, prof.education || []))) +
    // 표지 아래 칸: 프로필의 대표 프로젝트(summary.highlights, 이력서 개요와 같은 카드)가 있으면 그 제목, 자리, 결과 줄. 없으면 최근 회사 셋의 첫 과제.
    // 좁은 표지 카드에서는 노란 강조가 두 줄로 꺾여(덱 검사) 강조 표시를 뗀 글로 둔다. 강조는 프로젝트 장의 리드에 남는다
    h.grid("cols-3", "flex:none", ...coverCards(S, roles, lang).map(([t, b]) =>
      `<div class="card dom"><div><h3>${h.rich(t)}</h3><p>${h.rich(b.replace(/==/g, ""))}</p></div></div>`)) + `</div>`);

  // 둘째 장: 회사마다 과제 목록(그림 장이 없는 과제도 여기 모두 나온다)과 보유기술 표(JD 앞 층 분류를 앞에)
  const sk = prof.skills || [], focus = cfg.skillsFocus || [];
  const skillRows = [...focus.map(f => sk.find(x => x.category === f)).filter(Boolean), ...sk.filter(x => !focus.includes(x.category))];
  deck.add({ part: L.ov },
    eyebrow(h.sec(L.ov, "OVERVIEW"), "OVERVIEW"),
    h.grid("split-64", "",
      `<div class="stack" style="justify-content:flex-start">${roles.map(r => h.card(`${r.org}  ${period(r.start, r.end)}`,
        // 좁은 카드라 노란 강조는 떼어 둔다(영문에서 강조가 두 줄로 꺾였다). 강조는 과제 장의 리드에 남는다
        ordered(r.projects).map(p => `**${p.title}** ${(p.summary || "").replace(/==/g, "")}`))).join("")}</div>`,
      sk.length ? `<div class="stack"><div class="card"><h3><span>${esc(L.sk)}</span></h3>` +
        h.table([lang === "en" ? "Category" : "분류", lang === "en" ? "Skills" : "기술"], skillRows.map(x => [x.category, x.items.join(", ")]), { key: true }) + `</div></div>` : ""));

  // 프로젝트 장: 그림이 있는 과제마다 한 장(왼쪽 한 일 불릿, 오른쪽 그림)
  for (const r of roles) {
    const band = `<div class="band"><span class="name">${esc(r.org)}</span><span class="title">${esc(r.title || "")}</span>` +
      `<span class="place">${esc(r.place || "")}</span><span class="period">${esc(period(r.start, r.end))}</span></div>`;
    for (const p of ordered(r.projects).filter(p => p.figure && FIG[p.figure.type]))
      checkFigure(p), deck.add({ company: r.org, part: r.org },
        eyebrow(h.sec(p.title + (p.period ? "  " + p.period : ""), "PROJECT"), r.org), band,
        p.summary ? lede(p.summary) : "",
        h.grid("split-46", "", h.card(lang === "en" ? "What I did" : "한 일", p.points && p.points.length ? p.points : [p.summary || ""]),
          h.fig(FIG[p.figure.type](p.figure), { cap: p.figure.caption || "" })));
  }

  // 끝 장: 이름과 연락처
  deck.add({ kind: "end", cls: "eod" },
    `<div class="end"><div class="top"><span>${L.end}</span><span class="r">PORTFOLIO</span></div>` +
    `<div class="mid"><h1>${esc(N1)}${N2 ? `<small>${esc(N2)}</small>` : ""}</h1><div class="tag">${esc(P.tagline || "")}</div>` +
    (S.headline ? `<div class="lead">${h.rich(S.headline)}</div>` : "") + `</div>` +
    `<div class="bot">${contacts.map(([k, v, l]) => `<div class="cc" style="grid-template-columns:auto 1fr"><b>${esc(k)}</b>${l ? `<a href="${esc(l)}">${esc(v)}</a>` : `<span class="v">${esc(v)}</span>`}</div>`).join("")}</div></div>`);

  const out = cfg.out || path.basename(profilePath, ".json");
  const n = deck.render(path.join(__dirname, "..", "output", out + "_deck.html"));
  fs.writeFileSync(path.join(__dirname, "..", "output", out + "_deck.cut.json"), JSON.stringify(CUT, null, 1));
  console.log("slides", n);
  return n;
}

module.exports = { build, timeline, flow, compare, layers };
if (require.main === module) {
  const [prof, cfgPath] = process.argv.slice(2);
  if (!prof) { console.error("쓰는 법: node src/generic_deck.js <프로필.json> [설정.json]"); process.exit(1); }
  build(prof, cfgPath ? JSON.parse(fs.readFileSync(cfgPath, "utf-8")) : {});
}
