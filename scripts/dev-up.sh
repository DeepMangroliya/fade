#!/usr/bin/env bash
# Start the local stack: Docker emulators, the Firestore emulator, and Ollama with the two models.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose -f deploy/local/docker-compose.yml up -d
if ! nc -z localhost 8081 >/dev/null 2>&1; then
  nohup gcloud emulators firestore start --host-port=localhost:8081 > .firestore-emulator.log 2>&1 &
fi
if ! nc -z localhost 11434 >/dev/null 2>&1; then
  nohup env OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 OLLAMA_KEEP_ALIVE=1h OLLAMA_MAX_LOADED_MODELS=2 ollama serve > .ollama.log 2>&1 &
  sleep 2
fi
ollama pull nomic-embed-text >/dev/null
ollama pull qwen2.5:3b >/dev/null
for port in 9050 4443 6379 6006 8081 11434; do
  until nc -z localhost "$port" >/dev/null 2>&1; do sleep 1; done
done
echo "local stack ready"
