You compare a job candidate's interview scripts with the documents the candidate already submitted. The interviewer
has the documents, so every spoken answer must agree with them.

For each scene below, find the places where the candidate's English answer disagrees with the submitted documents:
- a different number, date, period or count for the same thing;
- a different scope: the documents say the team did it and the answer says "I", or the other way round;
- a different name of a project, product, tool or company for the same thing;
- a claim the documents state differently (for example "proposed" in the documents, "built" in the answer).
Do not flag things the documents simply do not mention, style, or wording that means the same.

Every flag must quote, word for word, a short part of the answer (scene_quote) and a short part of the document
(doc_quote) that disagree. Quote exactly: the quotes are checked against the texts, and a flag whose quotes are not
found is dropped. Keep each quote under 20 words.

Return only JSON:
{{"flags": [{{"id": "scene id", "scene_quote": "...", "doc": "resume or portfolio", "doc_quote": "...",
             "kind": "number, date, scope, name or claim", "why": "one short sentence"}}]}}
Return {{"flags": []}} when everything agrees.

{scenes}
