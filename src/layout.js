// 두 이력서가 공유하는 조판 엔진. 내용은 build_*.js 에만 둔다.
// 예전에는 이 코드가 두 파일에 복사돼 있었고 한쪽만 고쳐 생긴 버그가 반복됐다
// (keepNext 누락, 날짜 불일치, li2 중복 정의, sec 여백 드리프트, 라벨 열 폭).
const fs = require("fs");
const { execFileSync } = require("child_process");
const {
  Document, Packer, Paragraph, TextRun: DocxTextRun, AlignmentType, BorderStyle,
  Table, TableRow, TableCell, WidthType, convertInchesToTwip, Footer, PageNumber,
  PositionalTab, PositionalTabAlignment, PositionalTabRelativeTo, PositionalTabLeader, TabStopType,
  ShadingType, VerticalAlign, ExternalHyperlink, ImageRun, HeightRule,
  HorizontalPositionRelativeFrom, VerticalPositionRelativeFrom, TextWrappingType,
} = require("docx");
// 첨부용 블라인드판(RESUME_BLIND=1). 가림 막대는 save.js가 docx를 쓸 때 칠한다. 여기서는 연락처 링크를 끊고 1쪽에 테이프를 붙인다
const BL = require("./blind");
const TextRun = DocxTextRun;

// 원래 쓰던 글꼴이다. 2026-09-04에 ATS 권장 목록을 근거로 Calibri로 바꿨다가
// 되돌렸다. 컨테이너에는 TeX Gyre Pagella가 있어 메트릭이 같게
// 렌더된다(fonts-texgyre). 한글은 NanumGothic.
const F = {
  ascii: "Palatino Linotype",
  hAnsi: "Palatino Linotype",
  cs: "Palatino Linotype",
  eastAsia: "NanumGothic",
};
const INK = "1F1F1F", BODY = "333333", MID = "2B2B2B", GREY = "6B6B6B", FAINT = "9A9A9A", LINE = "D8D8D8";

// 조판이 실제로 그린 라벨. check_render.py가 이 목록으로 줄바꿈을 잡는다.
// 검사기가 라벨 사본을 따로 들면 문구를 바꿀 때 조용히 낡으므로 여기서 내보낸다
const DRAWN_LABELS = [];
// 표 머리 행(첫 칸과 둘째 칸의 첫 낱말). 쪽을 넘긴 표는 머리 행이 다시 찍혀 verify.py의 문장 재사용 검사가 그 줄을 빼야 한다.
// 예전에는 verify.py가 머리 문자열을 따로 들고 있어 표 머리를 바꾸면 거기도 손으로 고쳐야 했다(2026-10-15 Area/Technologies를
// Category/Skills로 바꿀 때). 그린 머리를 <이름>.heads.json으로 내보내 검사가 그것을 읽는다
const TABLE_HEADS = [];
// 이름 붙여 내보낼 표(o.exportAs). 보유기술 표를 skill_coverage.py가 포트폴리오와 대조한다
const TABLES = {};
const TAB_LABELS = [];   // lab()이 탭 정지로 그린 라벨만
const JOB_TITLES = [];   // job()이 그린 직함. 검사기가 표기 일관성을 본다
const ABOUT_ITEMS = [];  // 자기소개 절의 소제목 덩어리(일하는 방식 상자, 단계 띠). 검사기가 개수를 본다(셋까지)
const HIGHLIGHTS = [];   // rich()가 노랗게 칠한 구절. check_lines.py가 렌더에서 한 줄에 있는지, 길이와 이름을 본다
const PARAS = [];        // rich()로 짠 문단(소개, 카드 칸, 역량, 항목, 자기소개, 지원 동기). check_lines.py가 끝줄에 한 낱말만 남았는지 본다
// 층별 글. 절 제목(fsec, tcap)을 경계로 rich() 문단과 항목, 카드, 띠 제목을 차례대로 적어 <이름>.layers.json으로 낸다.
// review_bundle.py가 검토 묶음의 층별 본문과 층 사이 겹치는 구절을 여기서 읽는다. 강조 표시(==)는 남긴다
const LAYERS = [];         // [절 이름, 글]. 글이 '# ' 로 시작하면 제목 줄(항목 머리, 카드 제목, 띠 제목)
let SECTION = "머리글";    // 지금 그리는 절. 첫 절 제목 전은 머리글(제목, 소개)
let QUIET = 0;           // 카드처럼 직접 묶어 적는 곳에서 rich()가 같은 글을 한 번 더 적지 않게 한다

// lab() 라벨 열 폭. 원본(국문)은 760이다. 한글 라벨은 두세 글자라 들어가지만
// 영문은 Observability, Change control처럼 길어서 본문이 다음 탭 정지로 밀린다.
// 2026-09-04에 check_render의 탭 넘침 검사가 영문 세 벌에서 25개를 잡았다
let LAB_TAB = 760;
function setLabelTab(v) { LAB_TAB = v; }
// 장식 없는 판. 절 제목의 왼쪽 막대와 영문 이름표, 자기소개의 회색 띠와
// 세로선, 인용 막대를 걷고 카드 표의 바깥 흰 테두리(4.5pt 들여쓰기)를 없앤다. 포트폴리오에서 같은 꼴을 걷었다. 옛 판의 조판을 움직이지
// 않게 판마다 켠다(build_base_form의 o.plain). 지금은 공고별 판부터
let PLAIN = false;
function setPlain(v) { PLAIN = !!v; }

// 우측 탭 10366. 본문 폭(10406)보다 40 twips 짧아 날짜가 구역 구분선보다 1.5pt
// 왼쪽에서 끝난다. 2026-09-05에 이것을 10406으로 맞췄다가 되돌렸다.
// 원본 docx의
// 우측 탭이 10366이고 거기서도 날짜가 555.9pt에서 끝난다. 그대로 둔다
const RTAB = 10366;
const NONE = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const NOBORDER = { top: NONE, bottom: NONE, left: NONE, right: NONE,
  insideHorizontal: NONE, insideVertical: NONE };

function run(text, o = {}) {
  return new TextRun({ text, font: F, size: o.size || 18, bold: !!o.bold,
    italics: !!o.italics, color: o.color || INK, characterSpacing: o.cs || 0,
    ...(o.br ? { break: o.br } : {}),
    ...(o.raise ? { position: o.raise + "pt" } : {}),
    ...(LANG_KO ? { language: { value: "en-US", eastAsia: "ko-KR" } } : {}),
    ...(o.fill ? { shading: { type: ShadingType.CLEAR, fill: o.fill, color: "auto" } } : {}) });
}
// 강조 표시. 글 안의 ==구절== 을 옅은 노란 바탕으로 칠한다.
// 형광펜처럼 진한 노랑 대신 FFF0A0을 쓴다. 표시 문자는 렌더에 남지 않는다
const HILITE = "FFF0A0";
function rich(text, o = {}) {
  PARAS.push(String(text).replace(/==/g, ""));
  if (!QUIET) LAYERS.push([SECTION, String(text)]);     // 강조 표시(==)는 남긴다. 검토 묶음이 강조 자리를 보여 준다
  // split의 캡처 결과는 홀수 자리가 표시 구절이다. 빈 조각은 짝을 맞춘 뒤에 거른다
  return String(text).split(/==(.+?)==/)
    .map((t, i) => [t, i % 2 === 1]).filter(([t]) => t !== "")
    .map(([t, marked]) => { if (marked) HIGHLIGHTS.push(t); return run(t, marked ? { ...o, fill: HILITE, color: INK } : o); });
}
function p(text, o = {}) {
  // 첫 절 앞의 글 문단은 머리글 제목(headline)이다
  if (SECTION === "머리글" && typeof text === "string") LAYERS.push([SECTION, "# " + text]);
  return new Paragraph({
    alignment: o.align || AlignmentType.LEFT,
    keepNext: !!o.keepNext,
    spacing: { before: o.before || 0, after: o.after === undefined ? 40 : o.after,
      ...(o.line ? { line: o.line } : {}) },
    children: Array.isArray(text) ? text : [run(text, o)],
  });
}
// section heading with rule
function sec(title, right) {
  const kids = [run(title, { bold: true, size: 26, color: INK, cs: 10 })];
  if (right) {
    kids.push(run("	"));
    kids.push(run(right, { size: 18, color: GREY }));
  }
  return new Paragraph({
    spacing: { before: 340, after: 56 },
    keepNext: true,
    tabStops: [{ type: TabStopType.RIGHT, position: RTAB }],
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "B8B8B8" } },
    children: kids,
  });
}
function cell(children, width) {
  return new TableCell({
    width: { size: Math.round(CONTENT_W * width / 100), type: WidthType.DXA },
    margins: { top: 14, bottom: 14, left: 0, right: 140 },
    borders: NOBORDER,
    children,
  });
}
// 핵심 역량과 기술 스택. 2열 표다.
// 2026-09-04에 ATS 안내(표를 피하라)를 근거로 탭 정지 문단으로 바꿨다가 되돌렸다.
// 탭 정지로는 라벨 길이에 따라 본문 시작점이 흔들려 이어지는 줄이 들쭉날쭉해진다.
// 표는 두 열이 고정이라 그 문제가 없다. 보이는 정렬이 파서 호환보다 먼저다.
function grid2(items) {
  items.forEach(a => DRAWN_LABELS.push(a[0]));
  return grid(items.map(a => [lbl(a[0]), dsc(a[1])]), [19, 81]);
}
const CONTENT_W = 11906 - 750 - 750;
function grid(rows, widths) {
  return new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    columnWidths: widths.map(w => Math.round(CONTENT_W * w / 100)),
    borders: NOBORDER,
    rows: rows.map(r => new TableRow({
      cantSplit: true,
      children: r.map((c, i) => cell(c, widths[i])),
    })),
  });
}
// 학력, 자격, 수상은 3열이다. 원본 docx의 표 폭 3122/3642/3642 (전체 10406)
// 을 그대로 옮겼다. 각 열은 제목 한 줄과 항목들로 이뤄지고, 항목은 굵지 않은
// 제목 줄과 흐린 부속 줄로 나뉜다
function grid3(cols) {
  return new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    columnWidths: [3122, 3642, 3642],
    borders: NOBORDER,
    rows: [new TableRow({
      cantSplit: true,
      children: cols.map((kids, i) => new TableCell({
        width: { size: [3122, 3642, 3642][i], type: WidthType.DXA },
        margins: { top: 14, bottom: 14, left: 0, right: 140 },
        borders: NOBORDER,
        children: kids,
      })),
    })],
  });
}
// 3열 안의 한 항목. 첫 줄은 본문색, 이어지는 줄은 흐린 색이다.
// 마지막 부속 줄만 항목 사이 간격을 갖는다
function item(title, ...metas) {
  const out = [p(title, { bold: true, size: 18, color: INK, after: 8 })];
  metas.forEach((m, i) => out.push(
    p(m, { size: 16, color: GREY, after: i === metas.length - 1 ? 26 : 4, line: 218 })));
  return out;
}

