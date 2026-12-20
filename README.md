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

Managed tabs use the Omarchy font's agent glyphs for Codex, Claude, Grok, Pi,
Oh My Pi, OpenCode, Cursor, Hermes, Kimi, Qwen and others. A diamond marks
unrecognised agents. Icons identify the CLI, not the model selected inside it.
Pi and OpenCode use the terminal title or a fallback label. Only Codex,
Claude and Grok use the conversation history logic. Manually named tabs
remain untouched.

If the terminal shows missing or incorrect glyphs, place the `omarchy` font
ahead of other fallback fonts. For Foot with a regular `foot.ini` and an
existing `font=` line, use `./install.sh --foot` instead of `./install.sh`.
It backs up the config, appends the fallback to the font list and validates
the change. Restart Foot. To undo this optional change, remove the appended
`,omarchy` from that line. Uninstalling the service leaves font settings alone.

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
