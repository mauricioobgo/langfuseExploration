from evaluators.base import JudgeConfig, make_judge

# Generic format compliance — {input} carries the format specification, {output} the value to check.
# For structured outputs like ICD-10 coding where the format spec is known in advance,
# create a profile-specific judge instance with a prompt that bakes in the schema.
_PROMPT = """
You are validating that a structured output conforms to its required format specification.

Format specification:
{input}

Generated output to validate:
{output}

Instructions:
- Verify all required fields are present
- Verify values match expected types (string, integer, float, boolean, list, etc.)
- Validate enumerations: values must be exactly one of the allowed options
- Validate code formats (e.g. ICD-10: letter + 2 digits + optional decimal + digits)
- Check value range constraints where specified

Return JSON:
{{
  "score": <float 0.0-1.0>,
  "comment": "<list each violation with field name and reason, or 'Fully compliant.' if score is 1.0>"
}}
""".strip()

format_compliance_judge = make_judge(
    JudgeConfig(
        score_name="format_compliance", prompt=_PROMPT, focus="format compliance"
    )
)

# News-summary-specific variant: schema is baked into the prompt so {input} can carry
# the source articles (the actual relevant ground truth for news evaluation).
_NEWS_PROMPT = """
You are validating that a news summary conforms to the required output schema.

Source context (topic and articles used):
{input}

Generated summary to validate:
{output}

Required schema:
- headline       : non-empty string
- key_points     : list of 1–5 non-empty strings
- sources_referenced : list of strings
- sentiment      : exactly one of "positive", "neutral", "negative"
- topic          : non-empty string
- article_count  : positive integer

Instructions:
- Verify all required fields are present
- Verify types and constraints above
- The output must be valid JSON matching this schema

Return JSON:
{{
  "score": <float 0.0-1.0>,
  "comment": "<list each violation with field name and reason, or 'Fully compliant.' if score is 1.0>"
}}
""".strip()

news_format_compliance_judge = make_judge(
    JudgeConfig(
        score_name="format_compliance",
        prompt=_NEWS_PROMPT,
        focus="news format compliance",
    )
)