// 3열 각 열의 제목. 아래 실선을 둔다. 실선이 없던 때는 제목(sz 19 bold)과 바로 아래
// 항목 제목(sz 18 bold)이 크기도 굵기도 비슷해 어디까지가 제목인지 안 보였다(2026-09-05)
function colHead(t) {
  return new Paragraph({
    spacing: { after: 60 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 3, color: LINE, space: 4 } },
    children: [run(t, { bold: true, size: 19, color: INK })],
  });
}

// label + description pair used in 핵심 역량 / 사용 기술
function lbl(label) { return [p(label, { bold: true, size: 18, color: INK, after: 18 })]; }
function dsc(desc)  { return [p(desc, { size: 17, color: BODY, after: 16, line: 218 })]; }
// 제목 + 서지정보 (색으로 구분)
function edu(degree, detail) {
  return new Paragraph({
    spacing: { after: 5 },
    indent: { left: 845, hanging: 845 },
    tabStops: [{ type: TabStopType.LEFT, position: 845 }],
    children: [
      run(degree + "\t", { size: 18, bold: true, color: "2B2B2B" }),
      run(detail, { size: 18, color: GREY }),
    ],
  });
}
function eduSub(text) {
  return new Paragraph({
    spacing: { after: 5 },
    indent: { left: 845 },
    children: [run(text, { size: 18, color: GREY })],
  });
}
function li3(title, meta) {
  return [
    new Paragraph({
      spacing: { after: 2, line: 255 },
      keepNext: true,
      indent: { left: 222, hanging: 222 },
      children: [
        run("\u2022 ", { size: 20, color: GREY }),
        run(title, { size: 20, color: BODY }),
      ],
    }),
    new Paragraph({
      spacing: { after: 14, line: 254 },
      indent: { left: 222 },
      children: [run(meta, { size: 18, color: GREY })],
    }),
  ];
}
// bullet line
function li(text, o = {}) {
  return new Paragraph({
    spacing: { after: o.after === undefined ? 30 : o.after, line: 224 },
    indent: { left: 150, hanging: 150 },
    children: [run("\u2022  ", { size: 18, color: GREY }), run(text, { size: 18, color: BODY })],
  });
}
function li2(main, meta) {
  return new Paragraph({
    spacing: { after: 18, line: 258 },
    indent: { left: 167, hanging: 167 },
    children: [
      run("\u2022 ", { size: 20, color: GREY }),
      run(main, { size: 20, color: BODY }),
      run("   " + meta, { size: 18, color: GREY }),
    ],
  });
}
// labeled line: "…"
function lab(label, text) {
  DRAWN_LABELS.push(label);
  TAB_LABELS.push(label);
  return new Paragraph({
    spacing: { after: 18, line: 212 },
    indent: { left: LAB_TAB, hanging: LAB_TAB },
    children: [
      run(label + "\t", { size: 18, bold: true, color: MID }),
      run(text, { size: 18, color: BODY }),
    ],
    tabStops: [{ type: "left", position: LAB_TAB }],
  });
}

function lr(left, right, after) {
  return new Paragraph({
    spacing: { after: after },
    tabStops: [{ type: TabStopType.RIGHT, position: RTAB }],
    children: [
      run(left, { size: 16, color: INK }),
      run("	"),
      run(right, { size: 16, color: GREY }),
    ],
  });
}

function job(ch, company, period, role, tags, place) {
  JOB_TITLES.push(role);
  ch.push(new Paragraph({
    spacing: { before: 140, after: 20 },
    keepNext: true,
    tabStops: [{ type: TabStopType.RIGHT, position: RTAB }],
    children: [
      run(company, { bold: true, size: 22, color: INK }),
      run("   " + role, { size: 18, color: INK }),
      run("\t"),
      run(place ? place + "   " + period : period, { size: 18, color: GREY }),
    ],
  }));
  if (tags) ch.push(new Paragraph({
    spacing: { after: 42 }, keepNext: true,
    children: [run(tags, { size: 16, color: GREY })],
  }));
}



function proj(ch, no, title, subtitle, period, rows) {
  ch.push(new Paragraph({
    spacing: { before: 80, after: 6 }, keepNext: true,
    children: [run(no, { size: 22, color: "9A9A9A", bold: true, cs: 20 })],
  }));
  ch.push(new Paragraph({
    spacing: { after: 12 }, keepNext: true,
    tabStops: [{ type: TabStopType.RIGHT, position: RTAB }],
    children: [
      run(title, { bold: true, size: 24, color: INK }),
      run("	"),
      run(period, { size: 20, color: GREY }),
    ],
  }));
  ch.push(new Paragraph({
    spacing: { after: 28 }, keepNext: true,
    children: [run(subtitle, { size: 18, color: GREY })],
  }));
  rows.forEach(([k, v]) => ch.push(lab(k, v)));
}


// ───────── 경력기술서형(경력기술서 양식 목차) 조판 ─────────
// 경력기술서 양식의 목차(학력, 경력요약, 핵심역량, 보유기술, 상세경력,
// 기타사항, 자기소개, 지원동기)를 옮긴 판. 여백과 쪽 크기는 위 값을 쓰고, 글꼴(setFont)과 색(setTheme)은 이 판만 바꾼다

// 산문 문단(자기소개, 지원 동기)
function prose(text, o = {}) {
  return new Paragraph({
    spacing: { after: o.after ?? 60, line: 264 },   // after는 커버레터 문단 간격(기본 60은 그대로)
    alignment: AlignmentType.BOTH,
    // rail이면 왼쪽에 가는 남색 세로선을 둔다. 자기소개 단계를 세로 시간선처럼 잇는다(장식 없는 판은 선 없이 본문 왼쪽 끝에서)
    ...(o.rail && !PLAIN ? { border: { left: { style: BorderStyle.SINGLE, size: 12, color: mix_rail(), space: 10 } },
                  indent: { left: 200 } } : {}),
    children: rich(text, { size: 18, color: BODY }),
  });
}
function mix_rail() { return T.rule; }

