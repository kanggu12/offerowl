// 색 묶음 로더 한 곳(docx, 덱, 그림이 색 묶음 파일을 따로 읽어 같은 파일에 셋이 다르게 죽었다).
// 내장 묶음 src/themes.json에 RESUME_THEME_FILE의 묶음을 더하거나 덮는다. 값 앞의 '#' 은 뗀다. 필수 칸이 빠졌거나
// 모르는 묶음 이름이면 무엇이 문제인지 적어 멈춘다. layout.js(이력서), portfolio/deck.js(덱)가 쓴다. 그림(infographic.py)은 같은 규칙을 파이썬으로
const fs = require("fs"); // 파일

const REQUIRED = ["nameFill", "nameText", "sec", "rule", "band", "bandText", "head", "headText", "key", "acc"]; // 이력서가 쓰는 칸
const HEX = /^[0-9A-Fa-f]{6}$/; // 색 값 꼴

function clean(name, t) {
  if (!t || typeof t !== "object") throw new Error(`색 묶음 '${name}' 이 객체가 아니다`);
  const out = {};
  for (const [k, v] of Object.entries(t)) {
    if (k.startsWith("_")) continue;                                  // 주석 칸
    const x = String(v).replace(/^#/, "").toUpperCase();              // '#1D5C63' 도 받는다
    if (!HEX.test(x)) throw new Error(`색 묶음 '${name}' 의 ${k} 값이 색이 아니다: ${v}`);
    out[k] = x;
  }
  const miss = REQUIRED.filter(k => !out[k]);
  if (miss.length) throw new Error(`색 묶음 '${name}' 에 빠진 칸: ${miss.join(", ")}`);
  return out;
}

function load() {
  const base = require("./themes.json");
  const user = process.env.RESUME_THEME_FILE ? JSON.parse(fs.readFileSync(process.env.RESUME_THEME_FILE, "utf-8")) : {};
  const all = {};
  for (const [k, v] of Object.entries({ ...base, ...user })) if (!k.startsWith("_")) all[k] = clean(k, v);
  return all;
}

const THEMES = load();
// 이름으로 묶음 하나. 모르면 고를 수 있는 이름을 적어 멈춘다
function theme(name) {
  if (!THEMES[name]) throw new Error(`모르는 색 묶음 '${name}' (고를 수 있는 것: ${Object.keys(THEMES).join(", ")})`);
  return THEMES[name];
}

module.exports = { THEMES, theme, fromFile: !!process.env.RESUME_THEME_FILE };
