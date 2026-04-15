"""Command-line interface for Clean Code Bot."""

import json
import sys
from pathlib import Path

import click
from pydantic import ValidationError as PydanticValidationError

from .config import Settings
from .refactor import RefactorError, RefactorService
from .security import ValidationError, detect_language, sanitize_code, validate_file


@click.group()
@click.version_option(package_name="clean-code-bot")
def cli() -> None:
    """Clean Code Bot — AI-powered code refactoring and documentation tool."""


@cli.command()
@click.argument("file", type=click.Path(exists=False))
@click.option("--output", "-o", default=None, help="Write result to FILE instead of stdout.", metavar="PATH")
@click.option("--provider", default=None, type=click.Choice(["openai", "groq"], case_sensitive=False), help="LLM provider (overrides .env).")
@click.option("--model", default=None, help="Model name (overrides .env).")
@click.option("--show-analysis", is_flag=True, default=False, help="Print the CoT analysis before the refactored code.")
@click.option("--dry-run", is_flag=True, default=False, help="Run analysis only, skip the refactor step.")
def refactor(
    file: str,
    output: str | None,
    provider: str | None,
    model: str | None,
    show_analysis: bool,
    dry_run: bool,
) -> None:
    """Refactor FILE using AI and return clean, documented source code.

    FILE must be a supported source file (.py, .js, .ts, .java, .go, .rb, etc.).

    Examples:

    \b
        clean-code-bot refactor app.py
        clean-code-bot refactor app.py --output app_clean.py
        clean-code-bot refactor app.py --show-analysis --provider groq
        clean-code-bot refactor app.py --dry-run
    """
    # config — CLI flags override whatever's in .env
    overrides: dict = {}
    if provider:
        overrides["llm_provider"] = provider
    if model:
        overrides["model"] = model

    try:
        cfg = Settings(**overrides)  # type: ignore[arg-type]
    except PydanticValidationError as exc:
        _error(f"Config error: {exc}")
        sys.exit(1)

    # validate + sanitize the file before spending any API credits
    try:
        resolved = validate_file(file, max_size_kb=cfg.max_file_size_kb)
    except ValidationError as exc:
        _error(str(exc))
        sys.exit(1)

    raw = resolved.read_text(encoding="utf-8")
    lang = detect_language(resolved)
    sanitized = sanitize_code(raw, lang)

    for w in sanitized.warnings:
        _warn(f"security: {w}")

    _info(f"processing {resolved.name} ({lang}, {len(sanitized.content):,} chars)...")

    service = RefactorService(cfg)

    try:
        if dry_run:
            analysis = service._run_analysis(sanitized.content, sanitized.language)  # noqa: SLF001
            _print_analysis(analysis)
            _success("dry run done — no refactored code produced")
        else:
            _info("running pipeline, this may take a moment...")
            result = service.refactor(sanitized)

            if show_analysis:
                _print_analysis(result.analysis_json)

            if output:
                Path(output).write_text(result.refactored, encoding="utf-8")
                _success(f"written to {output}")
            else:
                click.echo(result.refactored)

    except RefactorError as exc:
        _error(str(exc))
        sys.exit(2)


def _print_analysis(analysis_json: str) -> None:
    try:
        data = json.loads(analysis_json)
    except json.JSONDecodeError:
        click.echo(analysis_json, err=True)
        return

    click.echo(click.style("\n=== CoT Analysis ===", fg="cyan", bold=True), err=True)

    if summary := data.get("summary"):
        click.echo(click.style("Summary: ", fg="cyan") + summary, err=True)

    if issues := data.get("issues"):
        click.echo(click.style("\nIssues:", fg="yellow", bold=True), err=True)
        for item in issues:
            click.echo(f"  [{item.get('type', '?')}] {item.get('description', '')}", err=True)

    if doc_gaps := data.get("doc_gaps"):
        click.echo(click.style("\nDoc gaps:", fg="yellow", bold=True), err=True)
        for gap in doc_gaps:
            click.echo(f"  - {gap}", err=True)

    if improvements := data.get("improvements"):
        click.echo(click.style("\nImprovements:", fg="green", bold=True), err=True)
        for item in improvements:
            click.echo(f"  {item.get('target', '?')}: {item.get('suggestion', '')}", err=True)

    click.echo(click.style("====================\n", fg="cyan"), err=True)


def _info(msg: str) -> None:
    click.echo(click.style(f"[info] {msg}", fg="blue"), err=True)

def _warn(msg: str) -> None:
    click.echo(click.style(f"[warn] {msg}", fg="yellow"), err=True)

def _error(msg: str) -> None:
    click.echo(click.style(f"[error] {msg}", fg="red", bold=True), err=True)

def _success(msg: str) -> None:
    click.echo(click.style(f"[done] {msg}", fg="green", bold=True), err=True)