// ───────── 경력기술서 양식 모양 ─────────
// 양식의 모양(회색 띠 이름 칸,
// 굵은 절 제목과 밑줄, 회사마다 회색 띠, 밑줄 친 부서 줄, "…" 불릿, 자기소개 회색 띠)을
// 따르고 글꼴과 색은 이 파일의 값을 쓴다
// 색 묶음.
// 강조색 하나만 쓴다. 본문 글자는 어느 묶음이든 회색 계열 그대로다. RESUME_THEME로 고른다
// 색 묶음은 src/themes.json. RESUME_THEME로 고르고,
// RESUME_THEME_FILE에 JSON을 주면 그 묶음들을 더하거나 같은 이름을 덮는다(다른 사람의 색)
const { THEMES, theme } = require("./theme_load"); // 색 묶음 로더(값 검사, 모르는 이름은 알기 쉽게 멈춤)
let T = theme(process.env.RESUME_THEME || "mono");
// 글꼴을 바꾼다. 경력기술서형만 쓴다. 요청 에 조사 결과
// (한글 이력서는 한 가족의 고딕을 굵기로 위계를 주는 편이 정석, 세리프 영문과 고딕 한글을 섞지 않음)를 따라
// Pretendard 하나로 맞췄다. 라벨형 이력서들은 원래 글꼴(Palatino + 나눔고딕) 그대로다
function setFont(name) { F.ascii = F.hAnsi = F.cs = F.eastAsia = name; }
function setTheme(name) { if (!process.env.RESUME_THEME) T = theme(name); }
function accent2() { return T.acc2 || T.acc; }
const shade = fill => ({ type: ShadingType.CLEAR, fill, color: "auto" });
// en은 오른쪽 끝에 흐리게 두는 영문 절 이름(OVERVIEW 등).
function fsec(title, note, en) {
  SECTION = title;          // 층별 글의 절 경계
  const kids = [run(title, { bold: true, size: 22, color: T.sec })];
  if (note) kids.push(run(note, { size: 18, color: GREY }));
  if (en && !PLAIN) { kids.push(run("\t")); kids.push(run(en, { size: 14, color: "8A94A3", cs: 40 })); }
  return new Paragraph({
    tabStops: [{ type: TabStopType.RIGHT, position: RTAB - 140 }],
    spacing: { before: 250, after: 90 },
    keepNext: true,
    // 개요 수준 1. LibreOffice가 PDF 책갈피(뷰어 옆 목차)로 내보낸다
    outlineLevel: 0,
    // 왼쪽 굵은 강조 막대와 아래 가는 선. 장식 없는 판은 아래 선만
    border: PLAIN ? { bottom: { style: BorderStyle.SINGLE, size: 6, color: T.rule, space: 3 } }
      : { bottom: { style: BorderStyle.SINGLE, size: 6, color: T.rule, space: 3 },
          left: { style: BorderStyle.SINGLE, size: 36, color: accent2(), space: 6 } },
    indent: { left: PLAIN ? 0 : 140 },
    children: kids,
  });
}
// 회색 띠. 상세경력의 회사 머리, 자기소개의 단계 제목에 쓴다
function fband(left, right, o = {}) {
  LAYERS.push([SECTION, "# " + left + (right ? "  " + right : "")]);   // 회사 띠(이름, 기간)와 자기소개 띠 제목
  if (o.title) JOB_TITLES.push(o.title);
  if (o.rail) ABOUT_ITEMS.push(left);
  if (o.logo && fs.existsSync(o.logo)) return fbandLogo(left, right, o);
  if (PLAIN && o.rail) return new Paragraph({ spacing: { before: 200, after: 60 }, keepNext: true,
    children: [run(left, { bold: true, size: 20, color: T.sec })] });
  return new Paragraph({
    spacing: { before: o.before === undefined ? 200 : o.before, after: 50, line: 300 },
    keepNext: true,
    shading: shade(T.band),
    ...(o.rail ? { border: { left: { style: BorderStyle.SINGLE, size: 36, color: T.acc, space: 8 } },
                  indent: { left: 180 } } : {}),
    tabStops: [{ type: TabStopType.RIGHT, position: RTAB }],
    children: [
      // 띠 높이(15pt) 안에 들어가게 글자 높이에 맞춘다. 18px로는 띠 위아래로 삐져나왔다
      ...(o.logo ? logoRun(o.logo, 13) : []),
      // 단락 제목 띠(rail)는 글자를 1pt 올린다. 렌더 잉크 중심이 띠 중심보다 0.7~1.0pt 아래였다(2026-10-14 측정)
      run(left, { bold: true, size: 20, color: T.bandText, ...(o.rail ? { raise: 1 } : {}) }),
      // 회사 이름 옆 작은 남색 배지(창업 회사의 "…")
      ...(o.badge ? [run("  "), run("\u00a0" + o.badge + "\u00a0", { size: 15, bold: true, color: "FFFFFF", fill: accent2() })] : []),
      run("\t"),
      ...(o.place ? [run(o.place + "   ", { size: 16, color: GREY })] : []),
      run(right || "", { bold: !!o.boldRight, size: 18, color: o.boldRight ? INK : GREY }),
    ],
  });
}
// 로고가 있는 회사 띠. 띠는 보통 문단(음영)이고, 로고는 그 문단에 떠 있는 그림으로 왼쪽에 세로 가운데로 둔다.
// 한 행짜리 표로 그렸더니 LibreOffice가 표와 다음 줄을 함께 넘기지 않아 쪽 끝에 회사 띠만 홀로 남았다.
// 문단은 keepNext가 제대로 먹는다. 줄 높이를 고정(BAND_H)하고 그림을 (BAND_H - 로고) / 2만큼 내려 가운데를 맞춘다
function fbandLogo(left, right, o) {
  // 띠 앞 간격은 띠 문단의 before가 아니라 바로 앞의 빈 문단(높이 고정)으로 둔다. 그림의 세로 기준이 before를
  // 포함한 문단 위쪽이라, LibreOffice가 before를 줄이거나 없애는 자리(쪽 맨 위, 절 제목 바로 다음)마다 로고가
  // 다르게 내려앉았다. 쪽 맨 위 띠에서는 띠 아래로 3.6pt 삐져나왔다(2026-10-14 픽셀 측정). before를 0으로 두면
  // 기준이 언제나 띠 맨 위다
  const BAND_H = 24, LOGO = 18, GAP = (o.before === undefined ? 200 : o.before);   // pt, GAP은 twips
  // 글자 세로 가운데는 줄 높이를 고정해 글자를 올리는 대신, 위아래 같은 안쪽 여백(PAD)으로 맞춘다(
  //). 고정 줄 높이 24pt에서는 LibreOffice가 글자를 줄 아래쪽에 앉혀 모두 3.5pt 올렸는데, 렌더 잉크로
  // 재니 회사명 1.3, 배지 3.7, 소재지 2.4, 기간 1.9pt가 띠 중심보다 아래였다. 배지 상자는 올리면 올린 만큼 아래로 늘어나기만 해
  // 올림으로는 가운데에 못 온다(배경 상자가 줄 아래까지 그려진다). 여백은 띠 색과 같은 테두리의 안쪽 간격이다(정수 pt).
  // 크기가 다른 작은 글자는 같은 기준선이면 눈에 보이는 가운데가 낮아 조금씩 올린다. check_bands.py가 요소별 중심을 잰다
  const PAD = 5, LINE = BAND_H - 2 * PAD - 0.5;   // 0.5 = 위아래 테두리 두께
  const RAISE = { name: 0, place: 2, right: 1 };
  // 배지(창업 회사 "…")는 띄운 그림이다. 글자 배경으로 그리면 올린 만큼 상자가 아래로 늘어나 글자가 상자 위쪽에 붙었다.
  // badge.py가 상자를 그리고 회사명 폭을 Pretendard로 잰다. 회사명은 왼쪽 탭(28pt)에서 시작하고 배지는 그 뒤 5pt에 둔다
  const BADGE_H = 9, NAME_X = 28, BADGE_GAP = 5;
  const data = fs.readFileSync(o.logo);
  const emu = pt => Math.round(pt * 12700);
  const img = new ImageRun({ type: "png", data, transformation: { width: LOGO * 4 / 3, height: LOGO * 4 / 3 },
    floating: {
      horizontalPosition: { relative: HorizontalPositionRelativeFrom.COLUMN, offset: emu(4) },
      verticalPosition: { relative: VerticalPositionRelativeFrom.PARAGRAPH, offset: emu((BAND_H - LOGO) / 2 + BAND_NUDGE) },
      wrap: { type: TextWrappingType.NONE }, allowOverlap: true, behindDocument: false,
    } });
  let badge = [];
  if (o.badge) {
    const dir = __dirname + "/../output/_fig";
    fs.mkdirSync(dir, { recursive: true });
    const out = dir + "/badge_" + Buffer.from(o.badge + "|" + left).toString("hex").slice(0, 40) + ".png";
    const info = JSON.parse(execFileSync("python3", [__dirname + "/badge.py", out, o.badge, left, "11", "7.5", String(BADGE_H), accent2()]).toString());
    badge = [new ImageRun({ type: "png", data: fs.readFileSync(out),
      transformation: { width: info.w * 4 / 3, height: BADGE_H * 4 / 3 },
      floating: {
        horizontalPosition: { relative: HorizontalPositionRelativeFrom.COLUMN, offset: emu(NAME_X + info.name_w + BADGE_GAP) },
        verticalPosition: { relative: VerticalPositionRelativeFrom.PARAGRAPH, offset: emu((BAND_H - BADGE_H) / 2 + BAND_NUDGE) },
        wrap: { type: TextWrappingType.NONE }, allowOverlap: true, behindDocument: false,
      } })];
  }
  return [
    new Paragraph({ spacing: { before: 0, after: 0, line: GAP, lineRule: "exact" }, keepNext: true, children: [] }),
    new Paragraph({
      spacing: { before: 0, after: 50, line: Math.round(LINE * 20), lineRule: "exact" },
      keepNext: true,
      shading: shade(T.band),
      border: { top: { style: BorderStyle.SINGLE, size: 2, color: T.band, space: PAD },
                bottom: { style: BorderStyle.SINGLE, size: 2, color: T.band, space: PAD } },
      tabStops: [{ type: TabStopType.LEFT, position: 560 }, { type: TabStopType.RIGHT, position: RTAB }],
      children: [
        img,
        ...badge,
        run("\t"),
        run(left, { bold: true, size: 22, color: T.bandText, raise: RAISE.name }),
        run("\t"),
        ...(o.place ? [run(o.place + "   ", { size: 16, color: GREY, raise: RAISE.place })] : []),
        run(right || "", { bold: !!o.boldRight, size: 18, color: o.boldRight ? INK : GREY, raise: RAISE.right }),
      ],
    }),
  ];
}
// 로고 세로 보정(pt). 측정으로 정한다: python3 scratchpad의 measure.py가 띠와 로고의 중심 차를 잰다
let BAND_NUDGE = 0;
// 띠 아래 부서와 직책 줄. 양식처럼 굵게 밑줄
function fsub(text) {
  return new Paragraph({
    spacing: { before: 50, after: 70 },
    keepNext: true,
    children: [new TextRun({ text, font: F, size: 18, bold: true, color: T.acc === INK ? MID : T.acc, underline: {} })],
  });
}
// "…" 불릿. 머리는 굵게. 양식처럼 양쪽 정렬
function fbul(head, body, o = {}) {
  if (head) LAYERS.push([SECTION, "# " + head]);          // 항목 머리(제목과 기간). 본문은 아래 rich()가 적는다
  return new Paragraph({
    spacing: { after: o.after === undefined ? 50 : o.after, line: 250 },
    keepNext: !!o.keepNext,
    // 본문 불릿은 양쪽 정렬. 한 번 왼쪽 정렬로 바꿨다가 "…" 로 되돌렸다.
    // 양쪽 정렬이 줄을 글자 단위로 벌리는 일("…")은 verify.py --form의 "…" 검사가 잡는다
    alignment: AlignmentType.BOTH,
    indent: { left: 300, hanging: 200 },
    // 불릿 점 뒤는 탭이다. 공백이면 양쪽 정렬이 그 공백까지 늘려 항목마다 첫 글자 위치가 달라졌다
    tabStops: [{ type: TabStopType.LEFT, position: 300 }],
    children: [
      // o.weak(JD 밖 역량)는 뒤에 두기만 하고 글씨는 같게 그린다. 2026-10-29 회색 작은 글로 옅게 그렸다가
      // 걷었다(보유기술의 흐림을 걷은 것과 같은 까닭)
      run("\u2022\t", { size: 18, color: accent2() }),
      run(head ? head + ": " : "", { size: 18, bold: true, color: T.acc }),
      ...rich(body, { size: 18, color: BODY }),
    ],
  });
}
// 보유기술 표를 JD 기준 두 층으로 나눈다.
// focus는 앞 층에 둘 분류 이름 목록(그 순서대로). 나머지 행은 원래 순서대로 뒤에 둔다(옅게 그리던 것은 2026-10-31 걷었다).
// focus가 없으면 행을 그대로 돌려줘 지금까지의 판은 바이트까지 같다. 없는 분류 이름을 적으면 빌드를 멈춘다(조용히 무시되지 않게)
// strong(o.skillsStrong): JD에 필요한 기술 이름만 굵게 한다(
//). 처음엔 나머지 기술을 옅은 작은 글씨로 뒤에 보냈는데 어색했다. 행 순서, 칸 안 순서, 분류 칸은 그대로 두고 굵기만 바꾼다.
// 노란 강조는 본인이 만든 결과 구절에만 쓰는 규칙이라 보유기술에는 쓰지 않는다. 표에 없는 기술 이름이면 빌드를 멈춘다
function strongItems(rows, strong, hiList) {
  const items = r => (typeof r[1] === "string" ? r[1] : r[1].t).split(", ");
  const plain = x => x.replace(/\u00a0/g, " ");
  const all = new Set(rows.flatMap(items).map(plain));
  const unknown = strong.filter(x => !all.has(x));
  if (unknown.length) throw new Error("skillsStrong에 표에 없는 기술: " + unknown.join(", "));
  // 굵게에 노란 칠을 더한다. 기술 이름마다 칠하고 쉼표는 칠하지 않는다.
  // 결과 구절 강조(HIGHLIGHTS, check_lines.py의 길이와 이름 규칙)와는 따로라 그 목록에 넣지 않는다
  return rows.map(r => {
    const parts = [];
    items(r).forEach((x, k) => {
      // 굵게는 skillsStrong 전부, 노란 칠은 그 가운데 skillsHighlight 만(같은 날 검수: 칠이 서른 개 가까워 표시가 흐려졌다)
      const st = strong.includes(plain(x)), hl = st && (hiList || strong).includes(plain(x));
      if (k) parts.push({ t: ", " });
      parts.push(st ? (hl ? { t: x, bold: true, hl: true } : { t: x, bold: true }) : { t: x });
    });
    // 이웃한 보통 조각은 하나로 잇는다(쉼표와 칠하지 않은 기술)
    const same = (x, y) => !!x.hl === !!y.hl && !!x.bold === !!y.bold;
    const merged = parts.reduce((a, x) => (a.length && !x.hl && same(a[a.length - 1], x) ? (a[a.length - 1].t += x.t, a) : [...a, { ...x }]), []);
    return [r[0], { t: items(r).join(", "), parts: merged }];
  });
}
// edit(o.skillsEdit): { order: [분류...], text: { 분류: 기술 목록 } }. JD 성격이 다른 판이 행 순서와 칸 글을 바꾸고 표에 없는 분류는 새 행으로 더한다.
// order 에 없는 행은 뒤에 원래 순서로 남아 빠지지 않는다. 주지 않으면 표는 그대로다
function editRows(rows, edit) {
  if (!edit) return rows;
  const name = r => (typeof r[0] === "string" ? r[0] : r[0].t);
  const text = edit.text || {};
  const base = rows.map(r => (text[name(r)] ? [r[0], text[name(r)]] : r));
  const extra = Object.keys(text).filter(k => !rows.some(r => name(r) === k)).map(k => [k, text[k]]);
  const all = [...base, ...extra], order = edit.order || [];
  const unknown = order.filter(k => !all.some(r => name(r) === k));
  if (unknown.length) throw new Error("skillsEdit.order 에 표에 없는 분류: " + unknown.join(", "));
  // edit.only: order 에 적은 행만 남긴다
  if (edit.only) return order.map(k => all.find(r => name(r) === k));
  return [...order.map(k => all.find(r => name(r) === k)), ...all.filter(r => !order.includes(name(r)))];
}
function focusRows(rowsIn, focus, strongList, hiList, edit) {
  const rows = editRows(rowsIn, edit);
  if (strongList) return strongItems(rows, strongList, hiList);         // 기술 이름 단위 굵게(행은 흐리지 않는다)
  if (!focus) return rows;                                   // 두 층을 쓰지 않는 판
  const name = r => (typeof r[0] === "string" ? r[0] : r[0].t);
  const unknown = focus.filter(f => !rows.some(r => name(r) === f));
  if (unknown.length) throw new Error("skillsFocus에 표에 없는 분류: " + unknown.join(", "));
  const strong = focus.map(f => rows.find(r => name(r) === f)); // 앞 층: JD가 요구하는 분류, 적은 순서대로
  // 뒤 층: 나머지, 원래 순서 유지. 글씨는 앞 층과 같다
  const weak = rows.filter(r => !focus.includes(name(r)));
  return [...strong, ...weak];
}

