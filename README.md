# TopicBrief · Self-hosted Telegram news bot

Turn RSS feeds and public article listings into a curated Telegram channel. TopicBrief finds recent articles on your topic, drafts summaries with Gemini, and sends them to your private Telegram chat. You decide what gets published.

[**Install on Ubuntu**](docs/INSTALL.md) · [Architecture and recovery](docs/ARCHITECTURE.md) · [Download v0.2.0](https://github.com/amirgilan/topicbrief/archive/refs/tags/v0.2.0.zip)

![TopicBrief workflow: sources to private Telegram preview to approved channel post](docs/assets/editorial-workflow.svg)

## Install on your server

**You’ll need** an Ubuntu server with sudo access, a Telegram bot created through BotFather, a channel where that bot can post, and a Gemini API key. The [beginner’s guide](docs/INSTALL.md#1-create-your-telegram-bot-and-channel) walks through creating each one and finding your Telegram IDs.

Run this on the Ubuntu server:

```bash
sudo apt-get update && sudo apt-get install -y git python3
git clone --branch v0.2.0 --depth 1 https://github.com/amirgilan/topicbrief.git
cd topicbrief
sudo bash runtime/install-profile.sh
```

The automated installer asks for your project name, Telegram settings, Gemini key, and source URLs. It installs the runtime, saves the private configuration, and starts the systemd service. Token and API-key prompts hide your input.

**First post:** send `/start` and `/scan` in your bot’s private chat, then select **Publish** on a preview. Use a source with a recent item for this first check.

## How it works

| Step | What TopicBrief does |
| --- | --- |
| Collect | Reads RSS, Atom, and supported public listings from separate news and education groups. |
| Select | Looks for recent articles and applies your optional keywords. |
| Draft | Uses Gemini to summarize a matching article in your chosen language. |
| Review | Sends the draft and source link to your private Telegram chat. |
| Publish | Copies the preview to your channel after you approve it. |

**Example:** For a clinical research roundup, add research updates as news sources and public teaching resources as education sources. Start with one recent feed, verify the first post, then expand your source list.

## Documentation

- [Installation and Telegram setup](docs/INSTALL.md)
- [Architecture, service files, and backup and recovery](docs/ARCHITECTURE.md)
- [Optional NotebookLM audio workflow](docs/INSTALL.md#4-optional-notebooklm-audio)
- [Changelog](CHANGELOG.md)
