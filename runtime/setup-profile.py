"""Collect a Telegram News Brief profile in the server terminal."""
import argparse
import getpass
import os
import sys
from pathlib import Path

from prepare_profile import prepare


def ask(label, default=""):
    suffix = f" [{default}]" if default else ""
    return input(f"{label}{suffix}: ").strip() or default


def urls(label):
    print(f"{label}. Enter one HTTPS URL per line, then press Enter on a blank line.")
    values = []
    while value := input("> ").strip():
        values.append(value)
    return values


def main(output, *, docker=False):
    if not sys.stdin.isatty():
        raise ValueError("Run setup in an interactive terminal.")
    if any((output / name).exists() for name in ("config.json", "sources.json", "topicbrief.env")):
        raise ValueError("A profile already exists. Keep its volume to preserve your existing queue.")
    print("Telegram News Brief setup · Create the bot and channel first. See docs/INSTALL.md.")
    data = {
        "name": ask("Project name", "Telegram News Brief"),
        "token": getpass.getpass("Telegram bot token: ").strip(),
        "channel": ask("Channel @username or numeric ID"),
        "owner": ask("Your numeric Telegram user ID"),
        "gemini": getpass.getpass("Gemini API key: ").strip(),
        "gemini_model": ask("Gemini model ID", "gemini-3.5-flash-lite"),
        "topic": ask("Topic to cover"),
        "language": ask("Summary language", "English"),
        "keywords": ask("Optional keywords, separated by commas"),
        "feeds": urls("News and review feeds (RSS/Atom)"),
        "pages": urls("News and review listing pages"),
        "education_feeds": urls("Educational feeds (RSS/Atom)"),
        "education_pages": urls("Educational listing pages"),
        "notebook": not docker and ask("Install optional NotebookLM support? (y/N)", "n").lower() == "y",
    }
    prepare(data, output)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("output", type=Path)
        parser.add_argument("--docker", action="store_true")
        args = parser.parse_args()
        main(args.output, docker=args.docker)
    except (EOFError, KeyboardInterrupt, ValueError, OSError) as error:
        print(f"Setup stopped: {error if isinstance(error, ValueError) else type(error).__name__}", file=sys.stderr)
        raise SystemExit(2) from None
