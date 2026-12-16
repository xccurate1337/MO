@echo off
chcp 65001 > nul
cd /d "%~dp0"
docker start ollama > nul 2>&1
docker compose up -d --build
start http://localhost:8080
