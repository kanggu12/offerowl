"""The applications service: the jobs on the board and everything the person keeps for each application. A job's card
moves through the board's stages with its dates, rounds and reminders; its posting comes pasted or from a link and is
analyzed into the plan that orders a resume for it; its fit to the profile is worked out by words; the form's own questions
get answers within their limits; and the decks, notes and briefs the person brought in for its interview are kept as they
came (a job's materials).

Owns: jobs/<job>/status.json (the card, through the core's job records, with the Trash's marks on it), posting.md,
plan.json, questions.json and materials/.

    routes.py         its endpoints: each path or pattern with its handler (the gateway gathers them)
    tracker.py        the board: the days of the stages, the timeline, the reminders due, the rounds, the calendar file
    postings.py       a posting from a link, fetched once and checked, and where a job's posting is kept
    fit.py            how the profile fits a posting, line by line, by words
    answers.py        the form's questions read from a paste, a picture or a file, their answers written and checked
    materials.py      a job's own materials: kept byte for byte, listed, previewed, copied out and taken off
    task_analyze.py   Tasks' part: the posting analysis, and the plan it keeps
    task_answers.py   Tasks' part: the answers written by the agent, and their text file on the Desktop

Offers: stage_days and due (the board); posting_file; plan_of; kept_questions; FILE_TYPES, TEXT_KINDS, ODD_CHARS,
RESERVED_NAMES and decodes (a file answered or named on the Desktop); material_records, removed_materials,
material_removed_days, put_material_back, purge_material, material_undo_edit, MATERIALS_LOCK and MATERIAL_PREVIEWS (a
material in the Trash and in a backup); Analyses and AnswerTasks, the parts of the tasks that add analyze, answers,
export_answers, posting_of and answer_facts to the runner.
"""
from .answers import kept_questions  # noqa: F401  the questions as kept
from .materials import KINDS as FILE_TYPES, LOCK as MATERIALS_LOCK, ODD as ODD_CHARS, PREVIEWS as MATERIAL_PREVIEWS  # noqa: F401  a material's file
from .materials import RESERVED as RESERVED_NAMES, TEXT as TEXT_KINDS, decodes  # noqa: F401
from .materials import purge as purge_material, put_back as put_material_back, records as material_records  # noqa: F401  a material in the Trash
from .materials import removed_days as material_removed_days, removed_records as removed_materials, undo_edit as material_undo_edit  # noqa: F401
from .postings import posting_file  # noqa: F401  where a job's posting is kept
from .task_analyze import Analyses, plan_of  # noqa: F401  the posting analysis
from .task_answers import AnswerTasks  # noqa: F401  the answers task
from .tracker import due, stage_days  # noqa: F401  the board's days and the reminders due
from .answers import edit_answer, paste_questions, questions_from_file, questions_of, set_questions  # noqa: F401  the form's questions and answers
from .fit import Fits  # noqa: F401  the fits of one panel
from .jobs import add_job, board, clear_batch_day, fit_of, job_in_view, job_view, jobs_view, next_stage, reminder, rename_job, set_posting, set_round  # noqa: F401  the jobs
from .routes import GET as GET_ROUTES, POST as POST_ROUTES, UPLOADS as UPLOAD_ROUTES  # noqa: F401  its endpoints, which the gateway gathers
