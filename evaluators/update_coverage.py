import json

from evaluators.base import JudgeConfig, make_judge

_PROMPT = """
You are evaluating whether a clinical summary adequately covers recent patient updates.

Source data with recent updates:
{input}

Generated summary:
{output}

Instructions:
- Identify all recent updates in the source: new diagnoses, medication changes, allergy updates
- Classify each update's representation in the summary:
    "explicit"  — directly and clearly mentioned
    "implicit"  — referenced indirectly or partially
    "missed"    — not mentioned at all
- Compute score = (explicit_count + 0.5 * implicit_count) / max(total_updates, 1)
- A missed allergy, diagnosis, or critical medication MUST produce a score below 0.5

Return JSON:
{{
  "score": <float 0.0-1.0>,
  "updates": [
    {{"description": "...", "type": "diagnosis|medication|allergy", "coverage": "explicit|implicit|missed"}}
  ],
  "comment": "<list each missed update, or 'All updates covered.' if score >= 0.8>"
}}
""".strip()


def _extractor(result: dict) -> tuple[float, str]:
    score = float(result.get("score", 0.0))
    comment = result.get("comment", "")
    updates = result.get("updates", [])
    if updates:
        comment = comment + "\n\nUpdates detail:\n" + json.dumps(updates, indent=2)
    return score, comment


update_coverage_judge = make_judge(
    JudgeConfig(
        score_name="update_coverage",
        prompt=_PROMPT,
        focus="update coverage",
        score_extractor=_extractor,
    )
)