// 표. 회색 실선 격자에 머리 행은
// 짙은 회색 띠, 첫 열(분류)은 옅은 회색 띠. 칸은 문자열이거나 {t, bold, fill, rows, cols, color, center}
const TLINE = { style: BorderStyle.SINGLE, size: 4, color: "C8C8C8" };
const TBORDER = { top: TLINE, bottom: TLINE, left: TLINE, right: TLINE,
  insideHorizontal: TLINE, insideVertical: TLINE };
function tcell(c, width, keep = false, bare = false) {
  if (typeof c === "string") c = { t: c };
  const lines = String(c.t).split("\n");
  // 로고 타일만 든 칸(로고 시험판). 가운데에 정사각형 그림 하나
  if (c.img) return new TableCell({
    width: { size: width, type: WidthType.DXA }, rowSpan: c.rows, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 40, bottom: 40, left: 60, right: 60 },
    children: [new Paragraph({ alignment: AlignmentType.CENTER, keepNext: keep, spacing: { after: 0 },
      children: logoRun(c.img, c.px || 24).slice(0, 1) })],
  });
  // 이름 왼쪽 로고(로고 시험판). 칸 안에 테두리 없는 2열 표를 넣어 로고가 이름과 소재 두 줄 높이에
  // 가운데로 서게 한다. 따로 로고 열을 두니 이름과 떨어져 보였다
  if (c.logoLeft) {
    const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
    const lw = 420, inner = width - 200 - lw;
    const rest = { ...c, logoLeft: null };
    return new TableCell({
      width: { size: width, type: WidthType.DXA }, rowSpan: c.rows, columnSpan: c.cols,
      verticalAlign: VerticalAlign.CENTER, margins: { top: 30, bottom: 30, left: 100, right: 100 },
      shading: c.fill ? shade(c.fill) : undefined,
      children: [new Table({
        width: { size: width - 200, type: WidthType.DXA }, columnWidths: [lw, inner],
        borders: { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB },
        rows: [new TableRow({ cantSplit: true, children: [
          new TableCell({ width: { size: lw, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
            margins: { top: 0, bottom: 0, left: 0, right: 60 },
            children: [new Paragraph({ spacing: { after: 0 }, keepNext: keep, children: logoRun(c.logoLeft, 22).slice(0, 1) })] }),
          tcell(rest, inner, keep, true),
        ] })],
      }), new Paragraph({ spacing: { after: 0, line: 20, lineRule: "exact" }, children: [] })],
    });
  }
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    rowSpan: c.rows, columnSpan: c.cols,
    verticalAlign: VerticalAlign.CENTER,
    margins: bare ? { top: 0, bottom: 0, left: 0, right: 0 } : { top: 40, bottom: 40, left: 100, right: 100 },
    shading: c.fill ? shade(c.fill) : undefined,
    // c.parts: 한 문단 안의 글씨 조각(보유기술 기술 이름 두 층). 조각마다 색과 크기를 따로 준다
    children: c.parts ? [new Paragraph({ spacing: { after: 0, line: 230 }, keepNext: keep,
      children: c.parts.map(x => run(x.t, { size: x.size || c.size || 17, bold: !!x.bold, color: x.hl ? INK : x.color || BODY, ...(x.hl ? { fill: HILITE } : {}) })) })]
    : lines.map((ln, i) => new Paragraph({
      alignment: c.center ? AlignmentType.CENTER : c.right ? AlignmentType.RIGHT : AlignmentType.LEFT,
      spacing: { after: 0, line: 230 },
      // 표를 쪽 사이에서 끊지 않는다. 마지막 행을 뺀 모든 행에 keepNext를 건다.
      // 병합한 분류 칸(주저자 논문 셋)이 쪽 끝에서 갈라져 첫 렌더에서 논문 표가 두 쪽에 걸쳤다
      keepNext: keep,
      children: [...(i === 0 && c.logo ? logoRun(c.logo, 13) : []), c.link
        ? new ExternalHyperlink({ link: c.link, children: [new TextRun({ text: ln, font: F, size: c.size || 17,
            color: c.color || BODY, underline: {} })] })
        // c.subSize: 둘째 줄부터(회색 보조 줄)의 크기. 로고 칸의 소재지와 대학원명에 쓴다
        : run(ln, { size: (i && c.subSize) || c.size || 17, bold: !!c.bold, color: c.color || (i ? GREY : BODY) })],
    })),
  });
}
// widths는 twips. 합이 CONTENT_W 여야 한다. o.head는 머리 행, o.key는 첫 열을 분류 열로 칠할지
function ftable(widths, rows, o = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  if (Math.abs(total - CONTENT_W) > 2) throw new Error(`표 폭 ${total} != ${CONTENT_W}`);
  const out = [];
  if (o.exportAs) TABLES[o.exportAs] = rows.map(r => r.map(c => (typeof c === "string" ? c : (c && c.t) || "").replace(/\u00a0/g, " ")));
  if (o.head) TABLE_HEADS.push([o.head[0], String(o.head[1] || "").split(/\s+/)[0]].join(" ").trim());
  if (o.head) out.push(new TableRow({ cantSplit: true, tableHeader: true,
    children: o.head.map((h, i) => tcell({ t: h, bold: true, fill: T.head, center: true, color: T.headText }, widths[i], false)) }));
  rows.forEach((r, ri) => {
    // o.split이면 긴 표라 머리 행과 첫 행만 붙이고 쪽 사이에서 나뉘게 둔다(머리 행은 반복된다).
    // 전부 붙이면 표가 통째로 다음 쪽으로 밀려 앞 쪽 아래가 비었다(2026-10-13, 1쪽과 2쪽 30% 공백)
    // 나뉘는 표(o.split)에는 keepNext를 하나도 두지 않는다. LibreOffice는 칸 안의 keepNext를 "…" 로
    // 읽어, 표가 통째로 다음 쪽으로 밀리며 앞 쪽 아래가 비었다(2026-10-13 영문판 6, 7쪽). 머리 행은 tableHeader로 반복된다
    // 표 칸에는 keepNext를 두지 않는다(o.split 여부와 무관). 4행짜리 특허 표도 칸의 keepNext 때문에 통째로 다음 쪽으로
    // 밀려 앞 쪽 아래가 비었다. 행은 cantSplit이라 행 안에서는 갈라지지 않고, 머리 행은 다음 쪽에서 반복된다
    const keep = false;
    // 병합으로 빠진 칸이 있으면 앞 열이 그만큼 비어 있으므로 폭을 뒤에서부터 맞춘다
    const off = widths.length - r.reduce((a, c) => a + ((c && c.cols) || 1), 0);
    let col = off;
    out.push(new TableRow({ cantSplit: true, children: r.map((c, i) => {
      const span = (c && c.cols) || 1;
      const w = widths.slice(col, col + span).reduce((a, b) => a + b, 0);
      const isKey = o.key && col === 0;
      const al = o.align && o.align[col];
      col += span;
      if (typeof c === "string") c = { t: c };
      // o.align은 열마다 "c"…"r"(오른쪽). 기간과 날짜, 번호는 가운데에 맞춘다
      if (al === "c") c = { center: true, ...c };
      if (al === "r") c = { right: true, ...c };
      return tcell(isKey ? { bold: true, fill: T.key, color: T.acc, ...c } : c, w, keep);
    }) }));
  });
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA },
    columnWidths: widths,
    borders: TBORDER,
    rows: out,
  });
}
// 표 위 소제목
// 로고 시험. 높이를 고정한 작은 인라인 그림.
// 파일이 없으면 아무것도 넣지 않는다. 로고 파일은 상표라 저장소에 두지 않고 output/_logos/ 에만 둔다
function logoRun(path, hpx = 14) {
  if (!path || !fs.existsSync(path)) return [];
  const data = fs.readFileSync(path);
  const w = data.readUInt32BE(16), h = data.readUInt32BE(20);
  return [new ImageRun({ type: "png", data, transformation: { width: Math.round(w * hpx / h), height: hpx } }), run("  ")];
}
// 그림(src/infographic.py가 만든 PNG). 본문 폭에 맞춰 넣는다. PNG 머리에서 크기를 읽는다
function fimage(path, o = {}) {
  const data = fs.readFileSync(path);
  const w = data.readUInt32BE(16), h = data.readUInt32BE(20);
  const width = 694, height = Math.round(h * width / w);
  return new Paragraph({
    spacing: { before: o.before || 40, after: o.after === undefined ? 80 : o.after },
    keepNext: !!o.keepNext,
    children: [new ImageRun({ type: "png", data, transformation: { width, height } })],
  });
}
// 개요 카드. 2열 격자에 옅은 남색 칸, 칸마다 남색 굵은 머리와 본문. 칸 사이는 흰 굵은 선으로 띄운다
function fcards(items) {
  const GAP = { style: BorderStyle.SINGLE, size: 36, color: "FFFFFF" };
  const half = Math.round(CONTENT_W / 2);
  // 카드와 대표 프로젝트 칸은 다음 절과 묶지 않는다. LibreOffice는 표 안 문단의 keepNext를 표 전체의
  // "…" 로 읽어, 카드부터 경력요약 표까지 한 덩어리가 됐다. 표가 조금만 커져도 덩어리째 다음 쪽으로
  // 넘어가 1쪽 아래가 비었다(2026-10-13 로고 시험판). 행은 cantSplit이라 표 안에서는 갈라지지 않는다
  const cellOf = ([h, b], last) => new TableCell({
    width: { size: half, type: WidthType.DXA },
    margins: { top: 60, bottom: 60, left: 160, right: 160 },
    shading: shade(T.band),
    children: [
      new Paragraph({ spacing: { after: 40 }, keepNext: false,
        children: [run(h, { size: 16, bold: true, color: accent2() })] }),
      new Paragraph({ spacing: { after: 0, line: 250 }, keepNext: false,
        children: rich(b, { size: 17, color: INK }) }),
    ],
  });
  const rows = [];
  for (let i = 0; i < items.length; i += 2) {
    const last = i + 2 >= items.length;
    rows.push(new TableRow({ cantSplit: true, children: [cellOf(items[i], last), cellOf(items[i + 1], last)] }));
  }
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [half, CONTENT_W - half],
    borders: { top: GAP, bottom: GAP, left: PLAIN ? NONE : GAP, right: PLAIN ? NONE : GAP, insideHorizontal: GAP, insideVertical: GAP },
    rows,
  });
}
// 인용 블록: 왼쪽 굵은 남색 막대, 옅은 바탕. 일하는 방식처럼 사람을 말하는 한 문단
function fquote(head, text) {
  ABOUT_ITEMS.push(head);
  if (PLAIN) return [
    new Paragraph({ spacing: { before: 60, after: 30 }, keepNext: true, children: [run(head, { size: 16, bold: true, color: T.acc })] }),
    new Paragraph({ spacing: { after: 60, line: 270 }, children: [run(text, { size: 18, color: INK })] }),
  ];
  return [
    new Paragraph({ spacing: { before: 60, after: 30 }, keepNext: true,
      border: { left: { style: BorderStyle.SINGLE, size: 24, color: T.acc, space: 8 } }, indent: { left: 160 },
      children: [run(head, { size: 16, bold: true, color: T.acc })] }),
    new Paragraph({ spacing: { after: 60, line: 270 },
      border: { left: { style: BorderStyle.SINGLE, size: 24, color: T.acc, space: 8 } }, indent: { left: 160 },
      children: [run(text, { size: 18, color: INK })] }),
  ];
}
// 상세경력 항목 아래 기술 태그(옅은 남색 바탕 알약)는 2026-10-16 걷었다. 본문의 기술을 되풀이했고 포트폴리오도 같은 날 태그 줄을 걷었다
// 머리글 두 단. 왼쪽 남색 칸에 이름과 영문 태그라인, 오른쪽 옅은 칸에 연락처. 개인정보 표를 흡수한다
// 사진(photo: { file, layout })은 남색 칸 왼쪽의 사진 칸이다.
// 연락처 칸은 Scholar 주소가 폭을 거의 다 써서(남는 폭 15pt) 사진 폭 58pt는 이름 칸에서 뗀다. 태그라인(161pt)이 한 줄에 남게 이름 칸 여백을 줄여
// 글자 폭 165pt를 둔다. 머리글 높이(81pt, 연락처 다섯 줄)는 그대로다. flush는 사진(58x81pt)이 칸을 꽉 채우고, frame은 남색 테두리 5pt 안에
// 3:4 사진(53x71pt)을 둔다. 블라인드판에는 넣지 않는다(얼굴은 가려야 할 개인정보다).
// LibreOffice는 한 행에서 가장 큰 칸 위아래 여백(이름 칸 8pt)을 사진 칸에도 붙여 머리글이 81pt에서 97pt로 커지고 7쪽으로 밀렸다.
// 사진이 있으면 세 칸 모두 위아래 여백을 0으로 두고 가운데 정렬에 맡긴다. 사진 줄 높이를 고정(exact)하면 사진 아래 16pt가 잘린다(실측)
// 사진 폭을 58pt에서 76pt로 넓혔다.
// 이름 칸 글자 폭은 141pt로 줄지만 이름(123pt)과 태그라인 첫 줄(136pt)이 한 줄씩 남는다. 사진(flush_wide.png)은 고른 판을 넓은 칸 비율로
// 자르기만 한 판이다(합성 없음). 사진 배경은 카드 남색보다 밝은 남청이라 사진 칸이 이름 칸과 분리돼 보인다(
//, 이어 그린 판에는 "…"). 만든 법은 ../resume-assets/README.md
// 이력서 사진 관례는
// 세로 3:4(반명함)에 가슴 위까지다. 넓힌 칸(76pt)은 3:4 원본을 위아래로 잘라야만 채워져 얼굴이 커지고 어깨가 잘렸다. 칸을 높이 81pt의 3:4인 61pt로 둔다
const PHOTO_W = 1215, PHOTO_H = 1620;
function fheader(name, en, tag, contacts, photo) {
  // 블라인드판은 전화, 이메일, 생년과 성별 줄을 뺀다(blind.json contacts_drop)
  // 블라인드판: 연락처 줄은 자리에 둔 채 값만 막대 하나로 가린다(save.js, blind.json mask_whole). 메일 링크처럼 값이 링크에 남는 것은 끊는다
  if (BL.on) contacts = contacts.map(c => BL.T.contacts_unlink.includes(c[0]) ? [c[0], c[1]] : c);
  const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const pic = photo && !BL.on ? photo : null;
  // photo.w(pt)로 사진 칸 폭을 바꾼다(요청
  //: 이력서 사진 관례는 세로 3:4에 가슴 위까지라, 넓힌 칸은 3:4 원본을 위아래로 잘라야만 채워졌다). 없으면 PHOTO_W
  const PW = pic && pic.w ? Math.round(pic.w * 20) : PHOTO_W;
  const lw = pic ? 4700 - PW : 4700;
  const cells = [];
  if (pic) {
    // flush도 사진을 위아래와 왼쪽으로 0.5pt 들인다. 비트맵 가장자리는 픽셀을 꽉 채워 그려지고 남색, 연락처 면은 가장자리를 흐리게 그려
    // 같은 자리에서 끝나도 사진이 카드 밖으로 1픽셀 나와 보였다. 카드 바깥 선은 늘 면이 그린다
    const flush = pic.layout !== "frame", m = flush ? 0 : 100, inset = flush ? 10 : 0;
    const h = (PHOTO_H - 2 * m - 2 * inset) / 20, w = flush ? (PW - inset) / 20 : h * 3 / 4;
    cells.push(new TableCell({
      width: { size: PW, type: WidthType.DXA }, shading: shade(T.nameFill), verticalAlign: VerticalAlign.CENTER,
      // 사진 칸과 이름 칸은 같은 남색 면 둘이 맞닿아 PDF 화면에서 그 경계에 1픽셀 밝은 선이 보였다(400dpi 실측). 경계에 같은 남색 선을 덧그려 덮는다
      borders: { right: { style: BorderStyle.SINGLE, size: 6, color: T.nameFill } },
      margins: { top: m, bottom: m, left: m + inset, right: 0 },
      children: [new Paragraph({ spacing: { before: 0, after: 0 },
        children: [new ImageRun({ type: "png", data: fs.readFileSync(pic.file), transformation: { width: w * 4 / 3, height: h * 4 / 3 } })] })],
    }));
  }
  const left = new TableCell({
    width: { size: lw, type: WidthType.DXA }, shading: shade(T.nameFill),
    // 사진 판에서 태그라인이 두 줄이면 이름 덩어리가 사진에 7pt로 붙고 오른쪽 남색이 34pt 비었다. 두 줄일 때만 왼쪽을 260 으로.
    // 사진 칸을 76pt로 넓힌 뒤 덩어리가 사진 쪽 4.6mm, 연락처 쪽 3.7mm로 오른쪽에 치우쳐 235로. 3:4 칸(61pt)으로 되돌리며 이름 칸이 넓어져
    // 덩어리(태그라인 첫 줄 136pt)를 이름 칸 가운데에 두는 330으로
    verticalAlign: VerticalAlign.CENTER, margins: { top: pic ? 0 : 160, bottom: pic ? 0 : 160, left: pic ? (tag.includes("\n") ? 330 : 140) : 280, right: pic ? 100 : 200 },
    children: [
      new Paragraph({ spacing: { after: 30 }, children: [run(name, { size: 44, bold: true, color: T.nameText, cs: 20 }),
        run("  " + en, { size: 20, color: T.nameText })] }),
      // 태그라인의 \n은 줄바꿈이다. 사진 칸이 이름 칸 폭을 줄여 긴 공고 제목은 두 줄로 나눈다(2026-10-26 공고별 판)
      new Paragraph({ spacing: { after: 0 }, children: tag.split("\n").map((t, i) => run(t, { size: 14, bold: true, color: T.nameText, cs: 16, br: i ? 1 : 0 })) }),
    ],
  });
  const right = new TableCell({
    width: { size: CONTENT_W - 4700, type: WidthType.DXA }, shading: shade(T.band),
    verticalAlign: VerticalAlign.CENTER, margins: { top: pic ? 0 : 100, bottom: pic ? 0 : 100, left: 260, right: 200 },
    children: contacts.map(([k, v, link]) => new Paragraph({
      spacing: { after: 20, line: 240 },
      tabStops: [{ type: TabStopType.LEFT, position: 1250 }],
      children: [run(k, { size: 15, bold: true, color: T.acc }), run("\t"),
        link ? new ExternalHyperlink({ link, children: [new TextRun({ text: v, font: F, size: 16, color: INK })] })
             : run(v, { size: 16, color: INK })],
    })),
  });
  const table = new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [...(pic ? [PW] : []), lw, CONTENT_W - 4700],
    borders: { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB },
    rows: [new TableRow({ cantSplit: true, ...(pic ? { height: { value: PHOTO_H, rule: HeightRule.ATLEAST } } : {}), children: [...cells, left, right] })],
  });
  if (!BL.on) return table;
  // 블라인드판 표시: 1쪽 맨 위 가장자리에 쪽 폭 전체를 가로지르는 짙은 빨강 띠(blind_banner.py). 위 여백(17pt) 안에 들어가 본문 배치가 그대로다.
  // 높이 1pt 문단에 매단다
  const dir = __dirname + "/../output/_fig";
  fs.mkdirSync(dir, { recursive: true });
  const out = dir + "/blind_banner_" + BL.lang + ".png", PAGE_W = 11906 / 20, BAND_H = 14.5;
  const [label, note] = BL.T.banner[BL.lang];
  execFileSync("python3", [__dirname + "/blind_banner.py", out, String(PAGE_W), String(BAND_H), label, note]);
  const emu = pt => Math.round(pt * 12700);
  const band = new ImageRun({ type: "png", data: fs.readFileSync(out), transformation: { width: PAGE_W * 4 / 3, height: BAND_H * 4 / 3 },
    floating: {
      horizontalPosition: { relative: HorizontalPositionRelativeFrom.PAGE, offset: 0 },
      verticalPosition: { relative: VerticalPositionRelativeFrom.PAGE, offset: 0 },
      wrap: { type: TextWrappingType.NONE }, allowOverlap: true, behindDocument: false,
    } });
  return [table, new Paragraph({ spacing: { before: 0, after: 0, line: 20, lineRule: "exact" }, children: [band] })];
}
// 대표 프로젝트 카드 세 장. 위에 남색 띠 제목, 아래 문제/한 일/결과 세 칸
function fhighlights(cards) {
  const GAP = { style: BorderStyle.SINGLE, size: 36, color: "FFFFFF" };
  const w = Math.floor(CONTENT_W / cards.length);
  const widths = cards.map((_, i) => i < cards.length - 1 ? w : CONTENT_W - w * (cards.length - 1));
  const head = new TableRow({ cantSplit: true, children: cards.map((c, i) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, shading: shade(T.head),
    margins: { top: 80, bottom: 80, left: 140, right: 120 },
    children: [
      new Paragraph({ keepNext: false, spacing: { after: 10 }, children: [run(c.title, { size: 17, bold: true, color: T.headText })] }),
      new Paragraph({ keepNext: false, spacing: { after: 0 }, children: [run(c.where, { size: 14, color: T.headText })] }),
    ] })) });
  // 카드는 칸마다(제목, 문제, 한 일, 결과) 묶어 층별 글에 적는다. 아래 rich()는 같은 글을 다시 적지 않는다
  cards.forEach(c => { LAYERS.push([SECTION, "# " + c.title + "  " + c.where]); c.rows.forEach(([k, v]) => LAYERS.push([SECTION, k + ": " + v])); });
  QUIET++;                  // 아래 칸 본문의 rich()는 위에서 이미 적은 글이라 층별 글에 다시 넣지 않는다
  const body = new TableRow({ cantSplit: true, children: cards.map((c, i) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, shading: shade(T.band),
    margins: { top: 80, bottom: 90, left: 140, right: 120 },
    children: c.rows.flatMap(([k, v], j) => [
      new Paragraph({ keepNext: false, spacing: { before: PLAIN && j ? 110 : 30, after: 0 }, children: [run(k, { size: 14, bold: true, color: T.acc })] }),
      new Paragraph({ keepNext: false, spacing: { after: 20, line: 240 }, children: rich(v, { size: 16, color: INK }) }),
    ]) })) });
  QUIET--;                  // 다른 표와 문단은 다시 적는다
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: widths,
    borders: { top: GAP, bottom: GAP, left: PLAIN ? NONE : GAP, right: PLAIN ? NONE : GAP, insideHorizontal: { style: BorderStyle.NONE, size: 0, color: "FFFFFF" }, insideVertical: GAP },
    rows: [head, body],
  });
}
// 목록 한 줄: 내용, 흐린 기관, 오른쪽 끝 일자. 기타사항의 자격, 교육, 수상
// keep: 같은 묶음의 다음 줄과 같은 쪽에 둔다. 묶음 끝 한 줄만 다음 쪽으로 떨어지지 않게 한다
function fline(main, org, date, keep) {
  return new Paragraph({
    spacing: { after: 30, line: 240 }, keepNext: !!keep,
    indent: { left: 300, hanging: 200 },
    tabStops: [{ type: TabStopType.RIGHT, position: RTAB }],
    children: [
      run("\u2022  ", { size: 17, color: accent2() }),
      run(main, { size: 18, color: BODY }),
      ...(org ? [run("   " + org, { size: 16, color: GREY })] : []),
      ...(date ? [run("\t" + date, { size: 16, color: GREY })] : []),
    ],
  });
}
function tcap(text) {
  SECTION = text;           // 표 제목(대표 프로젝트, 자격과 병역 등)도 절 경계로 친다
  return new Paragraph({
    spacing: { before: 140, after: 50 }, keepNext: true,
    children: [run(text, { bold: true, size: 19, color: T.acc })],
  });
}

