# MNEMOSYNE
**Linux Environment Management System**


[![Version](https://img.shields.io/badge/Version-v0.6.0--1--alpha-red)]()
[![Engine](https://img.shields.io/badge/Python-3.15.2-green)]()
[![Platform](https://img.shields.io/badge/Platform-Linux-informational)]()

A cross-distribution Linux environment management system designed to capture, preserve, restore and migrate system configurations and user environments.
as for now this is the Idea of it at least... currently MNEMOSYNE is still just a KDE-persistence engine. But i'm working on it!

## Features

- **Selective persistence** – Save only the settings you actually need.
- **Save** – Store individual KDE configuration values.
- **Apply** – Restore a specific saved setting (by file, group and key, or by search term).
- **Apply-all** – Restore all saved settings. Use `--dry-run` to preview the changes first.
- **Update** – Refresh saved values from your current KDE configuration.
- **List** – Display stored settings, optionally filtered by a search term or by changed values only.
- **Remove** – Delete a saved setting from the manifest (by file, group and key, or by search term).
- **Atomic manifest writes** – Protect the manifest during updates.
- **Path validation** – Restrict configuration access to the user's KDE configuration directory.

## Notes
At first time use, there will be a installation setup for short command. Instead of: `python3 MLEMS.py` you can just use: `MLEMS`

## Supported value types

| Type | Description |
|---|---|
| `string` | Text values |
| `int` | Integer values |
| `double` | Decimal values |
| `bool` | Boolean values |

## Requirements

- Linux
- KDE Plasma
- Python 3
- KDE configuration utilities (`kreadconfig6` and `kwriteconfig6`)

## Usage

### Run the engine using Python:

```
python3 MLEMS.py --help
```

### Save a setting:

```
python3 MLEMS.py save kwinrc Xwayland Scale double
```

### Apply a saved setting:

```
python3 MLEMS.py apply kwinrc Xwayland Scale
```

Or just use a search term. A single match is applied directly; with several matches you can choose one in the terminal:

```
python3 MLEMS.py apply scale
```

### Remove a saved setting (your KDE configuration stays unchanged):

```
python3 MLEMS.py remove kwinrc Xwayland Scale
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

### Update saved values from your current KDE configuration:

```
python3 MLEMS.py update kwinrc
python3 MLEMS.py update --all
```

### Run `apply-all` automatically at login:

```
python3 MLEMS.py autostart enable
python3 MLEMS.py autostart status
python3 MLEMS.py autostart disable
```

### Display all saved settings:

```
python3 MLEMS.py list
```

### Search saved settings (matches file, group or key, case-insensitive):

```
python3 MLEMS.py list kwinrc
python3 MLEMS.py list scale
```

### Show only settings whose current value differs from the saved one:

```
python3 MLEMS.py list --changed
python3 MLEMS.py list --changed kwinrc
```

## Project structure

```
MNEMOSYNE/
├── MLEMS.py
├── manifest.json
├── README.md
├── LICENSE
```
**after first-time-use**
```
~/.local/bin/
├── install.json
```

## Versioning

Current release: **MNEMOSYNE v0.6.0-1 | Alpha**

Engine identifier: `0.6.0`

Manifest schema version: `1`

Development Stage: `Alpha`

## License

See the `LICENSE` file for licensing information.
