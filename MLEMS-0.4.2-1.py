#!/usr/bin/env python3

# ==========================================
#         MNEMOSYNE v0.5.0-1 Alpha
#   - Linux Environment Management System -
#                 By Cat
# ==========================================

import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile
import stat
from pathlib import Path

# ==========================================
# INSTALLATION
# ==========================================

COMMAND_DIR = Path.home() / ".local" / "bin"
COMMAND_LINK = COMMAND_DIR / "MLEMS"

INSTALL_DIR = Path.home() / ".local" / "state" / "MLEMS"
INSTALL_MARKER = INSTALL_DIR / "install.json"


def installation_is_valid():
    """Checks whether the M-L.E.M.S. CLI installation is valid."""

    script = Path(__file__).resolve()

    if not INSTALL_MARKER.is_file():
        return False

    if not COMMAND_LINK.is_symlink():
        return False

    try:
        with INSTALL_MARKER.open("r", encoding="utf-8") as file:
            data = json.load(file)

        return (
            data.get("script") == str(script)
            and COMMAND_LINK.resolve() == script
            and os.access(script, os.X_OK)
        )

    except (OSError, ValueError, json.JSONDecodeError):
        return False


def install_cli():
    """Installs the M-L.E.M.S. terminal command."""

    script = Path(__file__).resolve()

    COMMAND_DIR.mkdir(parents=True, exist_ok=True)

    # Make the Python script executable.
    mode = script.stat().st_mode
    script.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    # Handle an existing command link.
    if COMMAND_LINK.is_symlink():
        if COMMAND_LINK.resolve() != script:
            if not COMMAND_LINK.exists():
                COMMAND_LINK.unlink()
            else:
                raise FileExistsError(
                    f"MLEMS command already points elsewhere: {COMMAND_LINK}"
                )

    elif COMMAND_LINK.exists():
        raise FileExistsError(
            f"Another file already uses the MLEMS command: {COMMAND_LINK}"
        )

    if not COMMAND_LINK.exists():
        COMMAND_LINK.symlink_to(script)

    # Save installation information.
    INSTALL_DIR.mkdir(parents=True, exist_ok=True)

    installation_data = {
        "name": "M-L.E.M.S.",
        "version": PROJECT_VERSION,
        "script": str(script),
        "command": str(COMMAND_LINK)
    }

    INSTALL_MARKER.write_text(
        json.dumps(installation_data, indent=2) + "\n",
        encoding="utf-8"
    )


def ensure_installation():
    """Runs the first-time installation when necessary."""

    if installation_is_valid():
        return

    print("MLEMS: Installation required.")
    print("Setting up MLEMS CLI...")

    try:
        install_cli()
        print("MLEMS installation completed successfully.")

        if str(COMMAND_DIR) not in os.environ.get("PATH", "").split(os.pathsep):
            print("WARNING: ~/.local/bin is not in PATH.")
            print('Add: export PATH="$HOME/.local/bin:$PATH"')

    except OSError as error:
        print(f"Installation failed: {error}", file=sys.stderr)
        print("You can still use MLEMS with: python3 MLEMS.py")

# ==========================================
# VERSION INFORMATION
# ==========================================

PROJECT_NAME = "M-L.E.M.S."
PROJECT_DESCRIPTION = "MNEMOSYNE | Linux Environment Management System"
PROJECT_VERSION = "0.5.0"
PROJECT_STAGE = "Alpha"
MANIFEST_VERSION = 1

VERSION_STRING = (
    f"{PROJECT_NAME} v{PROJECT_VERSION}-{MANIFEST_VERSION} {PROJECT_STAGE} | {PROJECT_DESCRIPTION} |"
)

ENGINE_DIR = Path(__file__).resolve().parent
MANIFEST = ENGINE_DIR / "manifest.json"
KDE_CONFIG = Path.home() / ".config"
AUTOSTART_FILE = KDE_CONFIG / "autostart" / "mnemosyne.desktop"
AUTOSTART_LOG = Path.home() / "mnemosyne.log"

# MNEMOSYNE supports any KDE KConfig file inside ~/.config.
# resolve_config_file() safely restricts paths to this directory.

