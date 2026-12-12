// Reads the text of pictures with the recognition macOS ships (the Vision framework), for a Mac with no tesseract.
// Usage: osascript -l JavaScript macocr.js <text|rows> <file:// address of a picture>...
// Prints a JSON list with one text a picture, "" for one it could not read. Addresses in and JSON out are plain ASCII, so a
// Hangul file name and a Hangul line pass whatever language the terminal, or the app with none, is set to.
ObjC.import("Vision");                                                    // also brings Foundation, for NSURL

const WANTED = ["ko-KR", "en-US"];                                        // Korean first: it reads Latin letters between Hangul

function languages(req) {                                                 // the ones this macOS reads: Korean came with macOS 13
  try {
    const has = ObjC.deepUnwrap(req.supportedRecognitionLanguagesAndReturnError(null)) || [];
    return WANTED.filter((l) => has.includes(l));
  } catch (e) {                                                           // an older macOS has no such question
    return [];
  }
}

// The lines of a form from the top down, what stands side by side on one line: a question's limit at the right end of its
// row belongs to it. Vision's own order follows the blocks of a page, which is what a resume's columns need.
function inRows(found) {
  const rows = [];
  for (const f of [...found].sort((a, b) => b.y - a.y)) {                 // Vision measures from the bottom: the highest first
    const row = rows[rows.length - 1];
    if (row && Math.abs(row[0].y - f.y) < Math.min(row[0].h, f.h) / 2) row.push(f);   // its middle within half a line: the same row
    else rows.push([f]);
  }
  return rows.map((row) => row.sort((a, b) => a.x - b.x).map((f) => f.text).join(" "));
}

function read(address, rows) {                                            // one picture's text
  const req = $.VNRecognizeTextRequest.alloc.init;
  req.recognitionLevel = 0;                                               // accurate, not fast
  req.usesLanguageCorrection = true;
  const langs = languages(req);
  if (langs.length) req.recognitionLanguages = $(langs);                  // else the system's own choice
  const handler = $.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.URLWithString(address), $({}));
  if (!handler.performRequestsError($([req]), null)) return "";           // not a picture, or one it could not open
  const found = [];
  for (let i = 0; i < req.results.count; i++) {
    const one = req.results.objectAtIndex(i);
    const line = { text: ObjC.unwrap(one.topCandidates(1).objectAtIndex(0).string) };
    try {                                                                 // where it stands, in parts of the picture's width and height
      const box = one.boundingBox;
      Object.assign(line, { x: box.origin.x, y: box.origin.y + box.size.height / 2, h: box.size.height });
    } catch (e) { /* no place given: the words still count */ }
    found.push(line);
  }
  const placed = found.every((f) => Number.isFinite(f.x) && Number.isFinite(f.y) && Number.isFinite(f.h));   // rows need every line's place
  return (rows && placed ? inRows(found) : found.map((f) => f.text)).join("\n");
}

function run(argv) {                                                      // osascript calls this with the arguments, and prints what it returns
  const texts = argv.slice(1).map((address) => {
    try { return read(address, argv[0] === "rows"); } catch (e) { return ""; }   // one bad picture never costs the others
  });
  return JSON.stringify(texts).replace(/[^\x00-\x7f]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));
}
