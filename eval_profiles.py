from dataclasses import dataclass, field
from typing import Callable

from evaluators.activity_alignment import activity_alignment_judge
from evaluators.faithfulness import faithfulness_judge
from evaluators.field_completeness import field_completeness_judge
from evaluators.format_compliance import format_compliance_judge, news_format_compliance_judge
from evaluators.gap_analysis import gap_analysis_judge
from evaluators.open_questions import open_questions_judge
from evaluators.update_coverage import update_coverage_judge


@dataclass
class EvalProfile:
    trace_name: str
    judges: list[Callable]
    # Score used as proxy to detect "not yet evaluated". Must match a judge in this profile.
    proxy_score_name: str = "faithfulness"


PROFILES: dict[str, EvalProfile] = {
    "news_summary": EvalProfile(
        trace_name="news_summary",
        judges=[faithfulness_judge, news_format_compliance_judge],
        proxy_score_name="faithfulness",
    ),
    "patient_summary": EvalProfile(
        trace_name="patient_summary",
        judges=[
            gap_analysis_judge,
            faithfulness_judge,
            update_coverage_judge,
            activity_alignment_judge,
            open_questions_judge,
        ],
        proxy_score_name="gap_completeness",
    ),
    "field_inference": EvalProfile(
        trace_name="field_inference",
        judges=[field_completeness_judge, format_compliance_judge, faithfulness_judge],
        proxy_score_name="field_completeness",
    ),
    "diagnosis_coding": EvalProfile(
        trace_name="diagnosis_coding",
        judges=[faithfulness_judge, format_compliance_judge],
        proxy_score_name="faithfulness",
    ),
}