ALLOWED_TYPES = {
    "string",
    "int",
    "double",
    "bool"
}

# Placeholder returned by kreadconfig6 when a key is missing.
MISSING_KEY = "__MNEMOSYNE_MISSING_KEY__"


def load_manifest():
    if not MANIFEST.is_file():
        raise FileNotFoundError(f"Manifest not found: {MANIFEST}")

    with MANIFEST.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if data.get("version") != 1:
        raise ValueError("Unknown manifest version.")

    if not isinstance(data.get("settings"), list):
        raise ValueError("'settings' must be a list.")

    return data


def resolve_config_file(filename, require_exists=False):
    """
    Safely resolves a relative KDE config path inside ~/.config.
    Rejects absolute paths, path traversal and symlinks that
    lead outside of ~/.config.
    """

    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Invalid or missing file name.")

    relative_path = Path(filename)

    if relative_path.is_absolute():
        raise ValueError("Absolute paths are not allowed.")

    if ".." in relative_path.parts or "\\" in filename or "\0" in filename:
        raise ValueError("Unsafe config path.")

    config_root = KDE_CONFIG.resolve()
    config_path = (config_root / relative_path).resolve()

    try:
        config_path.relative_to(config_root)
    except ValueError:
        raise ValueError(
            f"Config file is outside of {config_root}: {filename}"
        )

    if require_exists and not config_path.is_file():
        raise FileNotFoundError(
            f"Config file not found: {config_path}"
        )

    return config_path


def validate_setting(setting):
    if not isinstance(setting, dict):
        raise ValueError("Invalid manifest entry.")

    filename = setting.get("file")

    for field in ("group", "key", "type"):
        if not isinstance(setting.get(field), str) or not setting[field]:
            raise ValueError(f"Invalid or missing field: {field}")

    if setting["type"] not in ALLOWED_TYPES:
        raise ValueError(f"Unsupported type: {setting['type']}")

    return resolve_config_file(filename)


def read_current_value(path, group, key):
    """Reads a KDE value. Returns None if the key is missing."""

    result = subprocess.run(
        [
            "kreadconfig6",
            "--file", str(path),
            "--group", group,
            "--key", key,
            "--default", MISSING_KEY
        ],
        capture_output=True,
        text=True,
        check=True
    )

    value = result.stdout.rstrip("\n")
    return None if value == MISSING_KEY else value


def save_manifest(data):
    """Writes the manifest atomically."""

    fd, temporary_path = tempfile.mkstemp(
        prefix="manifest-",
        suffix=".tmp",
        dir=MANIFEST.parent
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary_path, MANIFEST)

    except Exception:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)
        raise


def capture_setting(filename, group, key, value_type):
    """Captures a current KDE value into the manifest."""

    if value_type not in ALLOWED_TYPES:
        raise ValueError(f"Unsupported type: {value_type}")

    config_path = resolve_config_file(filename, require_exists=True)

    data = load_manifest()

    current_value = read_current_value(config_path, group, key)

    if current_value is None:
        raise ValueError(
            f"Key not found: {filename} / {group} / {key}"
        )

    new_entry = {
        "file": filename,
        "group": group,
        "key": key,
        "type": value_type,
        "value": current_value
    }

    existing = next(
        (
            entry for entry in data["settings"]
            if entry.get("file") == filename
            and entry.get("group") == group
            and entry.get("key") == key
        ),
        None
    )

    if existing:
        existing.update(new_entry)
        action = "updated"
    else:
        data["settings"].append(new_entry)
        action = "newly saved"

    save_manifest(data)

    print("MNEMOSYNE CAPTURE")
    print("=================")
    print(f"File:      {filename}")
    print(f"Group:     {group}")
    print(f"Key:       {key}")
    print(f"Value:     {current_value}")
    print(f"Status:    {action}")
    print("\nManifest saved successfully.")


