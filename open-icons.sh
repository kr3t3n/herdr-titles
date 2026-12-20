#!/usr/bin/env bash
# Launch a separate terminal client for the default persistent session.
set -euo pipefail
config="${XDG_CONFIG_HOME:-$HOME/.config}"
log="$config/herdr/herdr-server.log"
font_file="${XDG_DATA_HOME:-$HOME/.local/share}/fonts/HerdrAppIcons.ttf"
[[ -r "$font_file" ]] || { echo "Run ./install.sh --foot first." >&2; exit 1; }
foot --check-config
for code in e959 e95a e95b e95c e95d e95e e95f e960 e961 e962; do
  [[ $(fc-list -f "%{family}" ":family=Herdr App Icons:charset=$code") == *"Herdr App Icons"* ]] ||
    { echo "Fontconfig could not find icon $code." >&2; exit 1; }
done
# Only the newly created, independent Foot process gets a clean terminal environment.
for key in "${!HERDR_@}"; do unset "$key"; done
unset TERM_PROGRAM TERM_PROGRAM_VERSION
read_last_connection() { grep -F 'client connected client_id=' "$log" 2>/dev/null | tail -1 || true; }
before=$(read_last_connection)
diagnostics=$(mktemp)
nohup foot --app-id=org.omarchy.herdr --title='Herdr • App icons' herdr </dev/null >"$diagnostics" 2>&1 &
child=$!
for _ in {1..50}; do
  sleep .1
  if ! kill -0 "$child" 2>/dev/null; then
    echo "Foot exited before attaching. See $diagnostics" >&2
    tail -8 "$diagnostics" >&2
    exit 1
  fi
  if [[ $(read_last_connection) != "$before" ]]; then
    echo 'New Herdr client connected. Look for the icons in the new window.'
    rm -f "$diagnostics"
    exit 0
  fi
done
echo "Could not verify a new connection in $log. Foot log: $diagnostics" >&2
exit 1
