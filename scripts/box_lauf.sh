#!/usr/bin/env bash
# Täglicher ARGUS-GRID-Lauf auf der Box (ersetzt den GitHub-Actions-Zeitplan).
# Empfohlen: 5:30 Europe/Berlin, damit der Morgenbericht um 7:45 frische Szenarien hat.
#
# Aufruf (nach dem Merge, feste Arbeitskopie):
#   /workspace/argus-grid-routine/scripts/box_lauf.sh
#
# Umgebung (optional):
#   ARGUS_DIR          Arbeitskopie (Standard: /workspace/argus-grid-routine)
#   ARGUS_VENV         Python-venv (Standard: /workspace/argus-venv)
#   ARGUS_OLLAMA_DIR   Ollama-Installation (Standard: /workspace/bra18-ollama)
#   ARGUS_LOG_DIR      Logverzeichnis (Standard: /workspace/argus-box-logs)
#   ARGUS_FORCE=1      Same-Day-Skip umgehen
#   ARGUS_SKIP_COMMIT=1 / ARGUS_SKIP_PUSH=1   für Testläufe
#   ARGUS_PUSH_BRANCH  Ziel-Branch auf GitHub (Standard: main); vorher Fast-Forward der Arbeitskopie darauf
#   ARGUS_SKIP_SYNC=1  Fetch/Fast-Forward vor dem Lauf überspringen
#   ARGUS_KEEP_OLLAMA=1  von uns gestarteten Ollama-Server nach dem Lauf nicht stoppen
set -euo pipefail

REPO_DIR="${ARGUS_DIR:-/workspace/argus-grid-routine}"
VENV="${ARGUS_VENV:-/workspace/argus-venv}"
OLLAMA_DIR="${ARGUS_OLLAMA_DIR:-/workspace/bra18-ollama}"
LOG_DIR="${ARGUS_LOG_DIR:-/workspace/argus-box-logs}"
LOCK="${ARGUS_LOCK:-/tmp/argus-box-lauf.lock}"
HOST="${OLLAMA_HOST:-http://127.0.0.1:11434}"
MODEL="${OLLAMA_MODEL:-qwen3:14b}"
TZ_BERLIN="Europe/Berlin"

mkdir -p "$LOG_DIR"
TAG="$(TZ=$TZ_BERLIN date +%F)"
LOG="$LOG_DIR/box_lauf-${TAG}.log"
exec > >(tee -a "$LOG") 2>&1

log() { printf '%s %s\n' "$(TZ=$TZ_BERLIN date '+%Y-%m-%d %H:%M:%S %Z')" "$*"; }

exec 9>"$LOCK"
if ! flock -n 9; then
  log "ABBRUCH: Lauf läuft bereits (Lock $LOCK)."
  exit 2
fi

START_EPOCH=$(date +%s)
log "Start. Arbeitskopie: $REPO_DIR"
cd "$REPO_DIR"

# Same-Day-Skip: data.json schon vom heutigen Berliner Tag?
if [ "${ARGUS_FORCE:-}" != "1" ]; then
  if ! "$VENV/bin/python" - "$TAG" <<'PY'
import json, sys
from datetime import datetime
from zoneinfo import ZoneInfo
heute = sys.argv[1]
try:
    ts = json.load(open("data.json", encoding="utf-8")).get("timestamp", "")
    stand = datetime.fromisoformat(ts).astimezone(ZoneInfo("Europe/Berlin")).date().isoformat()
except Exception:
    stand = None
sys.exit(0 if stand == heute else 1)
PY
  then
    :
  else
    log "SKIP: data.json ist bereits von $TAG (ARGUS_FORCE=1 erzwingt einen Lauf)."
    exit 0
  fi
fi

PYTHON="$VENV/bin/python"
if [ ! -x "$PYTHON" ]; then
  log "ABBRUCH: venv nicht gefunden ($VENV)."
  exit 1
fi

# Sammler auf sarah: gesammelte Feed-Einträge abholen (Zusatzeingabe, nie fatal; Ziel ARGUS_SARAH_DIR)
if [ -x "$REPO_DIR/scripts/sarah_abholen.sh" ]; then
  timeout 240 "$REPO_DIR/scripts/sarah_abholen.sh" || log "HINWEIS: Abholen von sarah ohne Erfolg; Lauf geht ohne Zusatzeingabe weiter."
fi

export OLLAMA_HOST="$HOST"
export OLLAMA_MODEL="$MODEL"
export OLLAMA_MODELS="${OLLAMA_MODELS:-$OLLAMA_DIR/models}"
export PATH="$OLLAMA_DIR/bin:$PATH"
export LLM_ENABLED="${LLM_ENABLED:-true}"
export OLLAMA_THINK="${OLLAMA_THINK:-false}"
export OLLAMA_NUM_THREAD="${OLLAMA_NUM_THREAD:-4}"
export OLLAMA_TIMEOUT="${OLLAMA_TIMEOUT:-900}"
export SZENARIEN_ENABLED="${SZENARIEN_ENABLED:-true}"
export SZENARIEN_TIMEOUT="${SZENARIEN_TIMEOUT:-1500}"
export SZENARIEN_NUM_CTX="${SZENARIEN_NUM_CTX:-12288}"

OLLAMA_PID=""
stop_ollama() {
  if [ -n "$OLLAMA_PID" ] && [ "${ARGUS_KEEP_OLLAMA:-}" != "1" ]; then
    log "Stoppe von diesem Lauf gestarteten Ollama-Server (pid $OLLAMA_PID)."
    kill "$OLLAMA_PID" 2>/dev/null || true
    wait "$OLLAMA_PID" 2>/dev/null || true
    OLLAMA_PID=""
  fi
}
trap stop_ollama EXIT

