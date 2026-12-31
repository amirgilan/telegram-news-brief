"""Single-poller approval queue and bridge for the reusable deployment."""
import json
import os
import time
from pathlib import Path
from uuid import uuid4

import requests

import news


def main():
    state_dir = Path(os.environ["NEWS_DATA_DIR"])
    profile = state_dir / "config.json"
    if not profile.is_file():
        raise SystemExit("No bot profile found. Complete the setup before starting the worker.")
    config = json.loads(profile.read_text())
    token = config["TELEGRAM_BOT_TOKEN"]
    channel = os.environ.get("TELEGRAM_CHAT_ID") or config["TELEGRAM_CHAT_ID"]
    owner = int(os.environ.get("TOPICBRIEF_OWNER_ID") or config["TOPICBRIEF_OWNER_ID"])
    shared = Path(os.getenv("TOPICBRIEF_BRIDGE_DIR", "/var/lib/dcnlm-bridge"))
    state_path = state_dir / "review.json"
    state = news.load(state_path)
    items = state.setdefault("items", {})
    seen = state.setdefault("seen", {})
    os.environ["NEWS_PROFILE"] = "custom"
    for key in ("NEWS_TOPIC", "NEWS_KEYWORDS", "NEWS_SUMMARY_LANGUAGE", "GEMINI_MODEL"):
        if key in config:
            os.environ.setdefault(key, config[key])
    os.umask(0o077)
    notebook_enabled = os.getenv("TOPICBRIEF_NOTEBOOKLM", "1") == "1"

    def save():
        news.save(state_path, state)

    def telegram(method, *, files=None, **fields):
        response = requests.post(
            f"https://api.telegram.org/bot{token}/{method}",
            **({"data": fields, "files": files} if files else {"json": fields}),
            timeout=180 if files else 30,
        )
        result = response.json()
        if not result.get("ok"):
            raise ValueError(f"Telegram {method} failed with HTTP {response.status_code}")
        return result["result"]

    def review(item_id, message):
        buttons = [[{"text": "Publish", "callback_data": f"yes:{item_id}"},
                    {"text": "Reject", "callback_data": f"no:{item_id}"}]]
        return telegram("sendMessage", chat_id=owner, text=message[:3900],
                        reply_markup={"inline_keyboard": buttons})["message_id"]

    def scan():
        now = news.datetime.now(news.TEHRAN)
        configured = news.load(state_dir / "sources.json")
        news_sources = news.configured_sources(state_dir)
        education_sources = tuple(
            (prefix + news.urlsplit(url).hostname, url)
            for kind, prefix in (("education_feeds", news.CUSTOM_SOURCE_PREFIX),
                                 ("education_pages", news.CUSTOM_PAGE_PREFIX))
            for url in configured.get(kind, [])
        )
        lanes = [("News", news_sources), ("Education", education_sources)]
        if state.get("last_lane") == "News":
            lanes.reverse()
        for label, sources in lanes:
            for source in sources:
                articles, ok = news.read_source(source)
                if not ok:
                    print(f"TopicBrief: could not read {source[0]}", flush=True)
                    continue
                for key, article in news.unique_articles(articles, now, 2):
                    if key in seen or not news.relevant_article(article):
                        continue
                    summary = news.summarize(article, config["GEMINI_API_KEY"])
                    item_id = uuid4().hex
                    items[item_id] = {"status": "previewing", "url": article.url, "lane": label}
                    seen[key] = item_id
                    save()
                    message = review(item_id, f"{label} · {article.title}\n\n{summary}\n\n{article.url}")
                    items[item_id].update(message=message, status="pending")
                    state["last_lane"] = label
                    save()
                    return True
        return False

    def handle(update):
        message = update.get("message", {})
        cb = update.get("callback_query")
        origin = cb.get("message", {}).get("chat", {}) if cb else message.get("chat", {})
        actor = cb.get("from", {}) if cb else message.get("from", {})
        if origin.get("type") != "private" or origin.get("id") != owner or actor.get("id") != owner:
            return
        if cb:
            telegram("answerCallbackQuery", callback_query_id=cb["id"])
            action, _, item_id = cb.get("data", "").partition(":")
            item = items.get(item_id, {})
            if item.get("status") != "pending" or action not in {"yes", "no"}:
                return
            # Preserve uncertainty if the API times out after accepting the copy.
            item["status"] = "publishing" if action == "yes" else "rejected"
            save()
            if action == "yes":
                result = telegram("copyMessage", chat_id=channel, from_chat_id=owner, message_id=item["message"])
                item.update(status="published", channel_message=result["message_id"])
                save()
        else:
            command = message.get("text", "").strip()
            if command == "/start":
                name = config.get("TOPICBRIEF_NAME", "TopicBrief")
                telegram("sendMessage", chat_id=owner,
                         text=f"{name} is running. Use /scan to check your sources now. "
                              "Only items you approve are published.")
                return
            if command == "/scan":
                if not scan():
                    telegram("sendMessage", chat_id=owner, text="No new matching articles were found.")
                return
            parts = command.split(maxsplit=2)
            if len(parts) < 3 or parts[0] != "/nlm" or parts[1] not in {"en", "fa"}:
                return
            if not notebook_enabled:
                telegram("sendMessage", chat_id=owner, text="NotebookLM is disabled on this installation.")
                return
            url = news.canonical(parts[2])
            if not url or news.urlsplit(url).scheme != "https":
                telegram("sendMessage", chat_id=owner, text="Use /nlm en https://publisher.example/article")
                return
            # Apply the same public URL validation as the source reader.
            news.validate_public_feed(url)
            item_id = uuid4().hex
            items[item_id] = {"status": "generating", "url": url, "language": parts[1]}
            save()
            path = shared / "in" / f"{item_id}.json"
            temp = path.with_suffix(".partial")
            temp.write_text(json.dumps({"url": url, "language": parts[1], "format": "Deep Dive"}))
            temp.chmod(0o640)
            temp.replace(path)
            telegram("sendMessage", chat_id=owner, text=f"NotebookLM request queued: {item_id}")

    def deliver():
        for item_id, item in items.items():
            if item["status"] != "generating":
                continue
            audio = shared / "out" / f"{item_id}.audio"
            result = shared / "out" / f"{item_id}.json"
            if not result.is_file() or audio.is_symlink() or not audio.is_file():
                continue
            if not 0 < audio.stat().st_size <= 48 * 1024 * 1024:
                item["status"] = "invalid-audio"
                save()
                continue
            extension = json.loads(result.read_text()).get("extension", ".m4a")
            if extension not in {".m4a", ".mp3", ".wav", ".ogg"}:
                extension = ".m4a"
            item["status"] = "delivering"
            save()
            markup = {"inline_keyboard": [[{"text": "Publish", "callback_data": f"yes:{item_id}"},
                                            {"text": "Reject", "callback_data": f"no:{item_id}"}]]}
            with audio.open("rb") as content:
                sent = telegram("sendAudio", files={"audio": ("NotebookLM" + extension, content)},
                                chat_id=owner, caption=f"NotebookLM Audio Overview\n{item['url']}",
                                reply_markup=json.dumps(markup))
            item.update(status="pending", message=sent["message_id"])
            save()

    next_scan = 0
    while True:
        try:
            if time.monotonic() >= next_scan:
                next_scan = time.monotonic() + int(os.getenv("TOPICBRIEF_SCAN_SECONDS", "3600"))
                scan()
            deliver()
            for update in telegram("getUpdates", offset=state.get("offset", 0), timeout=10,
                                   allowed_updates=["message", "callback_query"]):
                state["offset"] = update["update_id"] + 1
                save()
                handle(update)
        except (OSError, ValueError, requests.RequestException) as error:
            print(f"TopicBrief review loop: {type(error).__name__}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()