def remove_setting(filename, group, key):
    """Removes an entry from the manifest. KDE stays unchanged."""

    data = load_manifest()

    remaining = [
        entry for entry in data["settings"]
        if not (
            isinstance(entry, dict)
            and entry.get("file") == filename
            and entry.get("group") == group
            and entry.get("key") == key
        )
    ]

    if len(remaining) == len(data["settings"]):
        raise ValueError(
            f"Setting not found in manifest: "
            f"{filename} / {group} / {key}"
        )

    data["settings"] = remaining
    save_manifest(data)

    print("MNEMOSYNE REMOVE")
    print("================")
    print(f"File:      {filename}")
    print(f"Group:     {group}")
    print(f"Key:       {key}")
    print("\nRemoved from manifest.")


def apply_setting(filename, group, key):
    """Applies a saved value to the current session."""

    data = load_manifest()

    setting = next(
        (
            entry for entry in data["settings"]
            if isinstance(entry, dict)
            and entry.get("file") == filename
            and entry.get("group") == group
            and entry.get("key") == key
        ),
        None
    )

    if setting is None:
        raise ValueError(
            f"Setting not found in manifest: "
            f"{filename} / {group} / {key}"
        )

    apply_entry(setting)


def apply_entry(setting):
    """Validates a manifest entry and applies it."""

    config_path = validate_setting(setting)
    filename = setting["file"]
    group = setting["group"]
    key = setting["key"]

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Config file is missing: {config_path}"
        )

    command = [
        "kwriteconfig6",
        "--file", str(config_path),
        "--group", setting["group"],
        "--key", setting["key"]
    ]

    if setting["type"] == "bool":
        command.extend(["--type", "bool"])

    value = setting.get("value")
    if not isinstance(value, str):
        raise ValueError("Invalid or missing setting value.")

    # "--" prevents values like -0.5 from being read as an option.
    command.extend(["--", value])

    subprocess.run(command, check=True)

    current_value = read_current_value(
        config_path,
        setting["group"],
        setting["key"]
    )

    if current_value != setting["value"]:
        raise RuntimeError(
            f"Apply failed! Expected: "
            f"{setting['value']}, got: {current_value}"
        )

    print("MNEMOSYNE APPLY")
    print("================")
    print(f"File:        {filename}")
    print(f"Group:       {group}")
    print(f"Key:         {key}")
    print(f"Applied:     {current_value}")
    print("\nApply successful!")

def apply_all():
    """Applies all permanently saved settings."""

    data = load_manifest()
    settings = data["settings"]

    total = len(settings)
    successful = 0
    failed = 0

    print("MNEMOSYNE PERMANENT APPLY")
    print("=========================")
    print(f"Saved settings: {total}\n")

    for index, setting in enumerate(settings, start=1):
        entry = setting if isinstance(setting, dict) else {}

        print(
            f"[{index}/{total}] {entry.get('file', '?')} / "
            f"{entry.get('group', '?')} / {entry.get('key', '?')}"
        )

        try:
            apply_entry(setting)
            successful += 1
            print("Status: OK\n")

        except (
            OSError,
            ValueError,
            KeyError,
            subprocess.CalledProcessError,
            RuntimeError
        ) as error:
            failed += 1
            print(f"Status: ERROR – {error}\n")

    print("=========================")
    print(f"{total} settings processed.")
    print(f"{successful} successful.")
    print(f"{failed} failed.")

    return failed

def setting_matches(setting, search):
    """Checks whether a setting matches the search term (case-insensitive).

    Searches in the file name, group and key."""

    if not search:
        return True

    needle = search.casefold()

    return any(
        needle in str(setting.get(field, "")).casefold()
        for field in ("file", "group", "key")
    )


def list_settings(search=None):
    data = load_manifest()
    total = len(data["settings"])

    matches = [
        (index, setting)
        for index, setting in enumerate(data["settings"], start=1)
        if setting_matches(setting, search)
    ]

    print("MNEMOSYNE Linux Environment Management System")
    print("=============================================")
    print(f"Manifest: {MANIFEST}")
    print(f"Version:  {data['version']}")

    if search:
        print(f"Search:   {search}")
        print(f"Entries:  {len(matches)} of {total}\n")
    else:
        print(f"Entries:  {total}\n")

    if search and not matches:
        print(f"No settings found for: {search}")
        return

    for index, setting in matches:
        path = validate_setting(setting)

        print(f"--- Setting {index} ---")
        print(f"File:        {path}")
        print(f"Group:       {setting['group']}")
        print(f"Key:         {setting['key']}")
        print(f"Type:        {setting['type']}")
        print(f"Saved:       {setting['value']}")

        if path.is_file():
            current = read_current_value(
                path,
                setting["group"],
                setting["key"]
            )
            print(f"Current:     {'Key is missing!' if current is None else current}")
        else:
            print("Current:     File is missing!")

        print()