ollama_ok() { curl -sf "${HOST}/api/tags" >/dev/null 2>&1; }

if ollama_ok; then
  log "Ollama läuft bereits unter $HOST."
else
  if [ ! -x "$OLLAMA_DIR/bin/ollama" ]; then
    log "HINWEIS: Ollama nicht gefunden ($OLLAMA_DIR/bin/ollama). Pipeline läuft ohne Modell."
    export LLM_ENABLED=false
    export SZENARIEN_ENABLED=false
  else
    log "Starte Ollama ($OLLAMA_DIR/bin/ollama serve)."
    nohup "$OLLAMA_DIR/bin/ollama" serve >>"$LOG_DIR/ollama-serve.log" 2>&1 &
    OLLAMA_PID=$!
    ok=0
    for i in $(seq 1 30); do
      if ollama_ok; then ok=1; break; fi
      sleep 1
    done
    if [ "$ok" != 1 ]; then
      log "HINWEIS: Ollama-Start ohne Erfolg. Pipeline läuft ohne Modell."
      export LLM_ENABLED=false
      export SZENARIEN_ENABLED=false
      stop_ollama
    else
      log "Ollama bereit."
    fi
  fi
fi

if [ "${ARGUS_SKIP_SYNC:-}" != "1" ]; then
  unset GH_TOKEN || true
  if [ -n "${GITHUB_TOKEN:-}" ]; then
    timeout 60 git -c credential.helper= fetch "https://x-access-token:${GITHUB_TOKEN}@github.com/coolerfisch/argus-grid.git" \
      "+refs/heads/${ARGUS_PUSH_BRANCH:-main}:refs/remotes/origin/${ARGUS_PUSH_BRANCH:-main}" 2>&1 | sed "s/${GITHUB_TOKEN}/***/g" || true
  else
    timeout 60 git fetch origin "${ARGUS_PUSH_BRANCH:-main}" || true
  fi
  if ! git merge --ff-only "origin/${ARGUS_PUSH_BRANCH:-main}" >/dev/null 2>&1; then
    git merge-base --is-ancestor "origin/${ARGUS_PUSH_BRANCH:-main}" HEAD 2>/dev/null \
      || { log "ABBRUCH: Arbeitskopie lässt sich nicht per Fast-Forward auf origin/${ARGUS_PUSH_BRANCH:-main} bringen."; exit 1; }
  fi
  log "Arbeitskopie auf $(git rev-parse --short HEAD) (origin/${ARGUS_PUSH_BRANCH:-main})."
fi

log "Tests …"
if ! "$PYTHON" -m unittest discover -s tests; then
  log "HINWEIS: Tests fehlgeschlagen, Pipeline läuft trotzdem."
fi

log "Pipeline (update_dashboard.py) …"
"$PYTHON" update_dashboard.py
log "Pipeline fertig."

if [ "${ARGUS_SKIP_COMMIT:-}" = "1" ]; then
  log "ARGUS_SKIP_COMMIT=1: kein Commit."
else
  # Gezielt nur Ergebnisdateien, nie git add -A
  git add data.json history.json signale_verlauf.json
  git add szenarien.json 2>/dev/null || true
  git add archiv/ 2>/dev/null || true
  git add -u archiv/ 2>/dev/null || true
  if git diff-index --quiet HEAD -- data.json history.json signale_verlauf.json szenarien.json archiv/; then
    log "Keine Änderungen an den Ergebnisdateien, kein Commit."
  else
    NAME="$(git log -1 --format=%an)"
    EMAIL="$(git log -1 --format=%ae)"
    git -c user.name="$NAME" -c user.email="$EMAIL" commit -m "auto: Nachlauf von der Box $(TZ=$TZ_BERLIN date '+%d.%m.')"
    log "Commit $(git log -1 --oneline)"
    if [ "${ARGUS_SKIP_PUSH:-}" = "1" ]; then
      log "ARGUS_SKIP_PUSH=1: kein Push."
    else
      # Ziel-Branch auf GitHub: Standard main (die Arbeitskopie darf auf einem lokalen Branch stehen);
      # ARGUS_PUSH_BRANCH überschreibt das. Nur Fast-Forward.
      BRANCH="${ARGUS_PUSH_BRANCH:-main}"
      unset GH_TOKEN || true
      # Fast-Forward-Push, kein Force-Push. Token nie ausgeben.
      if [ -n "${GITHUB_TOKEN:-}" ]; then
        if ! timeout 60 git -c credential.helper= push \
          "https://x-access-token:${GITHUB_TOKEN}@github.com/coolerfisch/argus-grid.git" \
          "HEAD:refs/heads/${BRANCH}" 2>&1 | sed "s/${GITHUB_TOKEN}/***/g"; then
          log "FEHLER: Push fehlgeschlagen (kein Fast-Forward?). Nichts erzwungen."
          exit 1
        fi
      else
        if ! timeout 60 git push origin "HEAD:refs/heads/${BRANCH}"; then
          log "FEHLER: Push fehlgeschlagen (kein Fast-Forward?). Nichts erzwungen."
          exit 1
        fi
      fi
      log "Push nach origin/${BRANCH} (Fast-Forward)."
    fi
  fi
fi

DAUER=$(( $(date +%s) - START_EPOCH ))
log "Ende nach ${DAUER} s."
