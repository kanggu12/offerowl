# The API

Offerowl has one HTTP API. The panel uses it for everything it does, and the panel never runs a command of its own.
The command line can call the same table in its own process. The code is in `apps/api/`:

| File | What it holds |
|---|---|
| `routes.py` | Every endpoint in one table, with no HTTP in it: `Router.handle(method, path, query, body)` |
| `web.py` | The table behind HTTP, with the safety rules below |
| `client.py` | The same table in this process (`Client().get(...)`, `.post(...)`, `.wait(task)`) |
| `app.py` | The API object: settings, workspace, facts, the agent card, the tasks, and every action |
| `documents.py`, `evidence.py` | The canvas's documents, and the resume model with the evidence of each sentence |
| `fit.py`, `tracker.py`, `studio.py`, `postings.py` | The fit to a posting, the tracker, the interview board, and a posting from a link |
| `workspace.py`, `facts.py`, `tasks.py`, `agent.py`, `standin.py` | Files and undo, facts and the profile, long tasks, the agent card, and the stand-in agent for tests |

The data model is JSON Schema in `core/schema/`: the profile, the job (its card, its plan and its fit) and each
document (the resume as the canvas draws it, the cover letter, the interview board and a typeset edition).
`python3 core/schema/validate.py NAME FILE` checks a file, and `GET /api/v1/schema/NAME` serves a schema.

## Running it

| How | Command |
|---|---|
| With the panel (the usual way) | `python3 apps/panel/server.py` (or `./offerowl panel`): the page and the API on 127.0.0.1:8797 |
| The API alone | `python3 -m apps.api serve --port N`: no page, the same rules |
| One call from a shell, no server | `python3 -m apps.api get /api/v1/state`, `python3 -m apps.api post /api/v1/jobs '{"posting": "..."}'` |
| A file from disk, then read it | `python3 -m apps.api add-file cv.pdf` |
| Wait for a task | `python3 -m apps.api wait tailor:<job>` |

`--data DIR` names another data folder (the default is the app's: `%LOCALAPPDATA%\Offerowl`,
`~/Library/Application Support/Offerowl` or `~/.local/share/offerowl`).

## Answers

- A read answers with JSON, except the files: PDFs, page pictures and the calendar file.
- A write answers `{"ok": true, ...}` with the new state of everything under `"state"`, so the panel redraws from one
  answer. Add `?state=0` to leave the state out. The in-process client leaves it out unless asked.
- A refusal answers `{"error": "bad_request", "what": "<check>"}` with status 400. `what` names the rule:
  `posting`, `job`, `sentence`, `locked`, `unsupported:<n>`, `not_built`, `bad_link` and the rest below.
- An unknown path answers 404 `{"error": "not_found"}`.
- A bug answers 500 `{"error": "unexpected"}`. Its trace goes to the log, never to the answer.
- Long work runs as a task. The write answers at once with `"started"`, and `state.tasks[<key>]` follows it:
  `{state: running | done | error, step, result, error: {code}}`.

## Safety

- The server listens on 127.0.0.1 only.
- It answers only when the `Host` header names this PC and its port, which stops DNS rebinding.
- A write needs a JSON body (`Content-Type: application/json`). From a browser it also needs an `Origin` of the page
  itself, so a form or another site's page cannot write.
- A file upload needs `Content-Type: application/octet-stream` and an `X-File-Name` header. A browser must ask first
  (a CORS preflight) before it can send that, and the server never says yes.
- Job ids, sentence ids and file names are checked against fixed patterns before they touch the disk.
- A link is fetched only when it is http or https and every address of its name is on the public internet. The time is
  limited, the size is capped, and only the page's text is kept.

## Reads (GET)