let FOOTER_LABEL = "";
// 글자 언어를 한국어로 지정한다. 지정이 없으면 LibreOffice가 한글 문단을 양쪽 정렬할 때 문장부호 앞에 틈을
// 넣어 "…" 처럼 보였다. 작은 시험 문서로 ko-KR 지정만 바꿔 틈이 사라지는 것을 확인했다.
// 다른 이력서의 조판을 바꾸지 않도록 경력기술서형만 켠다
let LANG_KO = false;
function setLangKo(v) { LANG_KO = v; }
function setFooterLabel(t) { FOOTER_LABEL = t; }
// 이름 바닥글. 문서 종류 말은 걷고 머리글과 같은 이름, 영문 병기만 둔다.
// 쪽이 흩어져도 누구 문서인지 알게 이름과 쪽 번호를 두는 것이 이력서 관행이다. 위 가는 선으로 본문과 가르고 현재 쪽만 테마 색으로 굵게. 옛 판은 footerLegacy로 옛 꼴을 쓴다
let FOOTER_NAME = null;
function setFooterName(name, sub) { FOOTER_NAME = name ? { name, sub } : null; }
function render(ch, outPath) {
  // RESUME_OUT이 있으면 그 디렉터리로 내보낸다. check.sh가 은퇴한 빌드
  // 스크립트를 버릴 자리에 만들어 보고 조판 API 드리프트를 잡는 데 쓴다.
  // 그렇게 하지 않으면 안 돌리는 스크립트가 조용히 썩는다. 실제로 grid2의
  // 반환형이 배열에서 Table로 바뀐 뒤 은퇴 스크립트 둘이 죽어 있었고,
  // README가 그중 하나를 "…" 으로 가리키고 있었다(2026-09-07)
  if (process.env.RESUME_OUT) {
    outPath = require("path").join(process.env.RESUME_OUT,
                                   require("path").basename(outPath));
  }
  const doc = new Document({
    // 경력기술서형은 항목 문단 끝에 줄바꿈으로 기술 태그를 붙인다. 양쪽 정렬 문단은 줄바꿈으로 끝나는 줄을 끝까지
    // 늘여 낱말 사이가 벌어지므로 그 동작을 끈다(Word와 LibreOffice 모두 이 호환 설정을 따른다). 경력기술서형만
    ...(LANG_KO ? { compatibility: { doNotExpandShiftReturn: true } } : {}),
    styles: { default: { document: { run: { font: F, size: 18, color: INK } } } },
    sections: [{
      footers: {
        default: new Footer({
          // 바닥글 왼쪽 이름은 경력기술서형만 쓴다(setFooterLabel). 쪽이 흩어져도 누구 문서인지 보이게
          children: [FOOTER_NAME ? new Paragraph({
            tabStops: [{ type: TabStopType.RIGHT, position: RTAB }],
            border: { top: { style: BorderStyle.SINGLE, size: 4, color: T.rule, space: 6 } },
            children: [
              new TextRun({ text: FOOTER_NAME.name, font: F, size: 15, bold: true, color: T.acc }),
              ...(FOOTER_NAME.sub ? [new TextRun({ text: "  " + FOOTER_NAME.sub, font: F, size: 13, color: FAINT })] : []),
              // 블라인드판 표시는 옛 꼴과 같은 빨강 라벨
              ...(BL.on ? [new TextRun({ text: "  ", font: F, size: 14 }), new TextRun({ text: " " + BL.T.footer[BL.lang] + " ", font: F, size: 13, bold: true, color: "FFFFFF",
                characterSpacing: 10, shading: { type: ShadingType.CLEAR, fill: BL.T.mark_fill, color: "auto" } })] : []),
              new TextRun({ text: "\t", font: F, size: 14 }),
              new TextRun({ children: [PageNumber.CURRENT], font: F, size: 15, bold: true, color: T.acc }),
              new TextRun({ text: " / ", font: F, size: 13, color: FAINT }),
              new TextRun({ children: [PageNumber.TOTAL_PAGES], font: F, size: 13, color: FAINT }),
            ],
          }) : new Paragraph({
            alignment: FOOTER_LABEL ? AlignmentType.LEFT : AlignmentType.RIGHT,
            tabStops: FOOTER_LABEL ? [{ type: TabStopType.RIGHT, position: RTAB }] : [],
            children: [
              ...(FOOTER_LABEL ? [new TextRun({ text: FOOTER_LABEL + (BL.on ? "  " : "\t"), font: F, size: 14, color: FAINT })] : []),
              // 블라인드판은 모든 쪽 바닥글에 짙은 빨강 바탕 흰 글씨 라벨(1쪽 띠와 같은 색)
              ...(FOOTER_LABEL && BL.on ? [new TextRun({ text: " " + BL.T.footer[BL.lang] + " ", font: F, size: 13, bold: true, color: "FFFFFF",
                characterSpacing: 10, shading: { type: ShadingType.CLEAR, fill: BL.T.mark_fill, color: "auto" } }), new TextRun({ text: "\t", font: F, size: 14 })] : []),
              new TextRun({
                children: [PageNumber.CURRENT, " / ", PageNumber.TOTAL_PAGES],
                font: F, size: 14, color: FAINT,
              })],
          })],
        }),
      },
      properties: {
        page: {
          size: { width: 11906, height: 16838 },
          // 하단 여백은 쪽번호보다 커야 한다. 쪽번호는 footer 708 twips 자리에 찍히고
          // 글자가 위로 928 twips까지 올라온다. bottom이 그보다 작으면 본문이 쪽번호
          // 영역으로 흘러 들어가 둘이 붙는다. 2026-09-05에 bottom이 170이라
          // 대장 7쪽과 영문 이력서 1쪽에서 마지막 줄이 쪽번호에 닿아 있었다.
          // 1080 twips(=54pt)면 어느 산출물에서도 6.5pt 이상 남고 쪽수는 안 늘어난다.
          // 1100 이상으로 올리면 대장이 한 쪽 늘어난다
          margin: { top: 340, bottom: 1080, left: 750, right: 750, footer: 708 },
        },
      },
      children: ch,
    }],
  });
  require("fs").writeFileSync(outPath.replace(/\.docx$/, ".labels.json"),
    JSON.stringify(DRAWN_LABELS, null, 1));
  require("fs").writeFileSync(outPath.replace(/\.docx$/, ".labels-tab.json"),
    JSON.stringify(TAB_LABELS, null, 1));
  require("fs").writeFileSync(outPath.replace(/\.docx$/, ".jobs.json"),
    JSON.stringify(JOB_TITLES, null, 1));
  require("fs").writeFileSync(outPath.replace(/\.docx$/, ".about.json"),
    JSON.stringify(ABOUT_ITEMS, null, 1));
  require("fs").writeFileSync(outPath.replace(/\.docx$/, ".heads.json"),
    JSON.stringify([...new Set(TABLE_HEADS)], null, 1));
  require("fs").writeFileSync(outPath.replace(/\.docx$/, ".highlights.json"), JSON.stringify({ highlights: HIGHLIGHTS, paras: PARAS }, null, 1));
  require("fs").writeFileSync(outPath.replace(/\.docx$/, ".layers.json"), JSON.stringify(LAYERS, null, 1));
  if (Object.keys(TABLES).length) require("fs").writeFileSync(outPath.replace(/\.docx$/, ".tables.json"), JSON.stringify(TABLES, null, 1));
  require("./save").save(doc, outPath, { fieldResults: PLAIN || !!FOOTER_NAME });
}

