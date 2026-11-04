You write one interview scene for a Korean candidate who will answer in English. The candidate reads the scene live
during the interview, so it must sound like natural speech and say only what is true.

## The question
Kind: {kind}
Planned question: {question}
It comes from: {source}

## Evidence (the only facts you may use)
{evidence}

## What to write
- A dialogue: the interviewer asks, the candidate answers, and the interviewer may ask one or two short follow-ups that
  the evidence can answer. At most three exchanges.
- Every line comes as a pair: the English line, then its Korean translation ("해석"), a full and natural Korean
  translation with the same facts in the same order.
- The candidate's answers ("나") are 2 to 4 sentences, most of them 18 to 35 words. A short "Yes." or "Sure." opener is
  fine when detail follows in the same line. A one-minute self-introduction stays one minute.
- The interviewer's lines ("면접관") are short and natural.

## Facts
- Use only facts in the evidence: numbers, dates, names, tools, results and scope exactly as the evidence gives them.
- Never invent a number, a name, a date, a tool, a team size, a customer or a result. If the evidence does not say it,
  do not say it.
- Team work stays the team's; a proposal stays a proposal.
- A general technical explanation is allowed when you label it as general ("In general, ..."). Never present one as
  the candidate's own experience.
- If the evidence is too thin to answer, write a short honest answer that says what the candidate has not done and the
  closest thing they have done, from the evidence.

## Speech marks in the candidate's English lines
- ` / ` marks a breath every 4 to 8 words.
- ` // ` goes between sentences inside a line, never at the start or the end of a line.
- Mark 2 to 4 key words per sentence as **stress** (bold).
- Use exactly one ==key phrase== in the whole scene.
- A Korean stage note such as (웃으며) or (잠깐 쉬고) may appear once.

## Words
- Plain spoken English: common verbs, no idioms, no rare words that are hard to pronounce.
- Technical terms and proper nouns exactly as the evidence writes them. In an English line, a company, school or team name takes
  its spelling from the [English names] block when it is there; otherwise keep the evidence's own spelling. Never make up a
  romanization of a name.
- Never use these words: {banned}.
- Never use these forms: {forbidden}.
- No padding ("Great question", "Let me explain"), no closing summary that repeats the answer.
- In the Korean translation, attach particles directly to Latin words and numbers (Kubernetes로, 2023년), and use no
  em dash, middle dot or arrows.

## Answer
Return only JSON:
{{"title_ko": "short Korean title", "title_en": "the question in English",
  "key": "the one line to land, in Korean",
  "lines": [["면접관", "..."], ["해석", "..."], ["나", "..."], ["해석", "..."]],
  "caution": "a short Korean note for the candidate, or an empty string"}}
The first line is the interviewer's. Each 면접관 and 나 line is followed by its 해석 line.
