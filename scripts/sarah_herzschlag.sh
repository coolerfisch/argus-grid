#!/usr/bin/env bash
# Legt den Box-Herzschlag auf sarah ab (herzschlag/box.json): Zeitstempel plus Stand der Bridge-Referenz.
# Die Bridge-Angaben stammen aus der lokalen Referenz origin/bridge im Brain-Repo (nur lesen, kein fetch):
# sie sind so frisch wie der letzte Fetch durch Brain. sarah hat kein Token und kann GitHub nicht lesen.
set -uo pipefail
HOST="${SARAH_HOST:-176.123.1.38}"
PORT="${SARAH_PORT:-28417}"   # echtes SSH liegt seit 10.12.2026 auf 28417; Port 22 ist ein Tarpit (endlessh)
KEY="${SARAH_KEY:-$HOME/.ssh/sarah_ed25519}"
USERN="${SARAH_USER:-sollwert}"
BRAIN="${BRAIN_DIR:-/workspace/brain}"
zeit=$(date -Iseconds)
bz=""; bh=""
if [ -d "$BRAIN/.git" ]; then
  bz=$(git -C "$BRAIN" log -1 --format=%cI origin/bridge 2>/dev/null || true)
  bh=$(git -C "$BRAIN" rev-parse --short origin/bridge 2>/dev/null || true)
fi
json=$(printf '{"zeit":"%s","host":"box","bridge_ref_zeit":"%s","bridge_ref_hash":"%s"}' "$zeit" "$bz" "$bh")
printf '%s\n' "$json" | ssh -i "$KEY" -o Port="$PORT" -o IdentitiesOnly=yes -o PasswordAuthentication=no -o BatchMode=yes -o ConnectTimeout=10 \
  "$USERN@$HOST" 'cat > herzschlag/.box.tmp && mv herzschlag/.box.tmp herzschlag/box.json' \
  && echo "Herzschlag abgelegt: $zeit" || { echo "sarah nicht erreichbar" >&2; exit 3; }