// 영문, 숫자 뒤 조사는 붙여 쓴다.
// 소스는 같은 날 일괄로 고쳤고, 이 함수는 옛 표기로 이름을 넘기는 옛 판 스크립트의 역량, 항목 이름을 새 표기에 맞출 때 쓴다
const JOSA_RE = new RegExp("(?<=[A-Za-z0-9\\)\\]%+#])[ \\u00a0](에서는|에서의|에서도|에서|에게서|에게|에는|에도|에의|으로서|으로써|으로는|으로도|으로의|으로|로서|로써|로는|로도|로의|로|와는|와의|와도|와|과는|과의|과도|과|이라는|라는|이라고|라고|이라|이며|이고|이자|이나|이든|이다|입니다|이었|였|이지만|이면|은|는|이|가|을|를|의|에|도|만|까지|부터|보다|처럼|마다|만큼|대로|나|인|란|이란)(?=$|[\\s,.\\)\\]:;!?'\"`/…])", "g");
const josaJoin = t => (typeof t === "string" ? t.replace(JOSA_RE, "$1") : t);
module.exports = {
  josaJoin,
  F, INK, BODY, MID, GREY, FAINT, LINE, RTAB, CONTENT_W, NOBORDER,
  Paragraph, TextRun, BorderStyle, AlignmentType, TabStopType, WidthType,
  run, p, sec, cell, grid, grid2, grid3, item, colHead, lbl, dsc, edu, eduSub, li, li2, li3, lab, lr,
  job, proj, render, prose, fsec, fband, fsub, fbul, focusRows, ftable, tcap, fimage, fline, fcards, fquote, setFont, fheader, fhighlights, rich, setTheme, accent2, setLangKo, setFooterLabel, setFooterName, setLabelTab, setPlain, DRAWN_LABELS, TAB_LABELS, JOB_TITLES,
};
