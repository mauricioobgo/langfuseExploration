import json

from evaluators.base import JudgeConfig, make_judge

_PROMPT = """
You are a clinical expert generating questions a treating physician needs answered.

Patient source data:
{input}

Generated summary:
{output}

Instructions:
- Identify clinically important questions NOT answered by the summary
- Focus on: unclear diagnoses, potential medication interactions, missing test follow-up,
  ambiguous symptoms, unaddressed risk factors
- For each question state why it is clinically important and what in the source data hints at it
- Return all questions even if the count is zero

Return JSON:
{{
  "count": <integer>,
  "questions": [
    {{
      "question": "...",
      "importance": "...",
      "data_hint": "..."
    }}
  ]
}}
""".strip()


def _extractor(result: dict) -> tuple[float, str]:
    count = float(result.get("count", len(result.get("questions", []))))
    comment = json.dumps(result.get("questions", []), indent=2)
    return count, comment


open_questions_judge = make_judge(
    JudgeConfig(
        score_name="open_questions_count",
        prompt=_PROMPT,
        focus="open questions",
        score_extractor=_extractor,
    )
)
