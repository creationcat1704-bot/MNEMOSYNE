# MNEMOSYNE
**Linux Environment Management System**


[![Version](https://img.shields.io/badge/version-0.4.0--alpha-orange)]()
[![Engine](https://img.shields.io/badge/engine-E--0.4.0--1-green)]()
[![Platform](https://img.shields.io/badge/platform-Linux-informational)]()

A cross-distribution Linux environment management system designed to capture, preserve, restore and migrate system configurations and user environments.
as for now this is the Idea of it at least... currently MNEMOSYNE is still just a KDE-persistence engine. But i'm working on it!

## Features

- **Selective persistence** – Save only the settings you actually need.
- **Capture** – Store individual KDE configuration values.
- **Apply** – Restore a specific saved setting.
- **Apply-all** – Restore all saved settings.
- **List** – Display stored settings.
- **Remove** – Delete a saved setting from the manifest.
- **Atomic manifest writes** – Protect the manifest during updates.
- **Path validation** – Restrict configuration access to the user's KDE configuration directory.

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

Run the engine using Python:

```bash
python3 MLEMS.py --help
```

Capture a setting:

```bash
python3 MLEMS.py capture kwinrc Xwayland Scale double
```

Apply a saved setting:

```bash
python3 MLEMS.py apply kwinrc Xwayland Scale
```

Remove a saved setting (your KDE configuration stays unchanged):

```bash
python3 MLEMS.py remove kwinrc Xwayland Scale
```

Restore all saved settings:

```bash
python3 MLEMS.py apply-all
```

Run `apply-all` automatically at login:

```bash
python3 MLEMS.py autostart enable
python3 MLEMS.py autostart status
python3 MLEMS.py autostart disable
```

Display saved settings:

```bash
python3 MLEMS.py list
```

## Project structure

```text
MNEMOSYNE/
├── MLEMS.py
├── manifest.json
├── README.md
├── LICENSE
```

## Versioning

Current release: **MNEMOSYNE v0.4.1-1 Alpha**

Engine identifier: `0.4.1`

Manifest schema version: `1`

## Development status

MNEMOSYNE is currently in **Alpha**.

Core functionality has been implemented and tested, including capturing settings, restoring individual settings and restoring all saved settings.

Further testing and development are planned.

## License

See the `LICENSE` file for licensing information.
