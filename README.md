<div align="center">
  <img src="docs/assets/news-brief-logo.svg" width="96" alt="Telegram News Brief logo">
  <h1>Telegram News Brief</h1>
  <p><strong>A self-hosted Telegram news bot with private editorial approval.</strong></p>
  <p>
    <a href="https://github.com/amirgilan/telegram-news-brief/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/amirgilan/telegram-news-brief"></a>
    <a href="LICENSE"><img alt="License: Apache 2.0" src="https://img.shields.io/badge/license-Apache%202.0-blue"></a>
    <a href="https://github.com/amirgilan/telegram-news-brief/actions/workflows/ci.yml"><img alt="CI status" src="https://github.com/amirgilan/telegram-news-brief/actions/workflows/ci.yml/badge.svg"></a>
    <a href="https://github.com/amirgilan/telegram-news-brief/graphs/contributors"><img alt="Contributors" src="https://img.shields.io/github/contributors/amirgilan/telegram-news-brief"></a>
    <a href="https://github.com/amirgilan/telegram-news-brief/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/amirgilan/telegram-news-brief"></a>
    <a href="docs/INSTALL.md#2-connect-and-install"><img alt="Ubuntu guided installer" src="https://img.shields.io/badge/Ubuntu-guided%20installer-e95420"></a>
  </p>
  <p><a href="#how-it-works">How it works</a> · <a href="#why-telegram-news-brief">Why Telegram News Brief?</a> · <a href="#getting-started">Getting started</a> · <a href="https://github.com/amirgilan/telegram-news-brief/wiki">Wiki</a> · <a href="#docker-compose">Docker Compose</a> · <a href="#screenshots">Screenshots</a> · <a href="#get-involved">Get involved</a></p>
</div>

Run a news channel about a topic you care about. Choose public news and educational sources, let Gemini draft a brief, and approve it in a private Telegram chat before it goes to your channel.

## How it works

![Animated workflow: sources, Gemini draft, private approval, Telegram channel](docs/assets/editorial-workflow.gif)

The review service reads public HTTPS RSS and Atom feeds and supported article listing pages. An RSS feed is optional. Listings need recognizable, dated article entries. Login-only pages, paywalls, and sites that require JavaScript rendering may need a public publisher feed or another supported listing. [Read the architecture and recovery guide](docs/ARCHITECTURE.md).

## Why Telegram News Brief?

- **Pick your sources.** Use separate news and education groups for a topic such as clinical research or enterprise hardware.
- **Review before publishing.** Drafts arrive privately with **Publish** and **Reject** controls.
- **Use your own server.** The guided Ubuntu installer collects your settings, installs dependencies, and starts the systemd service.
- **Choose a summary language.** Set it during installation. [Optional NotebookLM audio](docs/INSTALL.md#4-optional-notebooklm-audio) supports English and Persian.

## Getting started

Create a Telegram bot, give it posting permission in your channel, and obtain a Gemini API key. [The step-by-step guide](docs/INSTALL.md#1-create-your-telegram-bot-and-channel) shows how to do all three.

On your Ubuntu server:

```bash
sudo apt-get update && sudo apt-get install -y git python3
git clone --branch v0.2.1 --depth 1 https://github.com/amirgilan/telegram-news-brief.git
cd telegram-news-brief
sudo bash runtime/install-profile.sh
```

The installer prompts for your settings and hides token and API-key input. Then send `/start` and `/scan` in your bot's private chat. Approve a preview to publish your first post.

## Docker Compose

With Docker and the Compose plugin installed, clone the repository's default branch and run:

```bash
git clone https://github.com/amirgilan/telegram-news-brief.git
cd telegram-news-brief
docker compose build
docker compose run --rm bot python /app/setup-profile.py /state --docker
docker compose up -d
docker compose logs -f bot
```

The setup command prompts for your Telegram and Gemini credentials without echoing them. The bot starts after setup and runs without exposed ports. Send `/start` and `/scan` to start reviewing posts in Telegram. Use a dedicated bot token if you already have another Telegram bot instance running.

The Compose volume `bot-state` holds the private settings, pending approvals, and publication history. It survives `docker compose restart` and container recreation. Keep the same Compose project name and volume when upgrading. Back up this volume privately and avoid `docker compose down -v`, which deletes it.

For NotebookLM audio, follow the [Ubuntu installation guide](docs/INSTALL.md#4-optional-notebooklm-audio).

## Screenshots

**Browser setup wizard.** An optional alternative to terminal setup. Configure your news and education sources and export a private installation profile.

[![Telegram News Brief setup wizard showing source and editorial settings](docs/assets/setup-wizard.png)](docs/INSTALL.md#2-connect-and-install)

## Project origin

This project started as a personal effort to keep up with news and learning resources I cared about. I built it with the help of OpenAI Codex, which assisted with writing the code and documentation.

## Get involved

[Report an issue or suggest an improvement](https://github.com/amirgilan/telegram-news-brief/issues) · [Contributing guide](CONTRIBUTING.md) · [Security reporting](SECURITY.md) · [Changelog](CHANGELOG.md)
