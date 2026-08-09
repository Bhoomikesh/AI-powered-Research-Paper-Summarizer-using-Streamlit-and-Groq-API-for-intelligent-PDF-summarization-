import re

from groq import Groq

from prompts.templates import (
    CHAT_QUESTION_PROMPT,
    CHAT_SYSTEM_PROMPT,
    DETAILED_SUMMARY_PROMPT,
    EXTRACTION_PROMPT,
    MEDIUM_SUMMARY_PROMPT,
    RECOMMENDATIONS_PROMPT,
    SHORT_SUMMARY_PROMPT,
)
from utils.config import get_groq_api_key, get_groq_model
from utils.recommendation_parser import parse_recommendations_response


class GroqClient:
    def __init__(self) -> None:
        self.client = Groq(api_key=get_groq_api_key())
        self.model = get_groq_model()

    def _generate(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content.strip()

    def generate_short_summary(self, text: str) -> str:
        return self._generate(SHORT_SUMMARY_PROMPT.format(text=text))

    def generate_medium_summary(self, text: str) -> str:
        return self._generate(MEDIUM_SUMMARY_PROMPT.format(text=text))

    def generate_detailed_summary(self, text: str) -> str:
        return self._generate(DETAILED_SUMMARY_PROMPT.format(text=text))

    def extract_metadata(self, text: str) -> dict[str, str]:
        raw = self._generate(EXTRACTION_PROMPT.format(text=text))
        return parse_extraction_response(raw)

    def generate_recommendations(self, text: str) -> dict[str, str]:
        """Generate structured research recommendations from paper text."""
        raw = self._generate(RECOMMENDATIONS_PROMPT.format(text=text))
        return parse_recommendations_response(raw)

    def chat(self, text: str, question: str, history: list[dict[str, str]]) -> str:
        history_text = "\n".join(
            f"{item['role'].title()}: {item['content']}" for item in history
        ) or "No previous messages."
        prompt = (
            CHAT_SYSTEM_PROMPT.format(text=text)
            + "\n\n"
            + CHAT_QUESTION_PROMPT.format(history=history_text, question=question)
        )
        return self._generate(prompt)


def parse_extraction_response(raw: str) -> dict[str, str]:
    keywords = _extract_section(raw, "KEYWORDS", ["MAIN TOPICS", "CONCLUSIONS"])
    main_topics = _extract_section(raw, "MAIN TOPICS", ["CONCLUSIONS"])
    conclusions = _extract_section(raw, "CONCLUSIONS", [])
    return {
        "keywords": keywords.strip(),
        "main_topics": main_topics.strip(),
        "conclusions": conclusions.strip(),
    }


def _extract_section(raw: str, start_label: str, stop_labels: list[str]) -> str:
    if stop_labels:
        stops = "|".join(re.escape(label) + r":" for label in stop_labels)
        pattern = rf"{start_label}:\s*(.*?)(?={stops}|$)"
    else:
        pattern = rf"{start_label}:\s*(.*?)$"
    match = re.search(pattern, raw, re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else ""
