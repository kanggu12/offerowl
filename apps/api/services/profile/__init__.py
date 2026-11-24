"""The profile service: the person's facts and the profile built from them. The files the person brings in (the sources)
are read into fact candidates, each with the quote it rests on; the person keeps, drops or edits them, types their own,
and fills in their details; only the kept facts reach the profile, and every sentence the canvas draws keeps the
evidence it rests on. The photo, the person's own style packs and the blind edition's mask table are the profile's too.

Owns: profile/ (the profile built from the kept facts, its evidence map, the imported profile, the person's details, the
photo and the photos removed, the English profile), sources/ (the files brought in, the candidates, what was kept,
dropped and edited, the locks, what a removed source took along), style/ (the person's own style packs) and blind.json
(the person's own mask table).

    routes.py      its endpoints: each path or pattern with its handler (the gateway gathers them)
    facts.py       the candidates, what the person decided about them, and the profile and evidence map built from them
    evidence.py    the resume as the canvas draws it, with the evidence of every sentence, and the sentence rules
    photo.py       the photo without what the camera wrote into it, its small copy, the photos in the Trash
    sources.py     the person's sources as the Library opens them and the Trash lists, puts back and deletes them
    task_facts.py  Tasks' part: the reading of files, the English profile, the kept facts as text, the profile's files a
                   document reads

Offers: Facts, OwnFacts, FACT_FILES, problems, text_of, pick, clean_name, details_from and ledger_text (the facts and
the profile); Resume, SECTION_NAMES, SECTION_LABELS, sentences, field_for, replaced, pick_lang, issue_codes and
as_written (the canvas's model, its section names and the sentence rules); clean_photo, thumbnail and THUMB_MAX,
kept_photos, photo_back and purge_photo (the photo); SOURCE_ID, source_file, removed_sources, source_back, purge_source
and stale_translation (the sources); FactTasks, the part of the tasks that adds ingest, unstick, translate,
profile_lang, english_profile, answer_facts, style_spec, blind_path, blind_file, blind_table, blind_stamp, photo_paths,
photo_for_build and _place_pictures to the runner.
"""
from .evidence import EN_LABEL as SECTION_LABELS, WORDS as SECTION_NAMES, Resume, as_written, field_for, issue_codes, pick_lang, replaced, sentences  # noqa: F401  the canvas's model and the sentence rules
from .facts import FACT_FILES, Facts, OwnFacts, clean_name, details_from, ledger_text, pick, problems, text_of  # noqa: F401  the facts and the profile
from .photo import THUMB_MAX, clean as clean_photo, kept_photos, photo_back, purge_photo, thumbnail  # noqa: F401  the photo
from .sources import SOURCE_ID, purge_source, removed_sources, source_back, source_file, stale_translation  # noqa: F401  the sources
from .task_facts import FactTasks  # noqa: F401  the profile's part of the tasks
from .actions import add_fact, details, fact, facts_summary, draft_view, keep_all, onboarding, set_onboarding  # noqa: F401  the person's actions on the facts
from .masks import blind_read, blind_view, set_blind  # noqa: F401  the mask table
from .photo import photo_file, photo_state, remove_photo, set_photo  # noqa: F401  the photo kept and taken away
from .sources import add_example, drop_example, materials_now, remove_material  # noqa: F401  the sources brought in and taken off
from .style import add_rule, add_style, style_names, style_read  # noqa: F401  the style packs
from .routes import GET as GET_ROUTES, POST as POST_ROUTES, UPLOADS as UPLOAD_ROUTES  # noqa: F401  its endpoints, which the gateway gathers
