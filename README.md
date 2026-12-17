# MNEMOSYNE
**Linux Environment Management System**


[![Version](https://img.shields.io/badge/Version-v0.5.0--1--alpha-red)]()
[![Engine](https://img.shields.io/badge/Python-3.15.2-green)]()
[![Platform](https://img.shields.io/badge/Platform-Linux-informational)]()

A cross-distribution Linux environment management system designed to capture, preserve, restore and migrate system configurations and user environments.
as for now this is the Idea of it at least... currently MNEMOSYNE is still just a KDE-persistence engine. But i'm working on it!

## Features

- **Selective persistence** – Save only the settings you actually need.
- **Capture** – Store individual KDE configuration values.
- **Apply** – Restore a specific saved setting.
- **Apply-all** – Restore all saved settings.
- **List** – Display stored settings, optionally filtered by a search term.
- **Remove** – Delete a saved setting from the manifest.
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

### Capture a setting:

```
python3 MLEMS.py capture kwinrc Xwayland Scale double
```

### Apply a saved setting:

```
python3 MLEMS.py apply kwinrc Xwayland Scale
```

### Remove a saved setting (your KDE configuration stays unchanged):

```
python3 MLEMS.py remove kwinrc Xwayland Scale
```

### Restore all saved settings:

```
python3 MLEMS.py apply-all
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

Current release: **MNEMOSYNE v0.5.0-1 | Alpha**

Engine identifier: `0.5.0`

Manifest schema version: `1`

Development Stage: `Alpha`

## License

See the `LICENSE` file for licensing information.
