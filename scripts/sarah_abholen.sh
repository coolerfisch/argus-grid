#!/usr/bin/env bash
# Holt die vom Sammler auf sarah gesammelten Feed-Einträge auf die Box und schiebt vorher die Quellenliste hoch.
# Ziel auf der Box (außerhalb des Repos): $ARGUS_SARAH_DIR (Standard /workspace/argus-sarah-daten)
#   feeds/JJJJ-MM-TT.jsonl   gesammelte Einträge (Spiegel, 14 Tage)
#   sarah_status.json        Wächter-Status von sarah (Kopie)
# Zugang: Schlüssel ~/.ssh/sarah_ed25519, Benutzer sollwert. Nur scp/ssh, kein rsync nötig.
# Exit: 0 ok, 3 sarah nicht erreichbar. Fehler sind für den ARGUS-Lauf nie fatal (Aufrufer: "|| true").
set -uo pipefail
HOST="${SARAH_HOST:-176.123.1.38}"
PORT="${SARAH_PORT:-28417}"   # echtes SSH liegt seit 10.12.2026 auf 28417; Port 22 ist ein Tarpit (endlessh)
KEY="${SARAH_KEY:-$HOME/.ssh/sarah_ed25519}"
USERN="${SARAH_USER:-sollwert}"
ZIEL="${ARGUS_SARAH_DIR:-/workspace/argus-sarah-daten}"
HIER="$(cd "$(dirname "$0")" && pwd)"
SSHO=(-i "$KEY" -o Port="$PORT" -o IdentitiesOnly=yes -o PasswordAuthentication=no -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes)
mkdir -p "$ZIEL/feeds"

# 1) Quellenliste hochladen, wenn geändert
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
python3 "$HIER/sarah_quellen_export.py" > "$tmp" || { echo "Quellenexport fehlgeschlagen" >&2; exit 4; }
neu=$(sha256sum < "$tmp" | cut -c1-16)
alt=$(cat "$ZIEL/.quellen_hash" 2>/dev/null || true)
if [ "$neu" != "$alt" ]; then
  scp -q "${SSHO[@]}" "$tmp" "$USERN@$HOST:config/quellen.json" || { echo "sarah nicht erreichbar (Quellenliste)" >&2; exit 3; }
  echo "$neu" > "$ZIEL/.quellen_hash"
  echo "Quellenliste aktualisiert ($(python3 -c 'import json,sys;print(len(json.load(open(sys.argv[1]))))' "$tmp") Quellen)"
fi

# 2) Tagesdateien holen, die sich in der Größe unterscheiden
liste=$(ssh "${SSHO[@]}" "$USERN@$HOST" 'cd daten/feeds 2>/dev/null && stat -c "%n %s" *.jsonl 2>/dev/null; true') || { echo "sarah nicht erreichbar" >&2; exit 3; }
geholt=0
while read -r name groesse; do
  [ -n "$name" ] || continue
  lokal=$(stat -c %s "$ZIEL/feeds/$name" 2>/dev/null || echo -1)
  if [ "$lokal" != "$groesse" ]; then
    scp -q "${SSHO[@]}" "$USERN@$HOST:daten/feeds/$name" "$ZIEL/feeds/$name.neu" && mv "$ZIEL/feeds/$name.neu" "$ZIEL/feeds/$name" && geholt=$((geholt+1))
  fi
done <<< "$liste"
scp -q "${SSHO[@]}" "$USERN@$HOST:status/status.json" "$ZIEL/sarah_status.json" 2>/dev/null || true

# 3) Lokale Rotation: eigene Tagesdateien nach 14 Tagen (nach Namensdatum)
grenze=$(date -d '14 days ago' +%F)
for f in "$ZIEL"/feeds/????-??-??.jsonl; do
  [ -e "$f" ] || continue
  b=$(basename "$f" .jsonl)
  [[ "$b" < "$grenze" ]] && rm -f "$f"
done
echo "Abholen ok: $geholt Datei(en) aktualisiert, $(cat "$ZIEL"/feeds/*.jsonl 2>/dev/null | wc -l) Einträge lokal"
