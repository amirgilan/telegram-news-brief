"""Validate a wizard download and write the deployment settings with private permissions."""
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit


def check_name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[^\x00-\x1f]{1,100}", value):
        raise ValueError("Enter a project name of 1 to 100 characters")
    return value


def prepare(data, output):
    if not isinstance(data, dict):
        raise ValueError("Expected a configuration object")
    data = dict(data)
    data.setdefault("name", "Telegram News Brief")
    data.setdefault("gemini_model", "gemini-3.5-flash-lite")
    name = check_name(data["name"])

    def check(name, pattern):
        value = data.get(name)
        if not isinstance(value, str) or not re.fullmatch(pattern, value):
            raise ValueError(f"Invalid field: {name}")
        return value

    channel = check("channel", r"(?:@[A-Za-z][A-Za-z0-9_]{4,31}|-100[0-9]{6,16})")
    owner = check("owner", r"[1-9][0-9]{0,15}")
    topic = check("topic", r"[^\x00-\x1f]{1,120}")
    language = check("language", r"[^\x00-\x1f]{2,48}")
    keywords = check("keywords", r"[^\x00-\x1f]{0,500}")
    token = check("token", r"[0-9]{5,16}:[A-Za-z0-9_-]{20,140}")
    gemini = check("gemini", r"[A-Za-z0-9_-]{20,300}")
    model = check("gemini_model", r"gemini-[A-Za-z0-9.-]{1,75}")
    notebook = data.get("notebook")
    if type(notebook) is not bool:
        raise ValueError("Invalid NotebookLM option")
    sources = {}
    for kind in ("feeds", "pages", "education_feeds", "education_pages"):
        urls = data.get(kind, [] if kind.startswith("education_") else None)
        if not isinstance(urls, list) or len(urls) > 100:
            raise ValueError("Provide at most 100 URLs per source type")
        for url in urls:
            if not isinstance(url, str) or len(url) > 2048 or re.search(r"\s", url):
                raise ValueError("Invalid source URL")
            try:
                parsed = urlsplit(url)
                port = parsed.port
            except ValueError:
                raise ValueError("Invalid source URL") from None
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or port not in {None, 443}:
                raise ValueError("Sources must be public HTTPS URLs")
        sources[kind] = list(dict.fromkeys(urls))
    if not any(sources.values()):
        raise ValueError("No sources configured")

    def write(name, text):
        with (output / name).open("x") as stream:
            stream.write(text)

    write("config.json", json.dumps({
        "TOPICBRIEF_NAME": name, "TELEGRAM_CHAT_ID": channel, "TOPICBRIEF_OWNER_ID": owner, "TELEGRAM_BOT_TOKEN": token, "GEMINI_API_KEY": gemini, "GEMINI_MODEL": model,
        "NEWS_TOPIC": topic, "NEWS_KEYWORDS": keywords, "NEWS_SUMMARY_LANGUAGE": language,
    }, ensure_ascii=False))
    write("sources.json", json.dumps(sources))
    write("topicbrief.env", f"TELEGRAM_CHAT_ID={channel}\nTOPICBRIEF_OWNER_ID={owner}\nTOPICBRIEF_NOTEBOOKLM={int(notebook)}\n")
    if notebook:
        write("notebook.enabled", "1\n")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        prepare(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]))
    except (ValueError, OSError, IndexError) as error:
        # Avoid reflecting user input or credential-bearing filenames.
        print(f"Configuration could not be prepared ({type(error).__name__}).", file=sys.stderr)
        raise SystemExit(2) from None
