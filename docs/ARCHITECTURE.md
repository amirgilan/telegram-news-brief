# Telegram News Brief architecture

```mermaid
flowchart LR
    A[RSS / Atom / public article listings] --> B[Review worker]
    B --> C[Topic and keyword selection]
    C --> D[Gemini summary]
    D --> E[Private Telegram preview]
    E -->|Owner approves| F[Telegram channel]
    E -->|Owner rejects| G[Persist decision]
    B <--> H[Local JSON state]
    B <-->|Job and audio files| I[Optional NotebookLM browser worker]
```

One Ubuntu installation runs one review worker and uses one Telegram token. systemd runs the worker as `topicbrief`. It polls Telegram for commands and approvals and scans sources hourly and on demand. News and educational groups take turns when both have eligible items. The worker stages at most one preview per scan and tracks duplicate URLs. Scans consider dated articles from the last two days; a listing that exposes only undated links may require an RSS alternative.

The owner ID is checked against the sender and the private chat before any moderation action. A generated summary goes to the owner's private chat. After approval, the worker copies that message to the configured channel. It records uncertain sends as `previewing`, `delivering` or `publishing`; check Telegram before manually recovering one of these states.

| Location | Contents |
| --- | --- |
| `/opt/topicbrief` | Installed source, virtual environment and optional browser binaries |
| `/etc/topicbrief.env` | Channel destination, owner ID and feature flags |
| `/var/lib/topicbrief` | Mode-0600 profile with credentials, sources and approval state |
| `/var/lib/topicbrief-browser` | Optional isolated browser and Google login profile |
| `/var/lib/topicbrief-bridge` | Optional job and audio files shared between the services |
| systemd journal | Service status and errors |

The optional server-side browser worker uses a separate Unix account. Its Google profile is private to that account. VNC is bound to loopback for initial sign-in through SSH. The static browser setup wizard is an alternative UI and creates a private JSON download. Normal operation needs no inbound web port.

## Backup and recovery

Keep the Git commit ID and a private, encrypted copy of `/etc/topicbrief.env` and installed state directories. Stop the review service and optional browser service before taking a consistent copy, and restart them after. Preserve source settings, review decisions and any pending jobs. The private profile contains credentials and must stay out of Git.

On a replacement Ubuntu host, install the corresponding Git revision with the same profile settings. Keep the old poller stopped and stop the new worker before replacing its state. Restore data ownership to the corresponding service accounts on the new server. Re-authenticate the optional browser worker if needed. Start the services, check logs, and verify with a private Telegram preview. Inspect the destination channel before recovering a job left in an uncertain send state.
