# Herdr Titles

Automatically name Herdr tabs on Omarchy using the current directory, application
or conversation topic. Supports Codex, Claude Code and Grok.

## Requirements

- Herdr with the snapshot and tab rename commands (developed against 0.9.5)
- Python 3.10+, Bash and systemd user services
- Fontconfig, librsvg (including `rsvg-convert`) and the installed Omarchy Papercraft SVG templates
- For AI titles, Omarchy’s agent account helpers and a signed-in provider CLI

## Privacy and usage

For agent tabs the service reads local session titles and user history from the
selected Omarchy account. It reuses short native titles and reconsiders at multiples
of ten recorded prompts. If a model is needed it can share the current label and up
to three user excerpts of 170 characters each with Codex, Claude or Grok, including
across providers. Redaction is best effort. Provider CLIs may log inputs and apply
their own context, plan usage and overage settings. This does not enforce a spending
cap. The service does not pass environment API keys or read terminal buffers.
State in ~/.local/state/herdr-titles includes labels, session IDs and counters.

## Installation

With Herdr running, open a terminal in the cloned repository. Preview mode
uses local titles and heuristics and can query the Grok model list. It does
not rename tabs or send prompts for generation.

```bash
python3 -m unittest -q
python3 titles.py --preview
./install.sh
```

The installer runs the tests and preview, copies the program to
`~/.local/lib/herdr-titles/`, and enables a systemd user service.
Avoid running another tab title manager alongside it.

## Agent icons

The installer converts up to 19 Omarchy Papercraft SVG templates into
a monochrome TrueType font. It reads the installed artwork in
`/usr/share/omarchy/icons/papercraft/`. It also builds the Claude Code
mascot using a block outline based on the CLI greeting. Each icon spans
two terminal cells. Codex uses the cloud and terminal prompt. The prompt
cutouts are slightly enlarged for readability. Manual tab names stay intact.

The converter requires the Codex, Grok, Pi and OpenCode templates. The
remaining templates are optional. Other agents use the original Omarchy
font or a generic symbol. This repository does not bundle third-party
SVGs or generated fonts.

### Foot setup and upgrades

Run these commands from the clone with the default Herdr session running.

```bash
./install.sh --foot && ./open-icons.sh
```

The installer backs up a regular `foot.ini` before changing its existing
`font=` line, then registers the generated font and starts the title service.
The launcher opens a fresh client so the new font is loaded. Existing
windows can show missing glyphs until reopened. You can keep working in
the new client and detach the old one.

The default targets 8-pixel-wide cells. For other cell widths set
`HERDR_ICON_CELL_WIDTH` to the width in pixels when running the installer.
Other terminals may require explicitly listing `omarchy` and
`Herdr App Icons` as fallback fonts. Uninstalling removes the generated
font and leaves terminal settings alone. Remove appended font names from
the Foot configuration to undo the fallback change.

## How it works

This service uses Herdr's snapshot and rename commands. It checks every five seconds
and prefers an agent pane in split tabs. For ordinary tabs it uses the directory
or a recognised application title. It leaves arbitrary initial labels alone except
for common placeholders such as the directory name, Shell, Tab N, agent and Work.
An initial manual label equal to a placeholder is indistinguishable from one.
Use your Herdr rename-tab binding to override the automation.
Stopping the service leaves the current names in place.

## Maintenance

The daily check uses locally maintained Codex and Claude catalogues and grok models.
Only listed versions in discover() are selected. To review other versions run
`python3 ./titles.py --models`. Reinstall after editing the source.

Check status with `systemctl --user status herdr-titles` and see logs with
`journalctl --user -u herdr-titles -n 20`. Run `./install.sh --remove`
to stop and remove the service. The state file stays in place for future use.

### Squares in the tab bar

If Foot was running before the icon font was installed, use
`./open-icons.sh` from the repository on Omarchy. It opens a separate Foot
window for the default persistent Herdr session, clears inherited Herdr
markers in the launcher process and checks for a new connection in the
server log. It leaves the original window open. A new tab in an existing
window still uses the old font cache.

For portable text prefixes like `[Codex]` and `[Claude]`, run
`touch ~/.local/state/herdr-titles/plain` after installation. Remove that
file to restore icons. Both changes take effect on the next polling cycle.
