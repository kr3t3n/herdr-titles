#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
unit="$HOME/.config/systemd/user/herdr-titles.service"
font_dir="${XDG_DATA_HOME:-$HOME/.local/share}/fonts"
font_file="$font_dir/HerdrAppIcons.ttf"
if [[ ${1:-} == --remove ]]; then
  systemctl --user disable --now herdr-titles.service
  rm -f -- "$unit" "$HOME/.local/lib/herdr-titles/titles.py"
  rm -f -- "$font_file" "$HOME/.local/lib/herdr-titles/icons.json"
  systemctl --user daemon-reload
  exit
fi
python3 -m unittest -q
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
command -v rsvg-convert >/dev/null || { echo 'Install librsvg for rsvg-convert' >&2; exit 1; }
python3 icon_font.py "$tmp/icons.ttf" "$tmp/icons.json"
cp titles.py "$tmp/titles.py"
python3 "$tmp/titles.py" --preview || { echo "Cannot access Herdr. Run this in your regular Omarchy terminal with Herdr running." >&2; exit 1; }
[[ "$(fc-scan --format '%{family}' "$tmp/icons.ttf")" == "Herdr App Icons" ]]
# Replace the inode instead of truncating a font that a running terminal may have mapped.
mkdir -p "$font_dir"
install -m644 "$tmp/icons.ttf" "$font_file.new"
mv -f -- "$font_file.new" "$font_file"
fc-cache -f "$font_dir"
if [[ ${1:-} == --foot ]]; then
  config="${XDG_CONFIG_HOME:-$HOME/.config}/foot/foot.ini"
  [[ -f "$config" && ! -L "$config" ]] || { echo "Expected a regular Foot config file" >&2; exit 1; }
  [[ "$(fc-match -f '%{family}' omarchy)" == omarchy ]] || { echo "Omarchy font missing" >&2; exit 1; }
  grep -q '^font=' "$config" || { echo "Set the Foot font fallback manually" >&2; exit 1; }
  candidate=$(mktemp "$config.herdr.XXXXXX")
  trap 'rm -f -- "$candidate"; rm -rf -- "$tmp"' EXIT
  # Two eight-pixel cells at 0.60 em per half. Override for other cell widths.
  width=${HERDR_ICON_CELL_WIDTH:-8}
  [[ "$width" =~ ^[1-9][0-9]?$ ]] || exit 2
  size=$(LC_ALL=C awk -v w="$width" 'BEGIN {printf "%.2f", w * 1333 / 800}')
  sed -E "/^font=/ {
    s/,Herdr App Icons(:pixelsize=[0-9.]+)?(:hinting=false)?(,|$)/\3/
    /[,=]omarchy([,:]|$)/!s/$/,omarchy/
    s/$/,Herdr App Icons:pixelsize=$size:hinting=false/
  }" "$config" > "$candidate"
  if ! cmp -s "$config" "$candidate"; then
    foot --check-config --config="$candidate"
    backup="$config.before-herdr-titles.$(date +%s)"
    cp -p -- "$config" "$backup"
    mv -- "$candidate" "$config"
    echo "Foot backup: $backup. Open a fresh Foot window to see the icons."
  fi
fi
install -Dm644 "$tmp/icons.json" "$HOME/.local/lib/herdr-titles/icons.json"
install -Dm700 titles.py "$HOME/.local/lib/herdr-titles/titles.py"
install -Dm644 herdr-titles.service "$unit"
systemctl --user daemon-reload
systemctl --user enable herdr-titles.service
systemctl --user restart herdr-titles.service
systemctl --user is-active herdr-titles.service
