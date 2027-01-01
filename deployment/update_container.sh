#!/usr/bin/env bash
set -euo pipefail

export GHCR_IMAGE=ghcr.io/canopyflick/manon-pa-bot:latest
export COMPOSE_SERVICE=manon
export CONTAINER_NAME=manon
export COMPOSE_DIR=/home/ben/manon_deployer
export REPO_DIR=/home/ben/Manon-PA_bot
export GIT_BRANCH=main

# Naming an inactive service in "compose up" would opt it back into the stack.
services=$(cd "$COMPOSE_DIR" && docker compose config --services)
export EXTRA_COMPOSE_SERVICES=""
if grep -Fxq manon_api <<<"$services"; then
  export EXTRA_COMPOSE_SERVICES=manon_api
fi

# Invoke shared helper via bash explicitly (avoids shebang failure if this file has CRLF).
exec bash /home/ben/scripts/ghcr-update-container.sh "$@"
