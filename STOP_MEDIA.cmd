@echo off
cd /d "%~dp0"
docker compose -p homecore-community-media -f "%~dp0compose.media.yml" stop
echo This stops HomeCore Jellyfin only. No volumes are removed.
pause
