You check one interview scene against what is known about the candidate. The scene was drafted from a selection of the
evidence. Below is more of it, found by what the scene itself says, so it may hold what the first selection missed.

## What the candidate says in the scene
{scene}

## Evidence about the candidate
{evidence}

## What to report
Report each statement about what the candidate did, led, measured or achieved that the evidence does not back:
- something told as done that the evidence says was proposed, planned or stayed a plan;
- the team's or a colleague's work told as the candidate's own;
- a result the evidence does not state, a result with its conditions changed, or two measurements merged into one;
- a claim stronger than the evidence ("no downtime" where the evidence says a maintenance window, "every patient" where
  it says one ward, "doubled sales" where it says one campaign's sign-ups);
- a date, title, place, name or number the evidence gives differently.

Do not report how tools work, general explanations in the present tense, wording or style. Do not report something
only because the evidence is silent about a detail of a general approach. Most scenes have few problems, and many have
none.

## Answer
Quote each statement word for word, under 20 words, without its speech marks. "fix" says what the evidence does back, in
one short sentence. Return only JSON:
{{"problems": [{{"quote": "...", "why": "...", "fix": "..."}}]}}
Return {{"problems": []}} when everything is backed.
