# Herdr Titles

Automatically name Herdr tabs on Omarchy using the current directory, application
or conversation topic. Supports Codex, Claude Code and Grok.

## Requirements

- Herdr with the snapshot and tab rename commands (developed against 0.9.5)
- Python 3.10+, Bash and systemd user services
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

Claude Code shows a pixel mascot and Codex shows a cloud with a terminal
prompt. The installer generates a two-cell monochrome icon font locally
with Python and registers it using Fontconfig. The other agent icons use
Omarchy's font, including Grok, Pi, Oh My Pi, OpenCode, Cursor, Hermes, Kimi
and Qwen. A diamond marks unrecognised agents. The icon follows the active
agent CLI even when a different model generates the title. Manual names
remain untouched.

For Foot, run `./install.sh --foot` and reopen the terminal window. This
backs up a regular `foot.ini` with an existing `font=` line, appends missing
fallback fonts and validates the result. The regular installer also installs
the icon font. Other terminals may require explicitly listing `omarchy`
and `Herdr App Icons` as fallbacks. To undo the Foot change, remove the
added font names from the font line. Uninstalling removes the generated
font and leaves terminal settings alone.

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