def build_autostart_entry():
    """Builds the content of the autostart file for apply-all."""

    script = Path(__file__).resolve()
    command = (
        f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} apply-all "
        f"> {shlex.quote(str(AUTOSTART_LOG))} 2>&1"
    )

    # Escaping according to the Desktop Entry Specification
    for char in ("\\", '"', "`", "$"):
        command = command.replace(char, "\\" + char)
    command = command.replace("\\", "\\\\").replace("%", "%%")

    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=MNEMOSYNE apply-all\n"
        f'Exec=sh -c "{command}"\n'
    )


def manage_autostart(action):
    """Enables or disables apply-all at login."""

    if action == "enable":
        AUTOSTART_FILE.parent.mkdir(parents=True, exist_ok=True)
        AUTOSTART_FILE.write_text(build_autostart_entry(), encoding="utf-8")
        print(f"Autostart enabled: {AUTOSTART_FILE}")
        print(f"Log after login:   {AUTOSTART_LOG}")

    elif action == "disable":
        if AUTOSTART_FILE.is_file():
            AUTOSTART_FILE.unlink()
            print("Autostart disabled.")
        else:
            print("Autostart was not active.")

    elif not AUTOSTART_FILE.is_file():
        print("Autostart: inactive")

    elif AUTOSTART_FILE.read_text(encoding="utf-8") == build_autostart_entry():
        print("Autostart: active")

    else:
        print("Autostart: entry is outdated or modified.")
        print("Run 'autostart enable' to recreate it.")


def main():
    parser = argparse.ArgumentParser(
        prog="MNEMOSYNE",
        description=VERSION_STRING
    )

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION_STRING
    )


    subparsers = parser.add_subparsers(dest="command")

    list_parser = subparsers.add_parser(
        "list",
        help="Show all saved settings (optionally filtered by a search term)"
    )

    list_parser.add_argument(
        "search",
        nargs="?",
        default=None,
        help="Only show settings whose file, group or key contains this text"
    )

    apply_parser = subparsers.add_parser(
        "apply",
        help="Apply a saved setting"
    )

    apply_parser.add_argument("file")
    apply_parser.add_argument("group")
    apply_parser.add_argument("key")

    remove_parser = subparsers.add_parser(
        "remove",
        help="Remove a saved setting"
    )

    remove_parser.add_argument("file")
    remove_parser.add_argument("group")
    remove_parser.add_argument("key")

    subparsers.add_parser(
        "apply-all",
        help="Apply all permanently saved settings"
    )

    capture_parser = subparsers.add_parser(
        "capture",
        help="Capture a current setting permanently"
    )

    capture_parser.add_argument("file")
    capture_parser.add_argument("group")
    capture_parser.add_argument("key")
    capture_parser.add_argument(
        "type",
        choices=sorted(ALLOWED_TYPES)
    )

    autostart_parser = subparsers.add_parser(
        "autostart",
        help="Run apply-all automatically at login"
    )

    autostart_parser.add_argument(
        "action",
        choices=["enable", "disable", "status"]
    )

    args = parser.parse_args()

    try:
        if args.command == "capture":
            capture_setting(
                args.file,
                args.group,
                args.key,
                args.type
            )

        elif args.command == "apply":
            apply_setting(
                args.file,
                args.group,
                args.key
            )

        elif args.command == "remove":
            remove_setting(
                args.file,
                args.group,
                args.key
            )

        elif args.command == "apply-all":
            if apply_all():
                sys.exit(1)

        elif args.command == "autostart":
            manage_autostart(args.action)

        elif args.command == "list":
            list_settings(args.search)

        else:
            parser.print_help()

    except (
        OSError,
        ValueError,
        KeyError,
        json.JSONDecodeError,
        subprocess.CalledProcessError
    ) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    ensure_installation()
    main()
