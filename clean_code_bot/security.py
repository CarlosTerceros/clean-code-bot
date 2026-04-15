"""Input validation and prompt-injection sanitization."""

import re
from dataclasses import dataclass, field
from pathlib import Path


ALLOWED_EXTENSIONS = frozenset(
    {".py", ".js", ".ts", ".java", ".go", ".rb", ".php", ".cs", ".cpp", ".c"}
)

# cap how much text we send to the LLM — keeps costs sane and avoids token limits
MAX_CONTENT_CHARS = 32_000

# common jailbreak / role-override patterns worth catching before we hit the API
# not exhaustive, but covers most of what shows up in the wild
_INJECTION_PATTERNS = [
    re.compile(r"^ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"^system\s*:", re.IGNORECASE),
    re.compile(r"^\[INST\]", re.IGNORECASE),          # llama / mistral tokens
    re.compile(r"^<\|im_start\|>", re.IGNORECASE),    # chatml format
    re.compile(r"^<\|system\|>", re.IGNORECASE),
    re.compile(r"^###\s*(system|user|assistant)\b", re.IGNORECASE),
    re.compile(r"^you\s+are\s+now\s+", re.IGNORECASE),
    re.compile(r"^forget\s+(everything|all)", re.IGNORECASE),
    re.compile(r"^(act|behave)\s+as\s+(if\s+you\s+are|a)\s+", re.IGNORECASE),
]


class ValidationError(Exception):
    pass


@dataclass
class SanitizedCode:
    """Sanitized source code ready to be embedded in a prompt."""

    content: str
    language: str
    warnings: list[str] = field(default_factory=list)


def validate_file(path: str | Path, max_size_kb: int = 50) -> Path:
    """Check the file exists, has an allowed extension, and isn't too large.

    Args:
        path: Path to the source file.
        max_size_kb: Size limit in kilobytes.

    Raises:
        ValidationError: If any check fails.
    """
    resolved = Path(path).resolve()

    if not resolved.exists():
        raise ValidationError(f"File not found: {resolved}")

    if not resolved.is_file():
        raise ValidationError(f"Not a file: {resolved}")

    if resolved.suffix.lower() not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ValidationError(
            f"'{resolved.suffix}' files aren't supported. Allowed: {allowed}"
        )

    size_kb = resolved.stat().st_size / 1024
    if size_kb > max_size_kb:
        raise ValidationError(
            f"File is {size_kb:.1f} KB — limit is {max_size_kb} KB. "
            "Set MAX_FILE_SIZE_KB in .env to raise it."
        )

    return resolved


def sanitize_code(content: str, language: str) -> SanitizedCode:
    """Strip null bytes, injection attempts, and truncate oversized content."""
    warnings: list[str] = []

    # null bytes don't belong in source files and can be used to smuggle content
    if "\x00" in content:
        content = content.replace("\x00", "")
        warnings.append("Null bytes removed from file content.")

    clean_lines: list[str] = []

    for lineno, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        if any(p.match(stripped) for p in _INJECTION_PATTERNS):
            warnings.append(
                f"Line {lineno}: stripped suspected injection — {stripped[:80]!r}"
            )
        else:
            clean_lines.append(line)

    clean_content = "\n".join(clean_lines)

    if len(clean_content) > MAX_CONTENT_CHARS:
        warnings.append(
            f"Content truncated from {len(clean_content):,} to "
            f"{MAX_CONTENT_CHARS:,} chars."
        )
        clean_content = clean_content[:MAX_CONTENT_CHARS]

    return SanitizedCode(content=clean_content, language=language, warnings=warnings)


def detect_language(path: Path) -> str:
    """Map a file extension to a language name the LLM will understand."""
    mapping = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".java": "java",
        ".go": "go",
        ".rb": "ruby",
        ".php": "php",
        ".cs": "csharp",
        ".cpp": "cpp",
        ".c": "c",
    }
    return mapping.get(path.suffix.lower(), "unknown")
