#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
unit="$HOME/.config/systemd/user/herdr-titles.service"
if [[ ${1:-} == --remove ]]; then
  systemctl --user disable --now herdr-titles.service
  rm -f -- "$unit" "$HOME/.local/lib/herdr-titles/titles.py"
  systemctl --user daemon-reload
  exit
fi
python3 -m unittest -q
python3 titles.py --preview || { echo "Cannot access Herdr. Run this in your regular Omarchy terminal with Herdr running." >&2; exit 1; }
if [[ ${1:-} == --foot ]]; then
  config="${XDG_CONFIG_HOME:-$HOME/.config}/foot/foot.ini"
  [[ -f "$config" && ! -L "$config" ]] || { echo "Expected a regular Foot config file" >&2; exit 1; }
  [[ "$(fc-match -f '%{family}' omarchy)" == omarchy ]] || { echo "Omarchy font missing" >&2; exit 1; }
  if ! grep -Eq '^font=.*[,=]omarchy([,:]|$)' "$config"; then
    grep -q '^font=' "$config" || { echo "Set the Foot font fallback manually" >&2; exit 1; }
    candidate=$(mktemp "$config.herdr.XXXXXX")
    trap 'rm -f -- "$candidate"' EXIT
    sed '/^font=/s/$/,omarchy/' "$config" > "$candidate"
    foot --check-config --config="$candidate"
    backup="$config.before-herdr-titles.$(date +%s)"
    cp -p -- "$config" "$backup"
    mv -- "$candidate" "$config"
    echo "Foot backup: $backup. Open a fresh Foot window to see the icons."
  fi
fi
install -Dm700 titles.py "$HOME/.local/lib/herdr-titles/titles.py"
install -Dm644 herdr-titles.service "$unit"
systemctl --user daemon-reload
systemctl --user enable herdr-titles.service
systemctl --user restart herdr-titles.service
systemctl --user is-active herdr-titles.service
