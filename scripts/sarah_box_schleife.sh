#!/usr/bin/env bash
# Hintergrundschleife auf der Box (hier gibt es kein cron): Herzschlag alle 10 Minuten, Abholen alle 30 Minuten.
# Aufruf:  sarah_box_schleife.sh start | stop | status | lauf   ("start" ist idempotent und für Routinen gedacht;
#          "lauf" ist die Schleife selbst). Muss nach einem Neustart der Box erneut gestartet werden.
# Log: $ARGUS_BOX_LOG_DIR/sarah_schleife.log (Standard /workspace/argus-box-logs), PID: /tmp/sarah_schleife.pid
set -uo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
LOGDIR="${ARGUS_BOX_LOG_DIR:-/workspace/argus-box-logs}"
LOG="$LOGDIR/sarah_schleife.log"
PIDF=/tmp/sarah_schleife.pid
BRAIN_DASH="${BRAIN_DIR:-/workspace/brain}/toolchain/sarah-dashboard/bruecke_senden.sh"
mkdir -p "$LOGDIR"
laeuft() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null && grep -q sarah_box_schleife "/proc/$(cat "$PIDF")/cmdline" 2>/dev/null; }
case "${1:-status}" in
  start)
    if laeuft; then echo "läuft bereits (PID $(cat "$PIDF"))"; exit 0; fi
    nohup setsid "$0" lauf >> "$LOG" 2>&1 < /dev/null &
    echo $! > "$PIDF"; sleep 1; echo "gestartet (PID $(cat "$PIDF"))";;
  stop)
    if laeuft; then kill "$(cat "$PIDF")" && echo "gestoppt"; else echo "läuft nicht"; fi;;
  status)
    if laeuft; then echo "läuft (PID $(cat "$PIDF"))"; tail -n 3 "$LOG" 2>/dev/null; else echo "läuft nicht"; exit 1; fi;;
  lauf)
    echo "$(date -Iseconds) Schleife gestartet"
    i=0
    while true; do
      timeout 60 "$HIER/sarah_herzschlag.sh" 2>&1 | sed "s/^/$(date +%H:%M:%S) HS: /" | tail -n 2
      # Dashboard: Bridge-Metadaten, Kaninchenbau und ARGUS-Frühwarnung nach sarah (nur Metadaten, keine Inhalte)
      [ -x "$BRAIN_DASH" ] && timeout 200 "$BRAIN_DASH" 2>&1 | sed "s/^/$(date +%H:%M:%S) DB: /" | tail -n 3
      if [ $((i % 3)) -eq 0 ]; then
        timeout 240 "$HIER/sarah_abholen.sh" 2>&1 | sed "s/^/$(date +%H:%M:%S) AB: /" | tail -n 3
      fi
      i=$((i+1))
      [ "$(stat -c %s "$LOG" 2>/dev/null || echo 0)" -gt 500000 ] && tail -n 200 "$LOG" > "$LOG.tmp" && cat "$LOG.tmp" > "$LOG" && rm -f "$LOG.tmp"
      sleep 600
    done;;
  *) echo "Aufruf: $0 start|stop|status"; exit 2;;
esac
