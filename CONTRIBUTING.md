# Contributing

Open an issue with the expected behavior, actual behavior, and relevant versions. Use public example sources or synthetic test data.

Run the local checks before opening a pull request:

```bash
node --test tests/*.mjs
python3 -m compileall -q runtime
find runtime -name '*.sh' -exec bash -n {} \;
```

Keep installer and recovery instructions in sync with runtime changes. Keep tokens, Telegram IDs, private source URLs, browser sessions, and runtime data out of issues and patches.
