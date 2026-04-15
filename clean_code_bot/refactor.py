"""Two-stage LLM pipeline: analyse first, then rewrite."""

import json
from dataclasses import dataclass

from openai import APIError, AuthenticationError, OpenAI, RateLimitError

from .config import Settings
from .prompts import build_analysis_messages, build_refactor_messages
from .security import SanitizedCode


class RefactorError(Exception):
    pass


@dataclass
class RefactorResult:
    """Everything that came out of a refactor run."""

    original: str
    analysis_json: str
    refactored: str


class RefactorService:
    """Runs the two-stage CoT pipeline against a configured LLM provider.

    Pass a Settings instance at construction so the client is built once
    and reused across calls.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = OpenAI(
            api_key=settings.api_key,
            base_url=settings.base_url,
        )

    def refactor(self, sanitized: SanitizedCode) -> RefactorResult:
        """Run analysis then rewrite and return all three artefacts."""
        analysis_json = self._run_analysis(sanitized.content, sanitized.language)
        refactored = self._run_refactor(sanitized.content, sanitized.language, analysis_json)
        return RefactorResult(
            original=sanitized.content,
            analysis_json=analysis_json,
            refactored=refactored,
        )

    def _run_analysis(self, code: str, language: str) -> str:
        """Stage 1: get a structured JSON analysis of the code."""
        msgs = build_analysis_messages(code, language)
        raw = self._call_llm(msgs, expect_json=True)
        cleaned = _strip_fences(raw)

        try:
            json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise RefactorError(
                f"Model returned invalid JSON in Stage 1. First 500 chars:\n{raw[:500]}"
            ) from exc

        return cleaned

    def _run_refactor(self, code: str, language: str, analysis_json: str) -> str:
        """Stage 2: rewrite the code using the Stage 1 analysis as context."""
        msgs = build_refactor_messages(code, language, analysis_json)
        raw = self._call_llm(msgs, expect_json=False)
        return _strip_fences(raw)

    def _call_llm(self, messages: list[dict], *, expect_json: bool = False) -> str:
        kwargs: dict = {
            "model": self._settings.model,
            "messages": messages,
            "temperature": 0.2,  # low = more predictable, less creative rewriting
        }

        # groq doesn't support response_format yet — only set it for openai
        if expect_json and self._settings.llm_provider == "openai":
            kwargs["response_format"] = {"type": "json_object"}

        try:
            resp = self._client.chat.completions.create(**kwargs)
        except AuthenticationError:
            raise RefactorError("Bad API key — check API_KEY in your .env file.")
        except RateLimitError:
            raise RefactorError("Rate limit hit. Wait a bit and try again.")
        except APIError as exc:
            raise RefactorError(f"API error: {exc.message}") from exc

        return (resp.choices[0].message.content or "").strip()


def _strip_fences(text: str) -> str:
    # some models wrap output in ```python ... ``` even when told not to
    lines = text.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()
