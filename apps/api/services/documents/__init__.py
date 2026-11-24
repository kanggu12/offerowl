"""The documents service: the resume, the portfolio deck and the cover letter of every edition (a job's, the general one's,
a named one's). The canvas draws them with each sentence's evidence; the agent drafts their words; the typesetting makes
their PDFs and holds them to the checks; the depth review says what each item leaves out; the export puts them on the
Desktop, and the lock freezes what was sent. An application's own edition (one the person wrote, or one started from
another edition's words) and the files the person made for it live here too.

Owns: in each job's folder draft.json and draft.record.json (the draft), resume/<lang>/ (each edition's files, its checks
and its baseline), cover files, own/ (an own edition), submitted/ (the copies that went out), depth.<lang>.json and its
acts, live/ (the live canvas's working folder); and in the workspace deck/ (the person's own deck source) and
out/desk_portfolio.json (the portfolio kept on the Desktop).

    routes.py        its endpoints: each path or pattern with its handler (the gateway gathers them)
    documents.py     the canvas's resume and letter models, a sentence's edit and lock, the resume's text for the kit
    drafts.py        a job's drafted resume: where it is, how it lays over the facts' profile, its locks and figures
    editions.py      an own edition started from another edition's words (and `offerowl edition`)
    depth.py         the depth review and what the person does with each finding (and `offerowl depth`)
    delivery.py      the Desktop and the file manager, the Word and PowerPoint copies, the portfolio kept on the Desktop
    task_build.py    Tasks' part: the engine, an edition's build, its checks and pictures, the cover letter, the live pages
    task_write.py    Tasks' part: the resume's draft, the figures, the depth review's task, regenerating, tailoring
    task_own.py      Tasks' part: an own edition read, and the files that stand for its documents
    task_export.py   Tasks' part: the export, the copies that went out, the lock
    task_compare.py  Tasks' part: what an edition is held against (its other language, its deck, its twin, its baseline)

Offers: THEMES, FORMS, DECK_STYLES, LANGS and LIVE (the choices and the live folder); resume_text (the kit's resume);
load_draft, draft_links and draft_link (a draft and the sentences it wrote); desktop_dir, open_in_files, made_day,
safe_name, free_name, keep_portfolio and kept_names (the Desktop); sent_file (a copy that went out); OWN_FORM_KEYS; and
the parts of the tasks: Builds, Drafting, OwnEdition, Exports and Comparisons (build_dir, english_for, drafted_english,
draft_stamp, own_dir, own_langs, own_info, facts_for, person_name and the rest, on the runner).
"""
from .delivery import desktop_dir, free_name, keep_portfolio, kept_names, made_day, open_in_files, safe_name  # noqa: F401  the Desktop
from .documents import resume_text  # noqa: F401  the resume's text the interview kit reads
from .drafts import link_for as draft_link, links_of as draft_links, load as load_draft  # noqa: F401  a draft and its sentences
from .task_build import DECK_STYLES, FORMS, LANGS, LIVE, THEMES, Builds  # noqa: F401  the choices, the live folder, the build
from .task_compare import Comparisons  # noqa: F401  what an edition is held against
from .task_export import Exports, sent_file  # noqa: F401  the export, the lock, a copy that went out
from .task_own import OWN_FORM_KEYS, OwnEdition  # noqa: F401  an own edition
from .task_write import Drafting  # noqa: F401  the drafted words
from .delivery import desk_view  # noqa: F401  the portfolio kept on the Desktop, as the page shows it
from .documents import editions_view, general_view, job_builds, stale  # noqa: F401  the editions as the page draws them
from .editions import add_edition, keep_own_file, own_edition  # noqa: F401  own and named editions, a file made for one
from .task_export import keep_sent_file  # noqa: F401  a file that went out, kept as its submitted copy
from .routes import GET as GET_ROUTES, POST as POST_ROUTES, UPLOADS as UPLOAD_ROUTES  # noqa: F401  its endpoints, which the gateway gathers
