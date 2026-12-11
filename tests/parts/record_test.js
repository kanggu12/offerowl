// The record a resume tells and how an edition prints it (profile_loader.js, resume_form.js, layout.js, resume_plain.js): a new
// graduate's internships, projects outside employment and lists in a new graduate's order with no career summary, the kinds of
// work under their own headings, the months of employment with two jobs at once counted once, the date style, the paper, the
// highlight switch, the faint English headings, the grade and honours, the table form's photo cell, and the engineer's
// resume as before. Every person is fictional.
//   node tests/parts/record_test.js     -> one line per failed check, then "record tests: N passed, M failed"
const fs = require("fs");                                                // the scratch folder
const os = require("os");                                                // where it goes
const path = require("path");                                            // fixture paths
const zlib = require("zlib");                                            // a tiny photo
const JSZip = require("jszip");                                          // a Word file is a zip
let pass = 0, fail = 0;                                                  // the counts
function ok(name, good, detail = "") {                                   // one check
  if (good) { pass++; return; }                                          // quiet when it holds
  fail++;                                                                // counted
  console.log(`FAIL ${name}${detail ? ": " + detail : ""}`);             // and said
}
const ROOT = path.join(__dirname, "..", "..");                           // the repository
const GRAD = path.join(__dirname, "fixtures", "new_grad_ko.json");      // the new graduate
const ENGINEER = path.join(ROOT, "examples", "sample_full_ko.json");     // the engineer
const OUT = fs.mkdtempSync(path.join(os.tmpdir(), "owl-record-"));       // layout.js writes here when OFFEROWL_OUT is set
process.env.OFFEROWL_OUT = OUT;                                          // never into output/

const fresh = () => { for (const k of Object.keys(require.cache)) if (k.includes(path.join("src", ""))) delete require.cache[k]; };   // modules that keep state, loaded anew
// one edition in a fresh process state: its Word body and the sidecar the checks read (section order, highlights)
async function build(cfg, profile = GRAD) {
  fresh();
  const form = require("../../src/resume_form");                         // the form under test
  await form(profile, { lang: "ko", ...cfg });                           // writes <out>.docx into OUT
  for (let i = 0; i < 50 && !fs.existsSync(path.join(OUT, cfg.out + ".docx")); i++) await new Promise(r => setTimeout(r, 100));   // the packer is done
  const zip = await JSZip.loadAsync(fs.readFileSync(path.join(OUT, cfg.out + ".docx")));   // the Word file
  const body = await zip.file("word/document.xml").async("string");      // its body
  const side = JSON.parse(fs.readFileSync(path.join(OUT, cfg.out + ".highlights.json"), "utf-8"));   // what the form set
  return { body, sections: side.parts.sections, highlights: side.highlights };
}
function png(w, h) {                                                     // a grey PNG for the photo cell
  const table = [...Array(256)].map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
  const crc = b => { let x = 0xffffffff; for (const v of b) x = table[(x ^ v) & 0xff] ^ (x >>> 8); return (x ^ 0xffffffff) >>> 0; };
  const chunk = (type, data) => { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]);
    const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([len, td, c]); };
  const head = Buffer.alloc(13); head.writeUInt32BE(w, 0); head.writeUInt32BE(h, 4); head[8] = 8; head[9] = 0;
  const raw = Buffer.alloc((w + 1) * h, 0x99); for (let y = 0; y < h; y++) raw[y * (w + 1)] = 0;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", head), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}

