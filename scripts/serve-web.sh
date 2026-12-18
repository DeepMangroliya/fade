#!/usr/bin/env bash
cd "$(dirname "$0")/../web" || exit 1
exec npm run dev -- --port 5173 --strictPort
