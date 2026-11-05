# User guide

This guide takes you from the first start to a finished application, in the panel. The pictures show a fictional person.

- [1. Start Offerowl](#1-start-offerowl)
- [2. The first run](#2-the-first-run)
- [3. Your profile](#3-your-profile)
- [4. Add a job](#4-add-a-job)
- [5. Your documents](#5-your-documents)
- [6. Prepare for the interview](#6-prepare-for-the-interview)
- [7. Keep track](#7-keep-track)
- [8. The AI agent](#8-the-ai-agent)
- [9. Your files](#9-your-files)
- [10. Keys, screens and languages](#10-keys-screens-and-languages)
- [11. Troubleshooting](#11-troubleshooting)
- [12. Security and privacy](#12-security-and-privacy)

The other pages: [installing](INSTALL.md), [closed networks](OFFLINE.md), [the command line](USAGE.md), [the architecture](ARCHITECTURE.md), and the details of
[the interview kit](INTERVIEW.md), [the deck](DECK.md), [cover letters](COVER.md), [drafting](WRITING.md) and
[the panel](APP.md).

## 1. Start Offerowl

[INSTALL.md](INSTALL.md) has the four ways to run it. The panel is the same in all of them, at <http://127.0.0.1:8797>. With the
desktop app it opens by itself, and an icon by the clock opens it again or quits.

## 2. The first run

Five steps on one card. None of them asks for a path, a key or a command.

<img alt="The first step of the first run: what Offerowl makes, and that it runs on this PC" src="assets/guide-first-welcome.png" width="560">

1. **Welcome.** What Offerowl makes.
2. **Language.** Korean or English, for the app and the documents at once.
3. **Your AI agent.** Offerowl looks for Claude Code, then Codex.
   - Signed in: one click, **Use Claude Code**.
   - Installed but signed out: **Sign in** opens the CLI's own sign-in page.
   - Missing or off: **Continue without AI**, and the page says what still works.

   <img alt="The agent step with no agent on: a button to continue without AI, and a list of what still works" src="assets/guide-first-agent.png" width="560">

4. **Your files.** Drop old resumes, portfolios, reports and notes (PDF, DOCX, PPTX, text), or choose **Try with an example
   person**. A scanned PDF or a picture needs OCR, which comes with the container, or with Tesseract on your PC. The card says how many facts it found. A profile file is read without any AI. Other files need the agent. A JSON Resume file comes
   in through `offerowl import`.

   <img alt="The files step after reading the example: 31 facts found, with a button to keep them all and show the resume" src="assets/guide-first-files.png" width="560">

5. **Your resume.** **Keep all and show my resume** keeps the facts (one undo takes them back) and opens your resume. **Review them
   first** opens the facts one by one.

**Show the first-run tour**, in the menu at the top right, shows these steps again.

## 3. Your profile

Everything Offerowl writes comes from here.

<img alt="The profile: your details, your files, and the kept facts on notebook paper, each with the source's own words and buttons to edit or drop it" src="assets/guide-profile.png">

- **Your details**: name, contact, headline and introduction, saved as you type.
- **Your files**: each shows how many facts it gave. **Remove** takes it and its facts out, and undo brings them back.
- **Facts**: what each one says, the source's own words, and the file they came from. **Keep**, **Edit** or **Drop** them.
  **Add a fact** takes one in your own words, which then is its own evidence.

Only kept facts reach your documents. A fact that the source does not really say never gets this far: a candidate whose quote is not
in its file is dropped when the file is read.

## 4. Add a job

Open **Jobs**, paste the posting or give its link, and add it. You see at once how your profile fits, worked out on your PC.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/guide-job-fit-dark.png">
  <img alt="A job's fit: a score out of 100, counts of strong, weak and none, and each line of the posting with the evidence that covers it" src="assets/guide-job-fit-light.png">
</picture>

- **The fit** is a score out of 100, then each line of the posting rated strong, weak or none, with the evidence that covers it and
  the tools it names that your profile never shows. It goes by shared words on your PC, with no agent, so in English it can read lower than a
  person would: on the [measured sets](DECISIONS.md), words alone matched a reviewed cover plan on 53% of English lines, and the agent that
  plans the cover letter on 87%. In Korean both reached 79%.
- **Tailor all three** orders the resume for the job, writes its sentences and the cover letter for that posting (these need the agent) and
  makes the interview kit's question map. Each part shows its own state.

## 5. Your documents

Open **Documents**. The canvas shows the document as it will print. At first the resume is the sentences of the facts you kept, in your own
words. With an agent on, **Write the resume** writes all of it from those facts: a headline, an introduction, your projects, your strengths, the
about-me and the motivation. Every sentence cites its evidence, a check stops what the evidence does not back, and the agent gets one try to
fix it before the sentence is dropped. With no job in view it writes your general resume, and a job with no draft of its own uses that one.
If you change a fact afterwards, the canvas says so and marks the sentences that rested on it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/guide-write-offer-dark.png">
  <img alt="The Documents view with an agent on: above the resume, a band offers Write the resume, marked in orange as sent to the agent" src="assets/guide-write-offer-light.png">
</picture>

The deck uses the same sentences: a slide for each printed project, with what you were responsible for on top and what you did and what came of
it as cards. On the **Portfolio deck** tab, **Draw the figures** has the agent draw figures for those slides from each project's evidence, and a
figure that says what the evidence does not is left out. Drawing again replaces the figures today's checks turn down and keeps the rest.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screenshot-dark.png">
  <img alt="A resume on the canvas with one sentence selected, and the inspector on the right showing the source's own words" src="assets/screenshot-light.png">
</picture>

**Click any sentence** of the resume or the letter to see its evidence on the right: the source's own words, the project and the file.
A resume sentence also has three buttons:

- **Edit**, or double-click the sentence to type over it where it stands: your words are checked at once. A number, tool or company the evidence
  does not hold, or "led" where it says "helped", marks the sentence.
- **Regenerate from the evidence**: the agent writes new words from that evidence alone, and they are kept only if they pass the same
  checks.
- **Lock**: Edit and Regenerate leave the sentence alone until you unlock it, and a new draft keeps its words.

A sentence with no evidence has a red wave under it. **Show the first one** takes you there, and the export waits until it is fixed.

The inspector, which only Documents has, also holds **Fit** for the job in view, **Style** for the language, the page limit and what tailoring makes,
**Theme** for the resume's form, the deck's look, their colour and the app's look, and **History**, where a click takes back that change and everything after it.

<img alt="The theme tab of the inspector, with the resume's colours and the app's light, dark or automatic look" src="assets/guide-inspector-theme.png">

The deck's tab shows the slides as they will print, and follows your changes without a PDF.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/guide-deck-live-dark.png">
  <img alt="The portfolio deck's tab in the panel: the cover slide with its proof tiles, headline, career path and focus columns, written by the agent for the fictional example person" src="assets/guide-deck-live-light.png">
</picture>

**Make PDFs** typesets the resume and the deck, and the cover letter when one is written. It asks no agent, so the letter stays as it
is. It needs no job: with none in view you get a general edition of your resume and deck. **Typeset PDF** then shows the pages as they
came out, and **Export to Desktop** copies the PDFs and the Word files, with the resume also in plain words: a one-column Word file and a text file, for a job site that reads a file by itself or asks you to paste. **Lock when submitted** keeps exact copies with their hashes, so
you can always see what you sent.

## 6. Prepare for the interview

Open **Interview**. The question map comes from the posting, your resume, your deck once its PDF is made, and the terms you used, by category, with a lamp
for whether a script answers each question.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/guide-interview-board-dark.png">
  <img alt="The question board: columns of likely questions from posting lines, resume lines and terms, each with a coloured lamp" src="assets/guide-interview-board-light.png">
</picture>

With an agent on, **Tailor all three** writes the first five scripts, and **Write 10 more scripts** goes on from there, the likeliest
questions first: behavioral and company questions, then what the agent expects this job to ask about the work itself, then the lines of your
posting, resume and deck. Each script joins the search view and practice as soon as it is written. Below the board are the script cards: English
first, the translation under it, the interviewer dimmed. Each answer marks breaths, sentence ends, stress and one key phrase. Read a draft
before you rely on it: what it says you did is checked against your documents, and how a tool works comes from the agent's own knowledge.

- **Open the search view**: type a word from the question and the scene comes up.
- **Practice**: the app asks, you answer aloud, and it shows your length and pauses, and where you left your facts. A transcript needs
  faster-whisper and its speech model on this PC (`OFFEROWL_WHISPER_DOWNLOAD=1` lets it download the model once); without them you type
  what you said.
- **Cue cards to print**: one scene per card.

To check a kit against what you submitted, run `offerowl interview audit`: it rates each posting line and compares each script with your
resume and portfolio ([INTERVIEW.md](INTERVIEW.md)).

## 7. Keep track

<img alt="The tracker: a board of four columns, a card with its next step, and a reminder that is due" src="assets/guide-tracker.png">

Drag a card across the four columns, or use its **Move to** key. Each card has its next step. **Timeline** lists every dated step.
Reminders show in a band and in the navigation's count, and **Add them to your calendar** saves a file your calendar can read.

## 8. The AI agent

The card under the navigation shows the agent in use, its sign-in and one switch.

| You want | Do this |
|:---|:---|
| Claude Code | Install it from [its page](https://code.claude.com/docs/en/setup), then press **Sign in** on the agent card, which opens its own sign-in in your browser, and turn the switch on |
| Codex | Install it, press **Sign in** on the agent card, and turn the switch on |
| A local model | Start Ollama, vLLM or LM Studio. In **Settings**, set **AI agent** to **Local model** and type the server's address. `OFFEROWL_LLM=openai-compat` and `OFFEROWL_LLM_URL`, set before starting, do the same and win over a saved choice ([USAGE.md](USAGE.md#the-ai-backend)) |
| No AI | Leave the switch off. You still get the canvas, the fit by words, typesetting, every check, search, practice and the tracker |

With an agent on, each action that sends something says so in orange, **Sent to the agent**, and says what it sends. The rest say **Stays on
this PC** in blue. Practice says so beside its agent switch.

## 9. Your files

Everything is in one folder of plain files:

| System | Folder |
|:---|:---|
| Windows | `%LOCALAPPDATA%\Offerowl` |
| macOS | `~/Library/Application Support/Offerowl` |
| Linux | `~/.local/share/offerowl` |

To back up, copy the folder. To move to another PC, copy it there. To start over, quit Offerowl and delete it, which deletes your
profile and documents for good. The panel leaves no copy in the engine's own folder. The `offerowl` commands write there, in `output/`, until you
uninstall the package or delete that folder ([INSTALL.md](INSTALL.md#4-the-python-package)). [ARCHITECTURE.md](ARCHITECTURE.md#your-workspace) lists what is inside.

To move to another PC, or to keep a copy aside, open **Settings** and choose **Back up my files**: your browser saves the whole workspace as
one file. **Restore a backup** puts such a file in its place. The files you had stay in a folder beside it, so nothing is lost. A backup holds everything you
added, so keep it as you would the files themselves, and restore only one you made.

## 10. Keys, screens and languages

| Key | What it does |
|:---|:---|
| Alt+1 to Alt+5 | Profile, Jobs, Documents, Interview, Tracker |
| Enter or Space | Open a sentence's evidence |
| Arrows | Move between the inspector's tabs |
| Escape | Close what is open |
| Ctrl+Z, outside a field | Undo |

The panel runs from a phone to a 2560-pixel screen. Below 1280 pixels the inspector becomes a drawer, and on a phone the navigation moves to
a bar at the foot. It works with a keyboard and a screen reader, in Korean and English, light and dark.

<img alt="The resume on a phone: the page reflows to the width, with a navigation bar at the foot" src="assets/guide-phone.png" width="280">

## 11. Troubleshooting

Run `offerowl doctor` first if you installed the package. It says what is missing and what to do about it. The logs are in the data folder's
`logs/`.

| What you see | What to do |
|:---|:---|
| **Make PDFs** says typesetting is missing | The app needs Chrome or Edge. The Python package needs Docker, or `OFFEROWL_RENDERER=html` with a browser and Node.js |
| No agent is found | Install it, start Offerowl again, and press **Sign in** on the agent card |
| The cover letter says it needs the agent | Turn the agent on: a letter is written, not assembled |
| "Port in use" | Another program holds 8797 or 8796. Stop it, or use `--port N` and `OFFEROWL_INTERVIEW_PORT` |
| The panel answers 403 | The address bar must say `127.0.0.1` or `localhost`, and the panel's own port |
| Windows warns about an unknown publisher | The files are not code-signed yet. Choose **More info**, then **Run anyway**, after checking the file against `SHA256SUMS` |
| A file gives no facts and says it has no text | It is probably a scan. Use the container, install Tesseract, or copy its text into a text file |
| A page runs long or a figure is cut | The check names the page. Shorten the sentence on the canvas or raise the page limit under **Style** |

[INSTALL.md](INSTALL.md#if-something-does-not-work) has more. If it still does not work, [open an issue](https://github.com/kanggu12/offerowl/issues/new/choose).

## 12. Security and privacy

- **What stays on your PC:** your files, profile, documents, tracker and practice sessions.
- **What goes to the agent:** with the agent on, the text of a file you add; your facts and the posting when you write the resume or tailor a
  job; each project's evidence when you draw the deck's figures; the evidence of the part being written; the passages of your materials that speak to a question when it writes an interview script; the words of your profile that a draft does not hold when you ask for the English edition; and, in practice, your answers. It goes
  to Anthropic for Claude Code, to OpenAI for Codex, and only to the server you named for a local model. Adding a job and making PDFs send nothing,
  and nothing is sent with the agent off.
- **A posting's link** is fetched once from your PC, only from the public internet (each redirect is checked too), and only its text is kept.
- **No telemetry.** Offerowl sends nothing about you or your use.
- **The panel has no login**, so it refuses requests addressed to any other host and stays on your own PC: the app and the Python package listen on
  127.0.0.1, the compose file publishes its ports on 127.0.0.1, and the Helm chart's Service stays inside the cluster. Do not publish its port to a network.
  A Helm install exposes nothing by default, and an Ingress needs a login in front of it ([INSTALL.md](INSTALL.md#3-a-kubernetes-cluster-helm)).
- **Practice recordings** are transcribed on your PC and never saved. Each session's text and feedback are kept in its output folder.

To report a security problem, see [SECURITY.md](../.github/SECURITY.md).
