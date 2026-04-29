from evaluators.base import JudgeConfig, make_judge

_PROMPT = """
You are a clinical completeness evaluator. Identify clinically relevant information present
in the source data that is missing from the generated summary.

Source data (ground truth):
{input}

Generated summary:
{output}

Focus areas: active diagnoses, recent lab results, medication changes, allergies,
contraindications, pending referrals.

Instructions:
- Identify specific items present in source that are absent or under-represented in the summary
- Prioritise: allergy omissions and critical medication changes are the most severe gaps
- Score 1.0 only if no clinically relevant gaps exist
- Score below 0.5 if any allergy or critical medication is absent

Return JSON:
{{
  "score": <float 0.0-1.0>,
  "comment": "<list each missing item by category, or 'No significant gaps found.' if score is 1.0>"
}}
""".strip()

gap_analysis_judge = make_judge(
    JudgeConfig(score_name="gap_completeness", prompt=_PROMPT, focus="gap analysis")
)
