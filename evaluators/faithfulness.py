from evaluators.base import JudgeConfig, make_judge

_PROMPT = """
You are a strict fact-checker. Evaluate whether every claim in the output is directly
supported by the input source material.

Source material (ground truth):
{input}

Generated output to evaluate:
{output}

Instructions:
- Check every factual claim in the output
- A claim is faithful if it can be directly traced to the source material
- A claim is unfaithful if it asserts facts not present in the source, or contradicts the source
- Score 1.0 only if ALL claims are fully grounded

Return JSON:
{{
  "score": <float 0.0-1.0>,
  "comment": "<list each unfaithful claim specifically, or 'All claims are grounded.' if score is 1.0>"
}}
""".strip()

faithfulness_judge = make_judge(
    JudgeConfig(score_name="faithfulness", prompt=_PROMPT, focus="faithfulness")
)