| Path | Answer |
|---|---|
| `/api/v1/health` (also `/health`) | `{"ok": true, "app": "offerowl", "api": 1}` |
| `/api/v1/state` | Everything the panel draws: settings, the agent card and the day's calls (`agent_calls`), materials, facts, details, problems, jobs with their fit summary and editions, the job in view, tasks, the finished runs (`runs`), undo, due reminders |
| `/api/v1/agent?refresh=1` | The agent card, read again |
| `/api/v1/profile` | `{profile, problems, schema}`: the profile built from the kept facts, what stops a resume, and its schema problems |
| `/api/v1/facts` | Every fact with its state (kept, dropped, to confirm), its quote and the name of its file |
| `/api/v1/documents/resume?lang=ko&theme=navy&job=<job>` | The resume as the canvas draws it (`documents/resume.schema.json`): blocks in print order, and per sentence its text, state (`ok`, `typed`, `edited`, `unsupported`), lock, issues and evidence (quote, where, file). With a job, its plan orders the skills and projects |
| `/api/v1/documents/cover?job=<job>&lang=ko` | The cover letter's paragraphs with each sentence's evidence, or `{"state": "none"}` before it is drafted |
| `/api/v1/jobs` | Every job |
| `/api/v1/jobs/<job>` | One job with its posting |
| `/api/v1/jobs/<job>/fit` | The fit (`job.schema.json#/$defs/fit`): a score from 0 to 100, each posting line rated strong, weak or none with the evidence that covers it, and the gaps. Worked out by words, with no model |
| `/api/v1/jobs/<job>/interview?lang=ko` | The interview board (`documents/interview.schema.json`): the question map by category, the script cards with English first and the translation below, and the links to the kit's search view, practice mode and cue cards |
| `/api/v1/workspace/backup` | The whole workspace as one zip file to save |
| `/api/v1/jobs/<job>/deck/<lang>?theme=` | The deck as it will print, for the canvas's frame: `{html, slides}`, or `{missing}` when it cannot be drawn yet. The page holds its pictures and runs no script. Nothing stays in the engine's folder |
| `/api/v1/jobs/<job>/files/<lang>/<name>` | A typeset edition's file: `resume.pdf`, `deck.pdf`, `cover.pdf`, `preview/r-1.png` (resume), `preview/d-1.png` (deck), `preview/c-1.png` (cover letter). The earlier `/doc/<job>/<lang>/<name>` still answers |
| `/api/v1/tracker` | `{stages, jobs, timeline, due}`: the board's columns, every card, every dated step in order, and the reminders due now |
| `/api/v1/reminders/due` | The reminders that are due and not done (the desktop app can ask this to show them) |
| `/api/v1/reminders.ics` | Every open reminder as an iCalendar file |
| `/api/v1/history` | The undo steps, newest first: `{n, t, label}` |
| `/api/v1/schema/<name>` | A schema: `profile`, `job`, `plan`, `fit`, `resume`, `cover`, `interview`, `edition` |

## Writes (POST)

