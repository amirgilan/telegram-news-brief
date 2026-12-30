# Install Telegram News Brief on your own server

## 1. Create your Telegram bot and channel

1. Open [BotFather](https://t.me/BotFather), send `/newbot`, and follow the prompts for display name and username. Save the token in your password manager. Anyone with it can control the bot.
2. Open the new bot's private chat, press **Start**, and send it a message. The bot needs this conversation to send previews.
3. Create a channel in Telegram. Under **Manage Channel → Administrators**, add your bot and allow it to post messages. For a first test, use a dedicated channel. If it has a public username, enter it as `@your_channel`. For a private channel, enter its numeric `-100…` chat ID.
4. Find your numeric user ID via the official [Telegram Bot API](https://core.telegram.org/bots/api#getupdates). Before the worker starts, a fresh bot's `getUpdates` result contains `message.from.id` after you message it. For a private channel, publish a test message in that channel while the bot is an administrator, then look for `channel_post.chat.id`. Use the following in a private terminal with Python 3. The command prompts for the token and prints only IDs.

```bash
python3 - <<'PY'
import getpass, json, urllib.request
token = getpass.getpass("Bot token: ")
try:
    with urllib.request.urlopen(
        f"https://api.telegram.org/bot{token}/getUpdates", timeout=15
    ) as response:
        updates = json.load(response)["result"]
except Exception:
    raise SystemExit("Telegram lookup failed. Verify the token and use a fresh bot without another poller.")
for update in updates:
    if "message" in update and update["message"]["chat"]["type"] == "private":
        print("Private sender ID:", update["message"]["from"]["id"])
    if "channel_post" in update:
        print("Channel ID:", update["channel_post"]["chat"]["id"])
PY
```

5. Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey). Keep it private. Choose a model available to your account. AI usage is subject to your account's quotas and billing settings.

## 2. Connect and install

Use a fresh Ubuntu server with systemd, sudo access and outbound HTTPS. Connect with SSH using the host fingerprint supplied by your provider. Use a dedicated bot token for this server.

```bash
sudo apt-get update
sudo apt-get install -y git python3
git clone --branch v0.2.1 --depth 1 https://github.com/amirgilan/telegram-news-brief.git
cd telegram-news-brief
sudo bash runtime/install-profile.sh
```

The installer asks for the project name, token, destination channel, your user ID, Gemini key and model, topic, language, keywords and sources. Secret input is hidden. Enter one HTTPS URL per line in each source group, then press Enter on a blank line to move on. You can leave a group empty. Use an RSS/Atom endpoint in a feed group and a public index of articles in a listing-page group. Prefer feeds with publication dates.

For a healthcare channel, use a topic such as **Clinical research and public health**. Enter public publisher feeds and educational listings you trust. Start with a narrow set. Keywords are comma-separated and optional. Start with a source that has a recent item so you can test the entire approval path. Summaries still need editorial review before publication.

The optional browser wizard can export the same private profile. Run `python3 -m http.server 8072 --bind 127.0.0.1 --directory web` on your computer, open `http://127.0.0.1:8072`, and follow the generated SSH instructions. Keep the profile outside Git.

## 3. Verify the first post

1. Check `sudo systemctl status topicbrief-review`.
2. Send `/start` in the bot's private chat. The reply includes your project name.
3. Send `/scan`. A matching recent article appears with **Publish** and **Reject** buttons. Approve a preview, then confirm it reached the destination channel. Use `sudo journalctl -u topicbrief-review -f` to diagnose problems.
4. If there is no preview, check the feed URL, publication date and keywords. Check that your numeric user ID is correct, the bot can post, and the Gemini model and key are available. Run only one poller per token.

## 4. Optional NotebookLM audio

If enabled, run `ssh -L 5905:127.0.0.1:5905 your-user@your-server` on your computer, then run `sudo /opt/topicbrief/login.sh` on the server. Connect your VNC client to `127.0.0.1:5905`, log in with a dedicated account, close Chromium and confirm login in the SSH session. In the bot, send `/nlm en https://publisher.example/article` or use `fa` for Persian. Review the private audio before publishing.
