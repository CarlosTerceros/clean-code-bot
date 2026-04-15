"""Package setup — allows `pip install -e .` for local development."""

from setuptools import setup, find_packages

setup(
    name="clean-code-bot",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "click>=8.1",
        "openai>=1.30",
        "pydantic>=2.0",
        "pydantic-settings>=2.0",
        "python-dotenv>=1.0",
    ],
    entry_points={
        "console_scripts": [
            "clean-code-bot=clean_code_bot.cli:cli",
        ],
    },
    python_requires=">=3.10",
)
