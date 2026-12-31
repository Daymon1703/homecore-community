# HomeCore Community

A lightweight, local-first operations dashboard for a personal Windows or Linux computer, homelab or small home server. Built with Python's standard library, SQLite, plain JavaScript and CSS. No account, external AI service, paid API, or web framework is required.

[Русская документация](README.ru.md) · [Architecture](docs/ARCHITECTURE.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## What it does

- CPU, RAM, disk space and a short rolling metric history; actual measurements or unavailable values.
- Read-only probes of Docker Engine, WSL command availability and optional Jellyfin.
- Local file vault, root Markdown notes compatible with Obsidian, and verified ZIP backup snapshots.
- Manual subscription bookkeeping in RUB and electricity cost estimates.
- Three deterministic diagnostic advisors: infrastructure, data protection and costs. No external model or autonomous system changes. The animated network is decorative.
- Optional independent Jellyfin Compose service; no media is bundled.

## Quick start

Requires Python 3.10+ and a modern browser. Clone/download the source into a separate directory with enough disk space. On Windows run `START_HOMECORE.cmd` or:

```powershell
py -3 server.py --no-browser
```

On Linux:

```sh
python3 server.py --no-browser
```

Open **http://127.0.0.1:8790/**. Stop with Ctrl+C in the application console. The default `data-community/` is created at first start. For an isolated instance, specify a new empty directory and an unused port: `python3 server.py --data ./sandbox --port 8791 --no-browser`. Do not point it at an existing personal HomeCore instance.

## Backup and recovery

Create a snapshot from Files & snapshots; download it to another physical disk. The ZIP contains SQLite, managed files and root Markdown notes but excludes media, Docker volumes, nested notes and Obsidian settings. Do not treat a same-disk snapshot as protection from device loss.

Before recovery, run `python backup_verify.py snapshot.zip` (optional `--sha256 <recorded-digest>` or `--json`). See [backup verification and recovery](docs/RECOVERY.md). This checks structure, ZIP integrity and the SQLite copy without modifying live data.

To test recovery, extract **your own trusted** ZIP into a new empty directory (not the live data folder). Start a second instance on a different port with `--data <restored-folder> --port 8791 --no-browser`. Open a known file, note and subscription. Never overwrite live data from an unverified archive.

## Optional media service

With Docker Compose installed and engine running, from a separate Community directory:
```sh
docker compose -p homecore-community-media -f compose.media.yml config
docker compose -p homecore-community-media -f compose.media.yml up -d
```
Check disk space and Docker storage before downloading. Page: http://127.0.0.1:8097/. Add authorized media to `media-community/films` and `media-community/series`. Stop with `docker compose -p homecore-community-media -f compose.media.yml stop`; does not remove volumes. Review the upstream Jellyfin license and image before deploying. The media service is not automatically installed or started.

## Test

```sh
python -m unittest discover -s tests -v
node --check web/app.js
node tests/check_ui11_logic.js
```

The Python test suite uses isolated temporary folders and loopback sockets. Node.js is optional for runtime. Browser test (`python tests/check_browser.py`) additionally requires Playwright and a Chromium browser; it is not part of the default runtime.

## Safety and limitations

Local loopback only; do not bind publicly or proxy to the internet. This is a single-user utility, not a multi-tenant server. API calls require a per-process token and check Host/Origin. A hostile local process is outside its security boundary. Do not store confidential employer data or credentials. Backups have a 512 MiB input limit, uploaded files a 64 MiB limit, note creation 24 KiB and preview 64 KiB. No automated remote actions, distributed monitoring, hardware sensors or long-term telemetry yet. Windows behavior should also be checked on the actual device; CI covers the automated suite, not a real deployment.

## Development

Initial Community release candidate derived from the author's working personal project. Contributions are welcome once the repository is published. See [Contributing](CONTRIBUTING.md). Current roadmap: add portable service probes, localize the interface, and add durable metric history. These are plans, not shipped features.
