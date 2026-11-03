// 이름이 build_ 로 시작하지 않는 것은 일부러다. build_*.js는 문서 스크립트라 파이프라인이 끝난 판 스모크로 인자 없이 돌린다
// 일반 경로: 프로필 한 파일(docs/profile.schema.md의 '일반 경로 칸')만으로 경력기술서형 이력서를 만든다.
// 기본 판(build_base_form.js)은 손으로 다듬은 문장과 그림이 많아 그대로 두고, 다른 사람은 이 길로 간다. 조판 함수(layout.js)와 색 묶음,
// JD 두 층(skillsFocus)은 같은 것을 쓴다.
//   node src/generic_form.js <프로필.json> [설정.json]
//   설정 칸: out(산출물 이름), lang("ko"|"en", 절 이름 언어), theme(색 묶음 이름, 기본 navy), skillsFocus(앞 층 분류 목록),
//   competencyWeak(뒤로 보낼 역량, 글씨는 같다), projectOrder(과제 id 순서), motivation(공고별 지원 동기), photo
//   절 순서는 기본 판과 같다: 머리글, 요약, 개요(시간축, 카드, 대표 프로젝트), 경력요약, 학력, 핵심역량, 보유기술, 상세경력, 목록 절, 자기소개, 지원 동기
const fs = require("fs");     // 파일 읽기
const path = require("path"); // 경로
const L = require("./layout"); // 조판 함수

// 절 이름(국문, 영문). 오른쪽 흐린 영문 절 이름은 두 언어 모두 영문
const LABEL = {
  ko: { career: "경력요약", skills: "보유기술", detail: "상세경력", edu: "학력사항", cat: "분류", tech: "기술",
        org: "회사", period: "기간", role: "직무", school: "학교", major: "전공", degree: "학위", now: "재직 중", footer: "경력기술서",
        overview: "개요", highlights: "대표 프로젝트", comp: "핵심역량", about: "자기소개", motivation: "지원 동기" },
  en: { career: "Career Summary", skills: "Technical Skills", detail: "Professional Experience", edu: "Education", cat: "Category", tech: "Skills",
        org: "Company", period: "Period", role: "Role", school: "School", major: "Major", degree: "Degree", now: "Present", footer: "Resume",
        overview: "Overview", highlights: "Key projects", comp: "Core Competencies", about: "About Me", motivation: "Why This Role" },
};

