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
install -Dm700 titles.py "$HOME/.local/lib/herdr-titles/titles.py"
install -Dm644 herdr-titles.service "$unit"
systemctl --user daemon-reload
systemctl --user enable herdr-titles.service
systemctl --user restart herdr-titles.service
systemctl --user is-active herdr-titles.service
