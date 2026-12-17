# MNEMOSYNE
**Linux Environment Management System**


[![Version](https://img.shields.io/badge/Version-v1.2.0--2--open_beta-blue)]()
[![Engine](https://img.shields.io/badge/Python-3.15.2-green)]()
[![Platform](https://img.shields.io/badge/Platform-Linux-informational)]()

A cross-distribution Linux environment management system designed to capture, preserve, restore and migrate system configurations and user environments.
as for now this is the Idea of it at least... currently MNEMOSYNE manages settings of KDE Plasma and GNOME. But i'm working on it!

## Features

- **Selective persistence** – Save only the settings you actually need.
- **Multiple backends** – KDE (KConfig files) and GNOME (GSettings / dconf) in one manifest.
- **Save** – Store individual KDE or GNOME settings, or all keys in a KDE group.
- **Apply** – Restore a specific saved setting (by its identifier, or by search term).
- **Apply-all** – Restore all saved settings. Use `--dry-run` to preview the changes first.
- **Update** – Refresh saved values from your current configuration.
- **List** – Display stored settings, optionally filtered by a search term or by changed values only.
- **Remove** – Delete a saved setting from the manifest (by its identifier, or by search term).
- **Atomic manifest writes** – Protect the manifest during updates.
- **Path validation** – Restrict KDE configuration access to the user's KDE configuration directory and validate GNOME schema and key names.
- **Backend-aware apply-all** – Entries of a backend that is not installed on the current system are skipped instead of failing.

## Notes
At first time use, there will be a installation setup for short command. Instead of: `python3 MLEMS.py` you can just use: `MLEMS`

## Supported value types

### KDE

| Type | Description |
|---|---|
| `string` | Text values |
| `int` | Integer values |
| `double` | Decimal values |
| `bool` | Boolean values |

### GNOME

GNOME values are stored exactly as `gsettings` prints them (GVariant text format), so every GSettings type works, for example `'prefer-dark'`, `true`, `-0.5` or `['a', 'b']`. No type has to be specified.

## Requirements

- Linux
- Python 3
- For KDE settings: KDE Plasma with the configuration utilities `kreadconfig6` and `kwriteconfig6`
- For GNOME settings: `gsettings` (part of GLib, usually installed with GNOME)

You only need the tools of the backend(s) you actually use.

## Usage

### Run the engine using Python:

```
python3 MLEMS.py --help
```

### Save a setting:

KDE: `FILE GROUP KEY TYPE`

```
python3 MLEMS.py save kwinrc Xwayland Scale double
```

GNOME: `SCHEMA KEY`

```
python3 MLEMS.py save org.gnome.desktop.interface color-scheme
```

For relocatable GNOME schemas append the path: `SCHEMA:/path/to/instance/`.

### Save every key in a KDE group:

```bash
python3 MLEMS.py save-group kdeglobals General
```

The command prompts for each key's type. A type is suggested from the current
value, but numeric and boolean-looking strings can be ambiguous; enter the
correct type or press Enter to accept the suggestion.

### Apply a saved setting:

```
python3 MLEMS.py apply kwinrc Xwayland Scale
python3 MLEMS.py apply org.gnome.desktop.interface color-scheme
```

Or just use a search term. A single match is applied directly; with several matches you can choose one in the terminal:

```
python3 MLEMS.py apply scale
```

### Remove a saved setting (your system configuration stays unchanged):

```
python3 MLEMS.py remove kwinrc Xwayland Scale
python3 MLEMS.py remove org.gnome.desktop.interface color-scheme
python3 MLEMS.py remove scale
```

### Restore all saved settings:

```
python3 MLEMS.py apply-all
```

### Preview what `apply-all` would change (nothing is written):

```
python3 MLEMS.py apply-all --dry-run
```

### Update saved values from your current configuration:

```
python3 MLEMS.py update kwinrc
python3 MLEMS.py update --all
```

### Use manifest profiles:

The existing `manifest.json` remains the `default` profile. Named profiles use
separate manifests in `~/.local/state/MLEMS/profiles/` and are created when
their first setting is saved.

```
python3 MLEMS.py --profile work save kwinrc Xwayland Scale double
python3 MLEMS.py --profile work apply-all
python3 MLEMS.py apply-all --profile work
python3 MLEMS.py profiles
```

`--profile` can appear before or after a command. Autostart created while a
profile is selected also uses that profile.

### Machine-readable JSON output:

Use `--json` before or after a command:

```
python3 MLEMS.py --json --profile work list
python3 MLEMS.py apply-all --json --profile work
```

JSON responses contain `ok`, `command`, `profile`, `manifest`, `exit_code` and
`output`. Errors are written as JSON to stderr with an `error` object.

### Run `apply-all` automatically at login:

```
python3 MLEMS.py autostart enable
python3 MLEMS.py autostart status
python3 MLEMS.py autostart disable
```

For a Plasma systemd user service ordered after `plasma-workspace.target`:

```
python3 MLEMS.py autostart enable --method systemd
python3 MLEMS.py autostart status --method systemd
python3 MLEMS.py autostart disable --method systemd
```

Service output is available in the user journal:

```
journalctl --user -u mnemosyne.service
```

### Display all saved settings:

```
python3 MLEMS.py list
```

### Search saved settings (matches file, group, schema or key, case-insensitive):

```
python3 MLEMS.py list kwinrc
python3 MLEMS.py list scale
```

### Show only settings whose current value differs from the saved one:

```
python3 MLEMS.py list --changed
python3 MLEMS.py list --changed kwinrc
```

## Shell completion

Completion candidates are read from the manifest and include KDE files, groups
and keys, as well as GNOME schemas and keys.

- **Bash:** add `source /path/to/MNEMOSYNE/completions/mlems.bash` to `~/.bashrc`.
- **Zsh:** add `/path/to/MNEMOSYNE/completions` to `fpath` in `~/.zshrc`, then run `autoload -Uz compinit && compinit`.
- **Fish:** copy `completions/MLEMS.fish` to `~/.config/fish/completions/MLEMS.fish`.

Start a new shell (or source the completion file) and use Tab after `MLEMS`,
`apply`, `remove`, `save` or `save-group`.

## Manifest format

KDE entries (no `backend` field needed):

```json
{ "file": "kwinrc", "group": "Xwayland", "key": "Scale", "type": "double", "value": "1.5" }
```

GNOME entries:

```json
{ "backend": "gnome", "schema": "org.gnome.desktop.interface", "key": "color-scheme", "value": "'prefer-dark'" }
```

A manifest can contain KDE and GNOME entries at the same time.

## Project structure

```
MNEMOSYNE/
├── MLEMS.py
├── manifest.json
├── README.md
├── completions/
│   ├── mlems.bash
│   ├── _mlems
│   └── MLEMS.fish
├── LICENSE
```
**after first-time-use**
```
~/.local/bin/
├── install.json
```

## Versioning

Current release: **MNEMOSYNE v1.2.0-2 | Open Beta**

Engine identifier: `1.2.0`

Manifest schema version: `2`

Development Stage: `Open Beta`

## License

See the `LICENSE` file for licensing information.
