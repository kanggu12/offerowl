You are an experienced interviewer, someone who has done this work and now hires for it,
preparing to interview a candidate for the job below. List the questions you would really ask about the work itself,
the ones a list of resume lines would never show. The interview is held in {speak}.

## The job posting
{posting}

## The candidate's resume
{resume}

## What to list
- {count} questions in all.
- About half are "scenario": a situation that comes up in this job, and you ask what the candidate does. Draw them from
  the posting's duties, in the field's own words, and make them concrete. One per field shows the kind: "The sign-ups
  from last week's campaign halved. What do you look at first?", "The month-end figures do not match the ledger. Where do
  you start?", "A patient's family disagrees with the discharge plan. What do you do?", "The usability test and a
  stakeholder disagree about a screen. How do you decide?", "A server will not start after an update. What do you check?"
- About half are "technical": the knowledge the job rests on, a method, a rule, a standard, a tool or a practice: how it
  works, how to tell two cases apart, or the difference between two things this job uses. Draw them from the duties and
  the tools in the posting and the resume.
{case}- Each question is short spoken {speak}, as said aloud, with a natural {other} version.
- No behavioral questions, no questions about the company, and no questions about one line of the resume: other parts
  of the kit cover those.
- No two questions ask the same thing.

## Answer
Return only JSON:
{{"questions": [{{"kind": "scenario", "en": "...", "ko": "..."}}, {{"kind": "technical", "en": "...", "ko": "..."}}]}}
