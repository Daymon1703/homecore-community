@echo off
setlocal
cd /d "%~dp0"
title HOMECORE - OPTIONAL JELLYFIN
echo Only starts HomeCore's optional Jellyfin container.
echo Docker must be running. Downloading Docker images may use system disk C:.
echo Check actual Docker disk location and free space FIRST.
echo Media files must be owned or obtained with permission. Local access ONLY.
choice /C YN /M "Have you checked Docker disk space and want to download/start Jellyfin"
if errorlevel 2 exit /b 1
docker info >nul 2>nul
if errorlevel 1 (
  echo Docker engine is not available. Start Docker Desktop manually.
  pause
  exit /b 1
)
docker compose -p homecore-community-media -f "%~dp0compose.media.yml" config
if errorlevel 1 (
  echo Compose configuration failed. No container started.
  pause
  exit /b 1
)
docker compose -p homecore-community-media -f "%~dp0compose.media.yml" up -d
if errorlevel 1 (
  echo Launch failed. Check Docker output; do not prune or reset Docker.
  pause
  exit /b 1
)
docker compose -p homecore-community-media -f "%~dp0compose.media.yml" ps
echo Open http://127.0.0.1:8097/ after Jellyfin is ready.
pause
