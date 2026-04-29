from evaluators.base import JudgeConfig, make_judge

_PROMPT = """
You are evaluating completeness and plausibility of inferred field values.

Source document (ground truth):
{input}

Inferred fields output:
{output}

Instructions:
- Verify all required fields are present and non-empty
- Verify each value is plausible given information in the source document
- Flag: missing required fields, empty fields, and values implausible given the source

Return JSON:
{{
  "score": <float 0.0-1.0>,
  "comment": "<list each missing or implausible field with reason, or 'All fields complete and plausible.' if score is 1.0>"
}}
""".strip()

field_completeness_judge = make_judge(
    JudgeConfig(
        score_name="field_completeness", prompt=_PROMPT, focus="field completeness"
    )
)
