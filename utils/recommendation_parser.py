"""Parse structured AI recommendation responses."""

import json
import re
from typing import Any

# Ordered labels used in prompts and UI rendering.
RECOMMENDATION_SECTIONS: list[tuple[str, str]] = [
    ("similar_research_topics", "Similar Research Topics"),
    ("future_research_directions", "Future Research Directions"),
    ("suggested_improvements", "Suggested Improvements"),
    ("research_gaps", "Research Gaps"),
    ("practical_applications", "Practical Real-World Applications"),
    ("recommended_datasets", "Recommended Datasets"),
    ("recommended_ml_models", "Recommended Machine Learning Models"),
    ("recommended_dl_models", "Recommended Deep Learning Models"),
    ("recommended_evaluation_metrics", "Recommended Evaluation Metrics"),
    ("suggested_programming_languages", "Suggested Programming Languages"),
    ("suggested_frameworks", "Suggested Frameworks"),
    ("suggested_github_projects", "Suggested GitHub Projects"),
    ("suggested_deployment_platforms", "Suggested Deployment Platforms"),
    ("recommended_journals", "Recommended Journals for Publishing"),
]

PROMPT_LABELS = [
    "SIMILAR RESEARCH TOPICS",
    "FUTURE RESEARCH DIRECTIONS",
    "SUGGESTED IMPROVEMENTS",
    "RESEARCH GAPS",
    "PRACTICAL APPLICATIONS",
    "RECOMMENDED DATASETS",
    "RECOMMENDED ML MODELS",
    "RECOMMENDED DL MODELS",
    "RECOMMENDED EVALUATION METRICS",
    "SUGGESTED PROGRAMMING LANGUAGES",
    "SUGGESTED FRAMEWORKS",
    "SUGGESTED GITHUB PROJECTS",
    "SUGGESTED DEPLOYMENT PLATFORMS",
    "RECOMMENDED JOURNALS",
]


def parse_recommendations_response(raw: str) -> dict[str, str]:
    """Extract recommendation sections from a structured LLM response."""
    parsed: dict[str, str] = {}
    for index, (key, _) in enumerate(RECOMMENDATION_SECTIONS):
        start_label = PROMPT_LABELS[index]
        stop_labels = PROMPT_LABELS[index + 1 :]
        parsed[key] = _extract_section(raw, start_label, stop_labels)
    return parsed


def recommendations_to_json(recommendations: dict[str, str]) -> str:
    """Serialize recommendations for SQLite storage."""
    return json.dumps(recommendations, ensure_ascii=False)


def recommendations_from_json(raw: str | None) -> dict[str, str]:
    """Deserialize recommendations from SQLite."""
    if not raw:
        return empty_recommendations()
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            result = empty_recommendations()
            result.update({key: str(value) for key, value in data.items()})
            return result
    except json.JSONDecodeError:
        pass
    return {"legacy_text": raw, **empty_recommendations()}


def empty_recommendations() -> dict[str, str]:
    """Return an empty recommendation payload."""
    return {key: "" for key, _ in RECOMMENDATION_SECTIONS}


def format_recommendations_text(recommendations: dict[str, str]) -> str:
    """Format recommendations for download or history views."""
    lines: list[str] = ["AI RESEARCH RECOMMENDATIONS", "=" * 50, ""]
    for key, title in RECOMMENDATION_SECTIONS:
        content = recommendations.get(key, "").strip() or "Not available."
        lines.extend([title.upper(), "-" * 50, content, ""])
    return "\n".join(lines).strip()


def _extract_section(raw: str, start_label: str, stop_labels: list[str]) -> str:
    if stop_labels:
        stops = "|".join(re.escape(label) + r":" for label in stop_labels)
        pattern = rf"{re.escape(start_label)}:\s*(.*?)(?={stops}|$)"
    else:
        pattern = rf"{re.escape(start_label)}:\s*(.*?)$"
    match = re.search(pattern, raw, re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else ""