(async () => {
  // the loader
  fresh();
  const G = require("../../src/profile_loader");
  const grad = G.load(GRAD, "ko", {});                                   // the new graduate
  ok("an internship is a role of its own type", grad.roles.every(r => r.type === "intern"), JSON.stringify(grad.roles.map(r => r.type)));
  ok("a new graduate holds no full-time job", grad.fullTime === false);
  ok("an internship's time is not printed or counted", grad.roles.every(r => !r.tenure) && grad.totalMonths === 0, `${grad.total} ${grad.totalMonths}`);
  ok("a role made from a project's fact has its projects' span", grad.roles.find(r => r.org === "다온출판").period === "2024.12 ~ 2025.01", grad.roles.find(r => r.org === "다온출판").period);
  ok("a capstone is a project outside employment", grad.projects.length === 1 && grad.projects[0].context === "한빛대학교" && grad.projects[0].id === "projects-1");
  ok("the grade and honours are read", grad.education[0].gpa === "3.8/4.5" && grad.education[0].honors === "우등 졸업");
  ok("an edition that leaves the service out has none", G.load(GRAD, "ko", { service: false }).service === null && grad.service.label === "육군 병장 만기전역");
  const changer = JSON.parse(fs.readFileSync(GRAD, "utf-8"));             // a career changer: a teacher who tutored at the same time
  changer.roles = [{ org: "Maple Middle School", title: "Teacher", start: "2018.03", end: "2024.12" }, { org: "Northside Tutoring", type: "part-time", title: "Tutor", start: "2020.01", end: "2021.12" },
    { org: "City Library", type: "volunteer", title: "Reading volunteer", start: "2016.01", end: "2017.12" }];
  const cf = path.join(OUT, "changer.json"); fs.writeFileSync(cf, JSON.stringify(changer));
  const ch = G.load(cf, "en", { dateStyle: "Mar 2022" });                // read for an English edition
  ok("two jobs held at once are counted once", ch.totalMonths === 82, String(ch.totalMonths));   // 2018.03 to 2024.12; the tutoring inside it, the volunteering not at all
  ok("volunteering has no tenure", !ch.roles.find(r => r.type === "volunteer").tenure);
  const teacher = ch.roles.find(r => r.org === "Maple Middle School");   // the job itself
  ok("the English date style", teacher.period === "Mar 2018 - Dec 2024", teacher.period);
  const eng = G.load(ENGINEER, "ko", {});                                 // the engineer
  ok("the engineer's total is as before", eng.totalMonths === 114 && eng.total === "9년 6개월" && eng.fullTime, `${eng.totalMonths} ${eng.total}`);

  // the typeset resume
  const table = await build({ out: "grad_table", form: "table", highlight: "none", headsEn: false });
  ok("a new graduate's table form opens with the education, then the work, projects and lists", JSON.stringify(table.sections) ===
    JSON.stringify(["학력사항", "인턴 경험", "프로젝트", "대외활동", "어학", "병역사항", "보유 역량", "자기소개", "지원 동기"]), JSON.stringify(table.sections));
  ok("no career summary and no total", !table.body.includes("경력요약") && !table.body.includes("총경력"));
  ok("highlight none prints no marked phrase and no fill", table.highlights.length === 0 && !table.body.includes("FFF0A0"));
  ok("the grade and honours under the degree", table.body.includes("학점 3.8/4.5, 우등 졸업"));
  const detailed = await build({ out: "grad_detailed", highlight: "bold", paper: "letter" });
  ok("the faint English headings by default when the job says nothing", detailed.body.includes("INTERNSHIPS") && detailed.body.includes("PROJECTS"));
  ok("headsEn false leaves them out", !table.body.includes("EDUCATION") && !table.body.includes("INTERNSHIPS"));
  ok("highlight bold prints the phrase in bold without a fill", detailed.highlights.length === 1 && !detailed.body.includes("FFF0A0"));
  ok("Letter paper", /<w:pgSz w:w="12240" w:h="15840"/.test(detailed.body) && /w:left="917"/.test(detailed.body));
  ok("a project's line names where it was done", detailed.body.includes("지역 카페 SNS 캠페인 캡스톤 (한빛대학교, 2025.09 ~ 2025.12)"));
  const noMotive = await build({ out: "grad_nomotive", motivationPart: false });
  ok("motivationPart false leaves the motivation out and keeps the about-me", noMotive.sections.includes("자기소개") && !noMotive.sections.includes("지원 동기"));
  fs.writeFileSync(path.join(OUT, "face.png"), png(30, 40));
  const photo = await build({ out: "grad_photo", form: "table", photo: { file: path.join(OUT, "face.png") } });
  ok("the table form's photo cell spans the personal table", (photo.body.match(/<w:drawing>/g) || []).length === 1 && /w:vMerge w:val="restart"/.test(photo.body));
  ok("no photo, no photo cell", !table.body.includes("<w:drawing>"));
  const engineer = await build({ out: "eng" }, ENGINEER);
  ok("the engineer's resume keeps its order, with Skills named as every field names it", JSON.stringify(engineer.sections) ===
    JSON.stringify(["개요", "경력요약", "학력사항", "핵심역량", "보유 역량", "상세경력사항", "기타사항", "자기소개", "지원 동기"]), JSON.stringify(engineer.sections));
  ok("the engineer's highlights stay yellow when the job says nothing", engineer.highlights.length > 0 && engineer.body.includes("FFF0A0"));
  ok("no Technical Skills anywhere", !engineer.body.includes("TECHNICAL SKILLS") && !engineer.body.includes("보유기술"));

  // the plain words for job sites
  fresh();
  const P = require("../../src/resume_plain");
  const G2 = require("../../src/profile_loader");
  const lines = P.linesOf(G2.load(GRAD, "ko", {}), {});
  const heads = lines.filter(l => l[0] === "head").map(l => l[1]);       // its headings
  ok("plain words: no experience heading over no job, the education first", heads[0] === "학력" && !heads.includes("경력") && heads.includes("인턴 경험") && heads.includes("프로젝트"), JSON.stringify(heads));
  const none = P.linesOf({ lang: "en", person: { name: "A", email: "a@example.com" }, summary: {}, roles: [], skills: [], education: [{ school: "S", period: "2020" }] }, {}).map(l => l[1]);
  ok("plain words: a record with no role has no Experience heading", !none.includes("Experience"), JSON.stringify(none));
  console.log(`record tests: ${pass} passed, ${fail} failed`);           // the summary line
  fs.rmSync(OUT, { recursive: true, force: true });                      // the scratch folder goes
  process.exit(fail ? 1 : 0);                                            // for the runner
})();