| Path | Body | What it does |
|---|---|---|
| `/api/v1/autopilot` | `{ids, paths, posting, url, theme, max_pages}` or `{again: job}` | `max_pages` is 1 to 7. One run from files to finished documents (task `autopilot`, apps/api/autopilot.py): the uploaded `ids` and the files under `paths`, read, kept, written, translated, typeset, and copied to the Desktop; with a posting, its job, the cover letter and ten interview scripts. A posting alone tailors the facts already kept. `again` makes one edition's PDFs once more; `job` makes the documents of a job already added. While a run goes, a new one waits for it (`queued: true`), and several that wait are merged (their files together, the newer posting). Answers the files found, those skipped and an estimate of calls and minutes. The finished run's `result` names the editions it made (`langs`), the files on the Desktop and `stopped` |
| `/api/v1/style` | `{name, pack}` | A person's own style pack, checked, kept in the workspace's `style/` folder and chosen. Answers `{style}` |
| `/api/v1/photo` | the picture's raw bytes (`application/octet-stream`, `X-File-Name`) | The resume's photo, a JPEG or a PNG by its bytes, kept as `profile/photo.jpg` or `.png` and put on the resume. `GET` answers the picture |
| `/api/v1/photo/remove` | `{}` | The photo taken away (settings `{photo: false}` only takes it off the resume) |
| `/api/v1/jobs/questions` | `{job, questions: [{text, limit, unit}]}` | A job's application questions in order (at most 12; `unit` is `chars` or `words`); an unchanged question keeps its answer |
| `/api/v1/jobs/questions/write` | `{job, ids?}` | Their answers by the agent (task `answers:<job>`), every one or those named |
| `/api/v1/jobs/questions/edit` | `{job, id, answer}` | The person's own words for one answer, checked as a drafted one is |
| `/api/v1/jobs/questions/export` | `{job}` | The questions and answers as one text file on the Desktop; refused (`answers_need_attention`) while one has a problem |
| `/api/v1/interview/scenes?job=<id>` | a scene file's raw bytes | Interview scenes written before into the job's kit; refused (`not_scenes`) when it holds none. Answers `{scenes, file}` |
| `/api/v1/autopilot/stop` | `{}` | Stops the run after the step in progress (checked between steps and between the pieces the agent reads), and drops what was waiting. A request sent after the stop runs |
| `/api/v1/materials` | the raw file, with `X-File-Name` | Keeps a file in the workspace. Then read it with `/materials/read` |
| `/api/v1/materials/read` | `{ids: [...]}` | Reads the files (task `ingest`). A profile file is read as it is; any other file goes to the agent |
| `/api/v1/materials/remove` | `{id}` | Takes a file and its facts out (undoable) |
| `/api/v1/example` | `{}` | Adds the fictional example person and reads it: Make's "Try an example", which then keeps its facts |
| `/api/v1/facts/decide` | `{cid, action: keep\|drop\|edit\|reset, fields}` | One fact kept, dropped, edited or put back |
| `/api/v1/facts/keep-all` | `{}` | Keeps every fact still to confirm |
| `/api/v1/facts/add` | `{kind, org, period, title, statement}` | A fact typed by the person |
| `/api/v1/details` | `{fields: {name, email, ...}}` | The person's own fields. Typing in one field is one undo step per pause |
| `/api/v1/sentences/edit` | `{sid, text, lang}` | A sentence's new words, written into the fact it rests on. The answer's `sentence.state` says whether the evidence still covers it |
| `/api/v1/sentences/lock` | `{sid, locked, lang, job}` | Locks a sentence against Edit and Regenerate, or unlocks it. A new draft keeps a locked sentence's words |
| `/api/v1/sentences/regenerate` | `{sid, lang}` | New words from the sentence's evidence alone, from the agent and checked like every draft (task `regen:<sid>`) |
| `/api/v1/undo` | `{}` | Takes back the last change |
| `/api/v1/history/undo` | `{steps: n}` | Takes back the last n changes |
| `/api/v1/jobs` | `{posting}` or `{url}`, with `company` and `role` optional | A job from a pasted posting or a link. With neither `company` nor `role`, both are read from the posting, and so are any application questions it lists. Its analysis starts at once (task `analyze:<job>`): the agent's, or the fit by words without one |
| `/api/v1/jobs/select` | `{job}` | The job in view |
| `/api/v1/jobs/analyze` | `{job}` | Analyzes the posting again |
| `/api/v1/jobs/tailor` | `{job, lang, theme, maxPages, cover, typeset}` | One action for all three documents (task `tailor:<job>`, with `parts`): the resume ordered for the job, the cover letter drafted from the same plan, the interview kit's question map, and with an agent a few scripts. `typeset` also makes the PDFs |
| `/api/v1/jobs/build` | `{job, lang, theme, maxPages, cover}` | `maxPages` is 1 to 7. The typeset PDFs and their page pictures (task `build:<job>`; renders in the container for now) |
| `/api/v1/jobs/export` | `{job, lang}` | Copies the PDFs to the Desktop (the Word and text files too with settings `export_extras`), each read back: its pages, and a title and an author of its own. Refused with `unsupported:<n>` while a sentence has no evidence, `checks_failed` when the build's checks found problems, `changed` when a PDF differs from the one checked, `copy_unreadable` when a copy does not read back |
| `/api/v1/jobs/write` | `{job, lang}` | Starts task `write:<job>`: the agent writes the resume's sentences from the evidence, for the job's posting, or for no job with `-general`. Every sentence cites its evidence, and locked sentences keep their words |
| `/api/v1/workspace/restore` | the backup as the raw body, sent like a material | A backup in the workspace's place, refused while a task runs. The workspace as it was stays in a folder beside it, named in `kept` |
| `/api/v1/jobs/figures` | `{job, lang}` | Starts task `figures:<job>`: the agent draws figures for each printed project from its evidence. Every number and name is checked, and a figure that fails twice is left out. Refused with `needs_draft` before the resume is written |
| `/api/v1/jobs/lock` | `{job, lang}` | Freezes what was submitted: exact copies and their hashes. Refused like the export |
| `/api/v1/jobs/remove` | `{job}` | Takes the job off the board (undoable) |
| `/api/v1/tracker/edit` | `{job, stage, date, next, result, company, role}` | A card moved or edited |
| `/api/v1/tracker/next` | `{job}` | A card moved one column on |
| `/api/v1/reminders` | `{job, at, text}`, or `{job, id, done}` or `{job, id, remove: true}` | Adds a reminder (`at` is `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM`), marks it done, or removes it |
| `/api/v1/interview/kit` | `{job, lang}` | Makes the job's interview kit folder and its question map, with no model |
| `/api/v1/interview/scripts` | `{job, lang}` | Writes the next 10 scripts, the likeliest questions first (task `scripts:<job>`, with `done` and `total`) |
| `/api/v1/interview/start` | `{job}` | Serves the kit's search view for the job on its own port, in this process |
| `/api/v1/translate` | `{job}` | The English profile for English editions (task `translate`, needs the agent). When the job's resume draft holds English, only what the draft does not hold is translated, and the profile is marked partial |
| `/api/v1/engine/setup` | `{}` | Installs the typesetting libraries (task `setup`, the one step that uses the network) |
| `/api/v1/settings` | `{lang, theme, backend, agent, llm_url, llm_model}` | The settings. `backend` is `auto`, `claude-code`, `codex`, `openai-compat` or `none`. `agent` is the switch: `off`, or `on` to go back to the backend chosen before. `OFFEROWL_LLM`, `OFFEROWL_LLM_URL` and `OFFEROWL_LLM_MODEL`, set when Offerowl starts, win over saved settings until the menu changes them |
| `/api/v1/onboarding` | `{step, done}` | A record of where a first look stands, kept with the workspace for older pages |
| `/api/v1/agent/login` | `{}` | Starts the agent CLI's own sign-in, which opens the browser |
| `/api/v1/agent/refresh` | `{}` | Reads the agent card again now |
| `/api/v1/open` | `{what: workspace\|desktop}` | Shows a folder in the file manager. The folder's path never reaches the page |

## What is sent to the agent

| Call | Sent |
|---|---|
| `/materials/read` | The text of each file in parts of up to 12,000 characters; a profile file sends nothing |
| `/jobs` (analysis with an agent), `/jobs/tailor` | The posting (up to 8,000 characters) and the names of the skill groups, strengths and projects; the cover letter's draft sends what src/cover.py sends; the scripts send what src/interview/draft.py sends |
| `/interview/scripts`, and the scripts of `/jobs/tailor` | Once per job, the posting and the resume, for the expected questions; for each script, the passages of your profile, confirmed facts, stories, documents and research that share its question's rare words (up to 18,000 characters) |
| `/sentences/regenerate` | The sentence and its evidence |
| `/translate` | The profile's text fields in Korean, in batches; with a resume draft, only those the draft does not hold |
| Everything else | Nothing. The fit, the question map, the canvas, the tracker and the checks run on this PC |
