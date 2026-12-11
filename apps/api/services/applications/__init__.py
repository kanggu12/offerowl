"""The applications service: the jobs on the board and everything the person keeps for each application. A job's card
moves through the board's stages with its dates, rounds and reminders; its posting comes pasted or from a link and is
analyzed into the plan that orders a resume for it; its fit to the profile is worked out by words; the form's own questions
get answers within their limits; the decks, notes and briefs the person brought in for its interview are kept as they
came (a job's materials); the mails around it are drafted as plain text; and an offer's terms are kept on its card, its
letter checked against them.

Owns: jobs/<job>/status.json (the card: the core's job record, whose stage and dates only the board's rules change),
posting.md, posting_lines.json (the agent's lines of a posting the parser cannot read), plan.json, questions.json,
mail.json, offer/ and materials/; and out/fits/<job>.json, each job's fit as last made.

    routes.py         its endpoints: each path or pattern with its handler (the gateway gathers them)
    jobs.py           the jobs as the panel's keys change them (added, renamed, moved, a round or a reminder) and as the
                      page draws them, with their fits
    tracker.py        the board's rules: the days of the stages, the timeline, the reminders due, the rounds, the calendar
                      file, a card moved on when its documents went out
    postings.py       a posting from a link, fetched once and checked, or from a file; where a job's posting is kept; the
                      day applications close, as it says it
    mail.py           the mails around an application: drafted, checked, kept and handed out as plain text
    offer.py          an offer's terms on its card, its letter, and the checklist and prompt of the letter's check
    fit.py            how the profile fits a posting, line by line, by words, and the fits kept per posting and profile
    answers.py        the form's questions read from a paste, a picture or a file, their answers written and checked
    materials.py      a job's own materials: kept byte for byte, listed, previewed, copied out and taken off
    task_analyze.py   Tasks' part: the posting analysis, and the plan it keeps
    task_answers.py   Tasks' part: the answers written by the agent, and their text file on the Desktop
    task_letters.py   Tasks' part: the mails drafted and their text file on the Desktop, and the offer letter's check

Offers: add_job, board and questions_from_file (a job added, its card changed, its form's questions read from a file);
jobs_view, job_in_view, fit_of and due (the jobs, their fits and the reminders, as the state and the Insights read
them); Fits (one panel's fits, built by the composition root); stage_days (the days a card reached its stages);
mark_sent (the board's rule for a card whose documents went out); posting_file, plan_of and kept_questions (a job's
posting, its plan, its questions as kept); FILE_TYPES, TEXT_KINDS, ODD_CHARS, RESERVED_NAMES and decodes (a file answered
or named on the Desktop); material_records, removed_materials, material_removed_days, put_material_back, purge_material,
material_undo_edit, MATERIALS_LOCK and MATERIAL_PREVIEWS (a material in the Library, the Trash and a backup); Analyses
AnswerTasks and LetterTasks, the parts of the tasks that add analyze and _analyze, answers and _answers, export_answers,
posting_of, mail and _mail, export_mail, check_offer and _check_offer to the runner.
"""
from .answers import kept_questions, questions_from_file  # noqa: F401  the questions as kept, and read from a file
from .fit import Fits  # noqa: F401  the fits of one panel
from .jobs import add_job, board, fit_of, job_in_view, jobs_view  # noqa: F401  the jobs
from .materials import KINDS as FILE_TYPES, LOCK as MATERIALS_LOCK, ODD as ODD_CHARS, PREVIEWS as MATERIAL_PREVIEWS  # noqa: F401  a material's file
from .materials import RESERVED as RESERVED_NAMES, TEXT as TEXT_KINDS, decodes  # noqa: F401
from .materials import purge as purge_material, put_back as put_material_back, records as material_records  # noqa: F401  a material in the Trash
from .materials import removed_days as material_removed_days, removed_records as removed_materials, undo_edit as material_undo_edit  # noqa: F401
from .postings import posting_file  # noqa: F401  where a job's posting is kept
from .task_analyze import Analyses, plan_of  # noqa: F401  the posting analysis
from .task_answers import AnswerTasks  # noqa: F401  the answers task
from .task_letters import LetterTasks  # noqa: F401  the mails and the offer's check
from .tracker import due, mark_sent, stage_days  # noqa: F401  the board's days, a card moved on when its documents went out, the reminders due
from .routes import GET as GET_ROUTES, POST as POST_ROUTES, UPLOADS as UPLOAD_ROUTES  # noqa: F401  its endpoints, which the gateway gathers