function build(profilePath, cfg = {}) {
  const prof = JSON.parse(fs.readFileSync(profilePath, "utf-8"));          // 프로필
  if (prof.schema !== "resume-profile/0.1") throw new Error("모르는 프로필 스키마: " + prof.schema);
  const lang = cfg.lang || "ko", T = LABEL[lang];                          // 절 이름 언어
  if (!T) throw new Error("lang은 ko 또는 en");
  const P = prof.person || {};
  for (const k of ["name", "email"]) if (!P[k]) throw new Error("person." + k + " 가 없다");
  const W = L.CONTENT_W, ch = [];                                          // 본문 폭, 문단 목록
  L.setFont("Pretendard");                                                 // 기본 판과 같은 글꼴
  L.setTheme(cfg.theme || "navy");                                         // 색 묶음(RESUME_THEME, RESUME_THEME_FILE이 우선)
  L.setLangKo(lang === "ko");
  L.setFooterLabel((lang === "en" && P.name_en ? P.name_en : P.name) + "  " + T.footer);
  // 기간 표기. 끝이 null이면 재직 중(학력은 재학 중), 빈 글이거나 칸이 없으면 모름(시작만), 시작도 없으면 빈 칸.
  // 칸이 없는 것을 재직 중으로 읽어 끝을 빠뜨린 학력이 '재직 중' 으로 나왔다
  const period = (a, b, now = T.now) => !a ? "" : a + " ~ " + (b === null ? now : (b || ""));

  // 머리글: 이름, 영문 이름, 한 줄 정체성, 연락처 줄
  const contacts = [];
  if (P.phone) contacts.push([lang === "ko" ? "연락처" : "Phone", P.phone]);
  contacts.push([lang === "ko" ? "이메일" : "Email", P.email, "mailto:" + P.email]);
  for (const l of P.links || []) contacts.push(l);                         // [이름, 보이는 글, 주소]
  // 이름: 영문판은 영문 이름이 앞(내 영문 이력서와 같은 순서), 국문판은 국문 이름이 앞
  const [N1, N2] = lang === "en" && P.name_en ? [P.name_en, P.name] : [P.name, P.name_en || ""];
  ch.push(...[].concat(L.fheader(N1, N2, P.tagline || "", contacts, cfg.photo || null)));
  const S = prof.summary || {};
  if (S.headline) ch.push(L.p(S.headline, { size: 24, bold: true, color: L.INK, before: 160, after: 60 }));
  // 언어별 칸: { ko: ..., en: ... } 이면 그 언어 것을, 아니면 그대로(한 언어만 쓰는 프로필). 그 언어가 없으면 멈춘다
  // (영문판에서 국문만 있는 칸이 말없이 빠져 여섯 절이 사라졌는데 검사는 통과했다)
  const pick = (v, where) => {
    if (v && !Array.isArray(v) && typeof v === "object" && ("ko" in v || "en" in v)) {
      if (!(lang in v)) throw new Error(`${where} 에 ${lang} 글이 없다(python3 src/resume.py draft translate로 만들거나 직접 적는다)`);
      return v[lang] || [];
    }
    return v || [];
  };
  const intro = typeof S.intro === "string" ? S.intro : pick(S.intro, "summary.intro");  // 글 하나면 그대로, 언어별이면 그 언어
  if (intro && !Array.isArray(intro)) ch.push(L.prose(intro));
  const out = cfg.out || path.basename(profilePath, ".json");              // 산출물 이름(그림 파일 이름에도 쓴다)
  // 개요 그림은 generic_figs.py가 그려 둔다(resume.py build와 확인 화면이 조판 전에 부른다). 없으면 그 그림만 빠진다
  const fig = kind => path.join(__dirname, "..", "output", "_fig_generic", `${out}_${kind}${lang === "en" ? "_en" : ""}.png`);

  // 개요(기본 판과 같은 꼴): 경력 시간축 그림, 네 칸 카드(summary.cards: [[제목, 글], ...] 짝수 개), 대표 프로젝트 카드
  // (summary.highlights: [{ title, where, rows: [[칸 이름, 글], ...] }, ...] 둘에서 넷)
  const cards = pick(S.cards, "summary.cards"), hl = pick(S.highlights, "summary.highlights");
  hl.forEach((c, i) => {  // 대표 프로젝트 꼴(rows가 없으면 조판 안에서 알 수 없는 오류로 죽었다)
    if (!c || typeof c !== "object" || !c.title || !Array.isArray(c.rows) || !c.rows.every(r => Array.isArray(r) && r.length >= 2))
      throw new Error(`summary.highlights[${i}]는 { title, where, rows: [[칸 이름, 글], ...] } 꼴이어야 한다`);
  });
  if (fs.existsSync(fig("timeline")) || cards.length || hl.length) {
    ch.push(L.fsec(T.overview, null, "OVERVIEW"));
    if (fs.existsSync(fig("timeline"))) ch.push(L.fimage(fig("timeline"), { after: 20 }));
    if (cards.length) {
      if (cards.length % 2) throw new Error("summary.cards는 짝수 개(두 칸씩 한 줄)");
      ch.push(L.fcards(cards));
    }
    if (hl.length) {
      if (hl.length > 4) throw new Error("summary.highlights는 넷까지(한 줄에 나란히)");
      ch.push(L.tcap(T.highlights));
      ch.push(L.fhighlights(hl));
    }
  }

  // 경력요약 표: 회사, 기간, 직무
  // 과제 순서: 설정의 projectOrder(JD 분석 제안, 과제 id 목록)에 적은 과제를 그 순서로 앞에, 나머지는 적은 순서 그대로 뒤에
  const order = cfg.projectOrder || [];
  const ordered = ps => [...ps].map((p, i) => [p, i]).sort((x, y) => {
    const a = order.indexOf(x[0].id), b = order.indexOf(y[0].id);
    return (a < 0 ? 1e9 : a) - (b < 0 ? 1e9 : b) || x[1] - y[1];
  }).map(x => x[0]);
  // 최근 경력부터(시작 연월 내림차순, 시작을 모르면 뒤로). 같은 시작이면 적은 순서
  const roles = (prof.roles || []).map((r, i) => [r, i]).sort((x, y) => (y[0].start || "").localeCompare(x[0].start || "") || x[1] - y[1]).map(x => x[0]);
  // 경력이 없는 프로필(신입)은 경력요약과 상세경력 절을 두지 않는다(빈 표와 빈 절 제목이 남았다)
  if (roles.length) {
    ch.push(L.fsec(T.career, null, "CAREER SUMMARY"));
    ch.push(L.ftable([3200, 2600, W - 5800], roles.map(r => [r.org, period(r.start, r.end), r.title || ""]),
      { head: [T.org, T.period, T.role] }));
  }

  // 학력 표(기본 판처럼 경력요약 다음)
  if ((prof.education || []).length) {
    ch.push(L.fsec(T.edu, null, "EDUCATION"));
    ch.push(L.ftable([2600, 2800, 2800, W - 8200], prof.education.map(e => [period(e.start, e.end, lang === "en" ? "Present" : "재학 중"), e.school, e.major || "", e.degree || ""]),
      { head: [T.period, T.school, T.major, T.degree] }));
  }

  // 핵심역량(기본 판과 같은 꼴): 계층도 그림(summary.layers)과 역량 불릿(competencies: [[머리, 글], ...]).
  // 설정의 competencyWeak에 적은 역량은 뒤로(JD 두 층, 빼지 않고 흐리지도 않는다)
  const comps = pick(prof.competencies, "competencies"), weak = cfg.competencyWeak || [];
  // 없는 역량 이름은 조용히 무시되지 않게 멈춘다(보유기술 skillsFocus와 같이. 2026-10-30 국문 이름을 영문 프로필에 줘서 아무 일도 안 일어났다)
  const unknownWeak = weak.filter(w => !comps.some(c => c[0] === w));
  if (unknownWeak.length) throw new Error("competencyWeak에 프로필에 없는 역량: " + unknownWeak.join(", ") + " (번역한 프로필이면 그 프로필로 draft jd를 다시 돌린다)");
  if (fs.existsSync(fig("stack")) || comps.length) {
    ch.push(L.fsec(T.comp, null, "CORE COMPETENCIES"));
    if (fs.existsSync(fig("stack"))) ch.push(L.fimage(fig("stack"), { after: 80 }));
    [...comps.filter(c => !weak.includes(c[0])), ...comps.filter(c => weak.includes(c[0]))]
      .forEach(([h, b]) => ch.push(L.fbul(h, b, { after: 50, weak: weak.includes(h) })));
  }

  // 보유기술 표(JD 두 층은 설정의 skillsFocus)
  if ((prof.skills || []).length) {
    ch.push(L.fsec(T.skills, null, "TECHNICAL SKILLS"));
    const rows = prof.skills.map(s => [s.category, s.items.join(", ")]);
    ch.push(L.ftable([2000, W - 2000], L.focusRows(rows, cfg.skillsFocus), { key: true, split: true, head: [T.cat, T.tech] }));
  }

  // 상세경력: 회사 띠, 부서 줄, 과제 불릿('제목 (기간): 한 줄 요약', ==구절== 은 노란 강조)
  if (roles.length) ch.push(L.fsec(T.detail, null, "PROFESSIONAL EXPERIENCE"));
  for (const r of roles) {
    ch.push(L.fband(r.org, period(r.start, r.end), { boldRight: true, title: r.title, place: r.place }));
    if (r.dept || r.title) ch.push(L.fsub([r.dept, r.title].filter(Boolean).join(" / ")));
    for (const x of ordered(r.projects || []))
      ch.push(L.fbul(x.title + (x.period ? " (" + x.period + ")" : ""), x.summary || "", { after: 50 }));
  }

  // 나머지 절(자격증, 수상, 논문 등): 절 제목과 불릿
  for (const s of prof.sections || []) {
    if (!(s.items || []).length) continue;                                 // 항목 목록이 있는 절만(내 대장 절은 본문 글이라 일반 경로가 읽지 않는다)
    ch.push(L.fsec(s.title, null, (s.title_en || "").toUpperCase()));
    for (const it of s.items) ch.push(L.fbul("", it, { after: 40 }));
  }

  // 자기소개(기본 판과 같은 꼴): 단계 띠와 세로선 문단(about: [[제목, 문단 또는 문단 목록], ...])
  const about = pick(prof.about, "about");
  if (about.length) {
    ch.push(L.fsec(T.about, null, "ABOUT ME"));
    for (const [t, body] of about) {
      ch.push(L.fband(t, "", { before: 100, rail: true }));
      [].concat(body).forEach(b => ch.push(L.prose(b, { rail: true })));
    }
  }
  // 지원 동기: 설정의 motivation(공고마다 다르다)이 먼저, 없으면 프로필의 motivation
  // 문단 목록(배열)도 받는다(typeof []가 object 라 배열이 언어별 꼴로 읽혀 지원 동기가 말없이 빠졌다)
  const motive = cfg.motivation || (Array.isArray(prof.motivation) || typeof prof.motivation === "string" ? prof.motivation : pick(prof.motivation, "motivation"));
  if (motive) {
    ch.push(L.fsec(T.motivation, null, "MOTIVATION"));
    [].concat(motive).forEach(b => ch.push(L.prose(b)));
  }

  L.render(ch, path.join(__dirname, "..", "output", out + ".docx"));
}

module.exports = build;
if (require.main === module) {                                             // 명령줄
  const [prof, cfgPath] = process.argv.slice(2);
  if (!prof) { console.error("쓰는 법: node src/generic_form.js <프로필.json> [설정.json]"); process.exit(1); }
  build(prof, cfgPath ? JSON.parse(fs.readFileSync(cfgPath, "utf-8")) : {});
}
