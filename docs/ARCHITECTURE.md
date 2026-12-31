# Architecture and trust boundary
The Python HTTP process binds to 127.0.0.1:8790. HTML contains a random per-process token; APIs require that token and validate the request Host, Origin and Fetch-Site. Static resources ship locally. JavaScript renders the state in the browser. The process samples CPU/RAM/disks every 15 seconds and probes Docker/WSL/Jellyfin every 30 seconds; the last 120 samples are in memory. Docker and PowerShell commands are fixed, not fed user input. Local rule-based advisors consume numeric aggregates; they make no provider requests.
 
```text
Browser (same origin)
    | HTTP / JSON, per-process token
    v
Local Python server
    |-- host probes (OS, Docker, local Jellyfin)
    |-- local advisors (rules)
    |-- SQLite: subscription plans and settings
    |-- managed files + root Markdown
    `-- ZIP snapshot of database, files and notes
```

Jellyfin is a separate optional Compose service on 127.0.0.1:8097. The Python server does not start/stop it. Snapshots are database backup plus managed file copies and CRC-checked ZIPs. Edits by other local applications during a snapshot are not a transactional filesystem backup. Maintain independent copies. No remote account/authentication, encryption at rest or multi-user separation; trusted single-user workstation only.
