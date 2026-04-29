from evaluators.base import JudgeConfig, make_judge

_PROMPT = """
You are evaluating whether summary recommendations align with completed patient activities.

Patient data (including completed activities):
{input}

Generated summary (including recommendations):
{output}

Instructions:
- Identify all recommendations in the summary
- Cross-reference each recommendation with completed activities in the source data
- Detect three issue categories:
    Redundant: recommendation describes something already completed
    Missing follow-up: a completed activity implies a follow-up not present in the summary
    Contradiction: a recommendation conflicts with a completed activity outcome
- Score 1.0 only if no issues are found across all categories

Return JSON:
{{
  "score": <float 0.0-1.0>,
  "comment": "<list each issue with its category and description, or 'Full alignment.' if score is 1.0>"
}}
""".strip()

activity_alignment_judge = make_judge(
    JudgeConfig(
        score_name="activity_alignment", prompt=_PROMPT, focus="activity alignment"
    )
)
