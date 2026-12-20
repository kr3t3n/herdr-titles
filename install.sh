#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
unit="$HOME/.config/systemd/user/herdr-titles.service"
font_dir="${XDG_DATA_HOME:-$HOME/.local/share}/fonts"
font_file="$font_dir/HerdrAppIcons.ttf"
if [[ ${1:-} == --remove ]]; then
  systemctl --user disable --now herdr-titles.service
  rm -f -- "$unit" "$HOME/.local/lib/herdr-titles/titles.py"
  rm -f -- "$font_file"
  systemctl --user daemon-reload
  exit
fi
python3 -m unittest -q
python3 titles.py --preview || { echo "Cannot access Herdr. Run this in your regular Omarchy terminal with Herdr running." >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
python3 icon_font.py "$tmp/icons.ttf"
[[ "$(fc-scan --format '%{family}' "$tmp/icons.ttf")" == "Herdr App Icons" ]]
install -Dm644 "$tmp/icons.ttf" "$font_file"
fc-cache -f "$font_dir"
if [[ ${1:-} == --foot ]]; then
  config="${XDG_CONFIG_HOME:-$HOME/.config}/foot/foot.ini"
  [[ -f "$config" && ! -L "$config" ]] || { echo "Expected a regular Foot config file" >&2; exit 1; }
  [[ "$(fc-match -f '%{family}' omarchy)" == omarchy ]] || { echo "Omarchy font missing" >&2; exit 1; }
  if ! grep -Eq '^font=.*[,=]Herdr App Icons([,:]|$)' "$config"; then
    grep -q '^font=' "$config" || { echo "Set the Foot font fallback manually" >&2; exit 1; }
    candidate=$(mktemp "$config.herdr.XXXXXX")
    trap 'rm -f -- "$candidate"; rm -rf -- "$tmp"' EXIT
    sed -E '/^font=/ {
      /[,=]omarchy([,:]|$)/!s/$/,omarchy/
      s/$/,Herdr App Icons/
    }' "$config" > "$candidate"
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
