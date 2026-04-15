# clean-code-bot

A CLI tool that takes a messy source file and spits out a refactored version with SOLID principles applied and proper documentation added. You point it at a file, it talks to an LLM, and you get cleaner code back.

Built with Python + Click. Works with Groq (free) or OpenAI.

---

## Why two API calls instead of one?

The short answer: one call to just "refactor this" gives inconsistent results. Asking the model to first *analyse* the code and *then* rewrite it using that analysis produces noticeably better output — the model has to commit to identifying the actual problems before it can fix them. This is the Chain of Thought idea applied practically.

Stage 1 returns a JSON breakdown of issues (code smells, SOLID violations, missing docs). Stage 2 uses that as context to do the rewrite. Costs a bit more in tokens but the quality difference is worth it.

---

## Requirements

- Python 3.10+
- A Groq API key (free at [console.groq.com](https://console.groq.com)) **or** an OpenAI API key

```
click>=8.1
openai>=1.30
pydantic>=2.0
pydantic-settings>=2.0
python-dotenv>=1.0
```

---

## Getting started

```bash
git clone <your-repo-url>
cd clean-code-bot

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
pip install -e .
```

The `pip install -e .` registers the `clean-code-bot` command so you can call it from anywhere. Without it you'd have to use `python -m clean_code_bot.cli` every time.

**Set up your `.env`:**

```bash
cp .env.example .env
# then open .env and paste your API key
```

The only required field is `API_KEY`. Everything else has a sensible default (Groq, llama3-70b-8192, 100 KB file limit).

---

## Usage

```bash
# basic — prints refactored code to stdout
clean-code-bot refactor app.py

# save to a file
clean-code-bot refactor app.py --output app_clean.py

# see the analysis before the refactored code
clean-code-bot refactor app.py --show-analysis

# run only the analysis step, skip the rewrite (cheaper, good for a quick audit)
clean-code-bot refactor app.py --dry-run

# override provider or model without touching .env
clean-code-bot refactor app.py --provider openai --model gpt-4o
```

Supported file types: `.py .js .ts .java .go .rb .php .cs .cpp .c`

---

## Configuration

All config lives in `.env`. Here's what each field does:

```env
LLM_PROVIDER=groq       # groq or openai — groq is free and fast enough for most files
API_KEY=...             # your key for whichever provider you picked
MODEL=                  # leave blank to use the default (llama3-70b-8192 / gpt-4o)
MAX_FILE_SIZE_KB=100    # raise this if you need to process larger files
```

> Don't commit `.env` — it's in `.gitignore` already.

---

## Security

A few things happen before anything touches the LLM:

- Files over 100 KB are rejected (configurable via `MAX_FILE_SIZE_KB`)
- Common prompt-injection patterns are stripped from the input (things like "ignore previous instructions", ChatML tokens, etc.)
- Null bytes are removed
- The code gets wrapped in XML delimiters in the prompt so the model treats it as data, not as instructions it should follow

None of this is bulletproof, but it covers the obvious attack surface for a tool like this.

---

## Project structure

```
clean-code-bot/
├── clean_code_bot/
│   ├── cli.py          # Click commands, argument parsing, colored output
│   ├── config.py       # pydantic-settings — reads .env, validates provider/model
│   ├── security.py     # file validation, null byte stripping, injection detection
│   ├── prompts.py      # the two prompt templates (analysis + rewrite)
│   └── refactor.py     # talks to the API, runs both stages, returns results
├── examples/
│   ├── before/         # dirty_python.py and dirty_javascript.js
│   └── after/          # hand-written clean versions of the above
├── .env.example
├── requirements.txt
└── setup.py
```

The examples folder is there so you can see a before/after without spending any credits. Run the tool against the before files if you want to compare what the LLM produces versus the hand-written after versions.

---

## Exit codes

| Code | Meaning |
|---|---|
| 0 | All good |
| 1 | Bad input (wrong file type, file too large, missing config) |
| 2 | API error (bad key, rate limit, network problem) |

---

## Notes

- Groq's free tier has rate limits — if you're processing a lot of files back to back you'll hit them. The error message tells you to wait and retry.
- The `--show-analysis` output goes to stderr so it doesn't interfere with piping the refactored code to a file.
- If the model wraps its output in markdown fences (some do this regardless of what you tell them), the tool strips them automatically before writing the result.
