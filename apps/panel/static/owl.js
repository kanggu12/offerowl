// Offerowl's panel, the owl at its desk: the logo's own owl (its ears, its white brows, its yellow eyes) sitting at a
// desk late at night, a laptop open in front of it, a lamp on its left whose light falls across the desk, a mug on its
// right. It sits at the head of Make, where a view waits for its numbers, and where a list is empty. It blinks now and
// then; while something is being made its eyes read the screen and glow (html[data-working], core.js); after dark the
// lamp burns brighter (html[data-hour]). Drawn from fixed shapes written here, never from data.
"use strict";                                                                       // catches undeclared names and silent writes early

const OWL_DESK = [                                                                  // one scene, 168 x 100, the desk's edge at y 92
  '<defs><linearGradient id="od-cone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffc36a" stop-opacity=".62"/>',
  '<stop offset="1" stop-color="#ffc36a" stop-opacity="0"/></linearGradient>',
  '<radialGradient id="od-screen" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#d7e8ff" stop-opacity=".55"/><stop offset="1" stop-color="#d7e8ff" stop-opacity="0"/></radialGradient></defs>',
  '<path class="od-cone" d="M29 35 L45 31 L132 92 L4 92 Z" fill="url(#od-cone)"/>',                 // the lamp's light on the desk
  '<g class="od-lamp"><rect x="11" y="89" width="22" height="3" rx="1"/><path d="M22 89 L15 58 L29 31"/>',   // its foot and its arm
  '<path class="od-shade" d="M23 24 L40 19 L46 32 L28 37 Z"/></g>',                                    // its shade, tilted to the desk
  '<g class="od-owl">',                                                               // the owl: the logo's shapes, a body under its head
  '<rect class="od-body" x="66" y="52" width="44" height="40" rx="13"/>',
  '<g transform="translate(57.6 3) scale(.95)">',
  '<path class="od-fur" d="M9.5 17.5 L13.2 4.8 L23.5 13 Z M54.5 17.5 L50.8 4.8 L40.5 13 Z"/>',       // its ears
  '<rect class="od-fur" x="7" y="11" width="50" height="46" rx="10.5"/>',                              // its face
  '<path class="od-brow" d="M13.5 19 L29.4 29.6 Q32 31.4 34.6 29.6 L50.5 19"/>',                       // its brows
  '<g class="od-eyes"><circle class="od-eye" cx="20.6" cy="38.6" r="7.6"/><circle class="od-eye" cx="43.4" cy="38.6" r="7.6"/></g>',
  '<g class="od-pupils"><circle cx="21.8" cy="39.4" r="3"/><circle cx="42.2" cy="39.4" r="3"/></g>',   // looking down at the screen
  '<ellipse class="od-glow" cx="32" cy="50" rx="24" ry="9" fill="url(#od-screen)"/>',                 // the screen's light on its face
  '</g></g>',
  '<rect class="od-lid" x="60" y="61" width="56" height="31" rx="2"/>',                               // the laptop's lid, seen from behind
  '<circle class="od-led" cx="88" cy="76.5" r="2.4"/>',                                                // the mark on the lid
  '<rect class="od-base" x="54" y="90" width="68" height="2.6" rx="1"/>',                              // its keyboard on the desk
  '<g class="od-paper" transform="rotate(-9 125 92)"><rect x="119" y="69" width="13" height="23" rx="1"/><path d="M121.5 74h8M121.5 78h8M121.5 82h5.5"/></g>',   // a resume, standing by the laptop
  '<g class="od-mug"><path d="M135 75 h15 v14 a3 3 0 0 1 -3 3 h-9 a3 3 0 0 1 -3 -3 Z"/><path d="M150 79 q6 0 6 4.5 t-6 4.5"/></g>',   // the mug
  '<g class="od-steam"><path d="M139 70 q-3 -4 0 -8 t0 -8"/><path d="M145 70 q-3 -4 0 -8 t0 -8"/></g>',
  '<path class="od-desk" d="M2 92.5 H166"/>',                                         // the desk's edge
].join("");

function owlDesk(opts = {}) {                                                       // the scene as an element: opts.size (sm, md), opts.reading (eyes on the screen)
  const s = document.createElementNS(SVGNS, "svg");                                 // inline, so the page's colours reach it
  s.setAttribute("viewBox", "0 0 168 100");
  s.setAttribute("class", "owl-desk " + (opts.size || "md") + (opts.reading ? " reading" : ""));
  s.setAttribute("aria-hidden", "true");                                            // a picture of the mood; the words beside it say what is going on
  s.setAttribute("focusable", "false");
  s.innerHTML = OWL_DESK;                                                           // fixed markup written above, never data
  return s;
}

function owlHour(d = new Date()) {                                                  // the hour on this PC as people say it: 새벽 2:14, 밤 11:40
  const hh = d.getHours(), mm = String(d.getMinutes()).padStart(2, "0");
  const part = hh < 6 ? "Dawn" : hh < 12 ? "Morning" : hh < 18 ? "Afternoon" : hh < 21 ? "Evening" : "Night";   // the part of the day
  const h12 = hh % 12 === 0 ? 12 : hh % 12;                                        // on a twelve-hour face
  return t(part + " {t}", { t: `${h12}:${mm}` });
}

function untilWords(j) {                                                            // how long until an application's interview, or "" when none is ahead
  const d = (j && j.dates && j.dates.interview) || "";                             // the interview's day, as the board records it
  const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(d);
  if (!m) return "";
  const tm = /(\d{1,2}):(\d{2})/.exec(String(j.next || ""));                        // its hour, when the next step names one
  const at = new Date(+m[1], +m[2] - 1, +m[3], tm ? +tm[1] : 9, tm ? +tm[2] : 0);    // without an hour: the morning of that day
  const left = at - Date.now();                                                     // milliseconds to go
  if (left <= 0) return "";                                                         // passed
  const hours = Math.floor(left / 3600000), mins = Math.floor((left % 3600000) / 60000);
  if (hours >= 48) return t("D-{n}", { n: Math.ceil(left / 86400000) });           // days away
  return hours ? t("{h}h {m}m left", { h: hours, m: mins }) : t("{m}m left", { m: mins });
}

setInterval(() => {                                                                 // the hour and the time left move on without a redraw
  for (const el of document.querySelectorAll(".owl-hour")) el.textContent = owlHour();
  for (const el of document.querySelectorAll("[data-until-job]")) {
    const j = (S && S.jobs || []).find((x) => x.id === el.dataset.untilJob);
    const w = untilWords(j);
    if (el.textContent !== w) el.textContent = w;
  }
}, 30000);
