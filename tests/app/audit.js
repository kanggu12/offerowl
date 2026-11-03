// The panel's layout audit, run in the page (tests/app/walk.py): it measures what the eye misses and reports it as
// counts, so a screenshot is never the only proof.
//   overflow   a line of text outside its own box or cut by a box that does not scroll; the page wider than the window
//   truncated  text cut short with an ellipsis (it hides words)
//   overlap    two lines of text from different elements on top of each other
//   markup     raw marks or placeholders on screen: ==, **, tags, entities, {name}, undefined, NaN, null
//   paths      file paths or commands on screen (the panel promises neither); the person's own file names are allowed
// The argument lists the names the person gave their files.
(allowedNames) => {                                                                 // page.evaluate passes the allowed names in
  const out = { overflow: [], truncated: [], overlap: [], markup: [], paths: [], texts: 0 };      // findings and how much was looked at
  const vw = document.documentElement.clientWidth, vh = document.documentElement.clientHeight;  // the window
  const desc = (el) => {                                                            // a short name for an element
    // the id and the first two classes (an SVG's className is not a string)
    const id = el.id ? "#" + el.id : "", cls = el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : "";
    return `${el.tagName.toLowerCase()}${id}${cls} "${(el.textContent || "").trim().slice(0, 40)}"`;  // tag, id, classes and the start of its text
  };
  // a sideways scrollbar on the whole page
  if (document.documentElement.scrollWidth > vw + 1) out.overflow.push({ what: "page wider than the window", px: document.documentElement.scrollWidth - vw });
  const visible = (el) => {                                                         // drawn and not hidden by a parent
    for (let a = el; a && a !== document.body; a = a.parentElement) {               // the element and each parent up to the body
      const cs = getComputedStyle(a);                                               // the styles in effect, inline or not
      if (cs.display === "none" || cs.visibility === "hidden" || Number(cs.opacity) === 0) return false;  // hidden by this box or one above it
    }
    return true;                                                                    // nothing on the way up hides it
  };
  const shown = (r, el) => {                                                        // the part of a line that is drawn: inside every box that cuts or scrolls
    let x0 = r.left, y0 = r.top, x1 = r.right, y1 = r.bottom;                       // start from the whole line
    for (let a = el.parentElement; a && a !== document.documentElement; a = a.parentElement) {  // every box around it
      const cs = getComputedStyle(a);                                               // how this box treats what spills
      if (cs.overflowX === "visible" && cs.overflowY === "visible") continue;      // this box lets it out
      const ar = a.getBoundingClientRect();                                         // the cutting box on screen
      x0 = Math.max(x0, ar.left); y0 = Math.max(y0, ar.top); x1 = Math.min(x1, ar.right); y1 = Math.min(y1, ar.bottom);  // keep only the part inside it
    }
    x0 = Math.max(x0, 0); y0 = Math.max(y0, 0); x1 = Math.min(x1, vw); y1 = Math.min(y1, vh);  // and inside the window
    return x1 - x0 > 1 && y1 - y0 > 1 ? { left: x0, top: y0, right: x1, bottom: y1 } : null;  // null: scrolled away
  };
  const rects = [];                                                                 // every line of text that is drawn: [rect, element]
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);    // text nodes only, in page order
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {                      // each text node
    if (!n.nodeValue.trim()) continue;                                              // whitespace between tags is not text
    const el = n.parentElement;                                                     // the element that lays it out
    if (!el || ["SCRIPT", "STYLE", "OPTION"].includes(el.tagName) || !visible(el)) continue;  // code, menu items and hidden text are skipped
    const range = document.createRange(); range.selectNodeContents(n);              // a range gives one rectangle per line
    const own = el.getBoundingClientRect();                                         // its element's box
    const lines = new Set([...range.getClientRects()].filter((r) => r.width > 1).map((r) => Math.round(r.top)));  // the lines it takes
    const word = n.nodeValue.trim();                                                // one word: no space inside
    // a short word on two lines was squeezed; addresses and paths may wrap
    if (lines.size > 1 && !/\s/.test(word) && word.length < 40 && !/[@/.]/.test(word)) out.overflow.push({ what: "a word broken across lines", el: desc(el) });
    for (const r of range.getClientRects()) {                                       // each line of it
      if (r.width < 1 || r.height < 1) continue;                                    // empty boxes at line ends
      out.texts++;                                                                  // how much was looked at, in lines
      const vis = shown(r, el);                                                     // what of it is on screen
      if (vis) rects.push([vis, el]);                                               // kept for the overlap check
      // spilling out of its own element's box
      if (r.right > own.right + 1.5 || r.left < own.left - 1.5) out.overflow.push({ what: "text outside its box", el: desc(el), px: Math.round(Math.max(r.right - own.right, own.left - r.left)) });
      for (let a = el; a && a !== document.documentElement; a = a.parentElement) { // boxes that cut what spills
        const cs = getComputedStyle(a);                                             // how this box treats what spills
        const clipX = /hidden|clip/.test(cs.overflowX), clipY = /hidden|clip/.test(cs.overflowY);  // which directions this box cuts
        if (!clipX && !clipY) continue;                                             // scrollers and visible boxes do not cut
        const ar = a.getBoundingClientRect();                                       // the cutting box on screen
        if (clipX && (r.right > ar.right + 1 || r.left < ar.left - 1)) {            // the line runs past its sides
          // with an ellipsis the cut is truncation, without one plain overflow
          (cs.textOverflow === "ellipsis" || getComputedStyle(el).textOverflow === "ellipsis" ? out.truncated : out.overflow)
            .push({ what: "cut across", el: desc(el), by: desc(a) });               // which box cut it
          break;                                                                    // one finding per line is enough
        }
        if (clipY && (r.bottom > ar.bottom + 1 || r.top < ar.top - 1) && a !== document.body) {  // past its top or bottom; the body only scrolls
          out.overflow.push({ what: "cut below", el: desc(el), by: desc(a) });      // a line hidden under the box's edge
          break;                                                                    // one finding per line is enough
        }
      }
    }
  }
  for (const el of document.querySelectorAll("*")) {                                // ellipsis that is in effect
    const cs = getComputedStyle(el);                                                // whether it asks for an ellipsis
    // the text is wider than its box, so the dots show
    if (cs.textOverflow === "ellipsis" && el.scrollWidth > el.clientWidth + 1 && visible(el)) out.truncated.push({ what: "ellipsis", el: desc(el) });
  }
  rects.sort((a, b) => a[0].top - b[0].top);                                        // overlap: lines that share space
  for (let i = 0; i < rects.length; i++) {                                          // each line against the lines below it
    const [a, ea] = rects[i];                                                       // the upper line and its element
    for (let j = i + 1; j < rects.length && rects[j][0].top < a.bottom - 2; j++) {  // sorted by top: stop once lines start below it
      const [b, eb] = rects[j];                                                     // the lower line and its element
      if (ea === eb || ea.contains(eb) || eb.contains(ea)) continue;                // one element's own lines
      // the shared rectangle's width and height
      const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (w > 2 && h > 2) out.overlap.push({ a: desc(ea), b: desc(eb), w: Math.round(w), h: Math.round(h) });  // more than a touching edge
    }
  }
  const text = document.body.innerText;                                             // what a person reads
  const near = (i) => text.slice(Math.max(0, i - 30), i + 30).replace(/\s+/g, " ");  // the words around a finding, on one line
  // each kind of raw mark or placeholder, with its name
  for (const [re, what] of [[/==\S|\S==/, "=="], [/\*\*\S/, "**"], [/<\/?[a-z][a-z0-9]*[\s>/]/i, "a tag"], [/&(?:[a-z]+|#\d+);/i, "an entity"],
                            [/\{[a-z_]+(?:\|[^}]*)?\}/i, "a placeholder"], [/\bundefined\b|\bNaN\b|\[object /, "a script value"], [/\bnull\b/, "null"]]) {
    const m = text.match(re); if (m) out.markup.push({ what, at: near(m.index) });  // the first match of each kind is enough
  }
  let scrubbed = text;                                                              // the person's own file names are fine
  for (const name of allowedNames || []) scrubbed = scrubbed.split(name).join("");  // cut out, so they never count as paths
  // Unix and Windows paths, commands, code files and setting names
  for (const [re, what] of [[/(?:^|[\s(])(?:\/(?:root|home|tmp|usr|mnt|var|Users|opt)\/|[A-Za-z]:\\|~\/)/m, "a path"],
                            [/\b(?:python3? [\w./-]+|docker (?:compose|run|build|ps)|npm (?:ci|install|run)|npx [\w@/-]+|pip3? install|bash [\w./-]+)|(?:^|\s)\.\/[\w-]+|\bofferowl (?:panel|build|ingest|init|selftest)\b/m, "a command"],
                            [/\b[\w-]+\.(?:py|js|sh|jsonl)\b/, "a code file"], [/\bOFFEROWL_[A-Z_]+|\bRESUME_[A-Z_]+/, "a setting name"]]) {
    // the first match of each kind, with the words around it
    const m = scrubbed.match(re); if (m) out.paths.push({ what, at: scrubbed.slice(Math.max(0, m.index - 30), m.index + 30).replace(/\s+/g, " ") });
  }
  return out;                                                                       // walk.py counts each list
}
