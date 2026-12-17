#!/usr/bin/env python3

# ==========================================
#         MNEMOSYNE v1.2.0-2 Open Beta
#   - Linux Environment Management System -
#                 By Cat
# ==========================================

import argparse
import contextlib
import io
import json
import os
import re
import shlex
import shutil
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
JSON_OUTPUT = "--json" in sys.argv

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

    if not JSON_OUTPUT:
        print("MLEMS: Installation required.")
        print("Setting up MLEMS CLI...")

    try:
        install_cli()
        if not JSON_OUTPUT:
            print("MLEMS installation completed successfully.")

            if str(COMMAND_DIR) not in os.environ.get("PATH", "").split(os.pathsep):
                print("WARNING: ~/.local/bin is not in PATH.")
                print('Add: export PATH="$HOME/.local/bin:$PATH"')

    except OSError as error:
        if JSON_OUTPUT:
            emit_json_error("installation_failed", str(error))
        else:
            print(f"Installation failed: {error}", file=sys.stderr)
            print("You can still use MLEMS with: python3 MLEMS.py")
        raise

# ==========================================
# MACHINE-READABLE OUTPUT
# ==========================================


def emit_json(payload, stream=None):
    """Writes one deterministic JSON object followed by a newline."""

    if stream is None:
        stream = sys.stdout
    json.dump(payload, stream, ensure_ascii=False, indent=2)
    stream.write("\n")


def emit_json_error(error_type, message, command=None, profile=None, manifest=None):
    emit_json(
        {
            "ok": False,
            "command": command,
            "profile": profile,
            "manifest": manifest,
            "exit_code": 1,
            "error": {
                "type": error_type,
                "message": message,
            },
        },
        stream=sys.stderr,
    )


# ==========================================
# VERSION INFORMATION
# ==========================================

PROJECT_NAME = "M-L.E.M.S."
PROJECT_DESCRIPTION = "MNEMOSYNE | Linux Environment Management System"
PROJECT_VERSION = "1.2.0"
PROJECT_STAGE = "Open Beta"
MANIFEST_VERSION = 2
DEFAULT_PROFILE = "default"
PROFILE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")

VERSION_STRING = (
    f"{PROJECT_NAME} v{PROJECT_VERSION}-{MANIFEST_VERSION} {PROJECT_STAGE} | {PROJECT_DESCRIPTION} |"
)

ENGINE_DIR = Path(__file__).resolve().parent
DEFAULT_MANIFEST = ENGINE_DIR / "manifest.json"
PROFILE_DIR = INSTALL_DIR / "profiles"
ACTIVE_PROFILE = DEFAULT_PROFILE
MANIFEST = DEFAULT_MANIFEST
KDE_CONFIG = Path.home() / ".config"
AUTOSTART_FILE = KDE_CONFIG / "autostart" / "mnemosyne.desktop"
AUTOSTART_LOG = Path.home() / "mnemosyne.log"
SYSTEMD_USER_DIR = KDE_CONFIG / "systemd" / "user"
SYSTEMD_USER_UNIT = SYSTEMD_USER_DIR / "mnemosyne.service"
SYSTEMD_USER_UNIT_NAME = "mnemosyne.service"
SYSTEMD_USER_UNIT_MARKER = "# Managed by MNEMOSYNE"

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
        if ACTIVE_PROFILE != DEFAULT_PROFILE:
            return {"version": MANIFEST_VERSION, "settings": []}
        raise FileNotFoundError(f"Manifest not found: {MANIFEST}")

    with MANIFEST.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if data.get("version") != 2:
        raise ValueError("Unknown manifest version.")

    if not isinstance(data.get("settings"), list):
        raise ValueError("'settings' must be a list.")

    return data


def set_active_profile(profile):
    """Selects the manifest used by all commands in this process."""

    if not isinstance(profile, str) or not PROFILE_NAME_PATTERN.fullmatch(profile):
        raise ValueError(
            "Invalid profile name. Use 1-64 letters, numbers, '_' or '-', "
            "starting with a letter or number."
        )

    global ACTIVE_PROFILE, MANIFEST
    ACTIVE_PROFILE = profile
    MANIFEST = (
        DEFAULT_MANIFEST
        if profile == DEFAULT_PROFILE
        else PROFILE_DIR / f"{profile}.json"
    )


def available_profiles():
    """Returns saved profile names, always including the default profile."""

    profiles = [DEFAULT_PROFILE]
    if PROFILE_DIR.is_dir():
        profiles.extend(
            path.stem
            for path in PROFILE_DIR.glob("*.json")
            if path.is_file()
            and PROFILE_NAME_PATTERN.fullmatch(path.stem)
            and path.stem != DEFAULT_PROFILE
        )
    return sorted(set(profiles), key=str.casefold)


def list_profiles():
    print("Available profiles:")
    for profile in available_profiles():
        marker = "*" if profile == ACTIVE_PROFILE else " "
        print(f"{marker} {profile}")
    print("Profiles are created when their first setting is saved.")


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


# ==========================================
# BACKENDS
# ==========================================

# MNEMOSYNE manages settings through "backends":
#   kde   – KDE KConfig files in ~/.config (kreadconfig6 / kwriteconfig6)
#   gnome – GNOME GSettings / dconf (gsettings)
#
# Manifest entries without a "backend" field are KDE entries. This keeps
# every manifest created by earlier versions working unchanged.

BACKEND_KDE = "kde"
BACKEND_GNOME = "gnome"
DEFAULT_BACKEND = BACKEND_KDE

# Fields that identify an entry for each backend.
IDENTITY_FIELDS = {
    BACKEND_KDE: ("file", "group", "key"),
    BACKEND_GNOME: ("schema", "key"),
}

# External tools each backend needs.
BACKEND_TOOLS = {
    BACKEND_KDE: ("kreadconfig6", "kwriteconfig6"),
    BACKEND_GNOME: ("gsettings",),
}

# GSettings schema ids, optionally with a path for relocatable schemas
# (SCHEMA:/path/to/instance/), and GSettings key names.
GSETTINGS_SCHEMA_PATTERN = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9_.-]*(:/[A-Za-z0-9_/.-]*/)?$"
)
GSETTINGS_KEY_PATTERN = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")


class BackendUnavailableError(RuntimeError):
    """Raised when the tools of a backend are not installed."""


def get_backend(setting):
    """Returns the backend of a manifest entry ('kde' if not specified)."""

    if not isinstance(setting, dict):
        raise ValueError("Invalid manifest entry.")

    backend = setting.get("backend", DEFAULT_BACKEND)

    if backend not in IDENTITY_FIELDS:
        raise ValueError(f"Unsupported backend: {backend}")

    return backend


def describe_setting(setting):
    """Short readable name of an entry, e.g. 'kwinrc / Xwayland / Scale'."""

    try:
        backend = get_backend(setting)
    except ValueError:
        return "?"

    return " / ".join(
        str(setting.get(field, "?")) for field in IDENTITY_FIELDS[backend]
    )


def entry_identity(setting):
    """Returns the identifying values of an entry as a tuple."""

    backend = get_backend(setting)
    return tuple(setting.get(field) for field in IDENTITY_FIELDS[backend])


def get_completion_candidates(words):
    """Returns shell completion candidates for the current command line."""

    words = list(words)
    set_active_profile(DEFAULT_PROFILE)

    if "--profile" in words:
        profile_index = words.index("--profile")
        if profile_index == len(words) - 1:
            return []
        if profile_index + 1 == len(words) - 1:
            prefix = words[-1].casefold()
            return [
                profile for profile in available_profiles()
                if profile.casefold().startswith(prefix)
            ]
        set_active_profile(words[profile_index + 1])
        del words[profile_index:profile_index + 2]

    commands = [
        "list", "apply", "apply-all", "update", "save", "save-group",
        "remove", "autostart", "profiles"
    ]
    if not words:
        return [*commands, "--profile", "--json"]
    if len(words) == 1:
        prefix = words[0].casefold()
        candidates = [*commands, "--profile", "--json"]
        return [
            candidate for candidate in candidates
            if candidate.startswith(prefix)
        ]

    command = words[0]
    previous = words[1:-1]
    prefix = words[-1]

    try:
        settings = [
            setting for setting in load_manifest()["settings"]
            if isinstance(setting, dict)
        ]
    except (OSError, ValueError, json.JSONDecodeError):
        settings = []

    kde_settings = [
        setting for setting in settings
        if isinstance(setting, dict)
        and setting.get("backend", DEFAULT_BACKEND) == BACKEND_KDE
    ]
    gnome_settings = [
        setting for setting in settings
        if isinstance(setting, dict)
        and setting.get("backend") == BACKEND_GNOME
    ]
    candidates = []

    def add_values(entries, field):
        for setting in entries:
            value = setting.get(field)
            if (
                isinstance(value, str)
                and value
                and "\n" not in value
                and "\r" not in value
                and value not in candidates
            ):
                candidates.append(value)

    def add_manifest_terms():
        for field in ("file", "group", "schema", "key"):
            add_values(settings, field)

    options = {
        "list": ["--changed", "--profile", "--json"],
        "apply": ["--profile", "--json"],
        "apply-all": ["--dry-run", "--profile", "--json"],
        "update": ["--all", "--profile", "--json"],
        "save": ["--profile", "--json"],
        "save-group": ["--profile", "--json"],
        "remove": ["--profile", "--json"],
        "profiles": ["--profile", "--json"],
    }

    if command not in commands:
        candidates = []
    elif command == "autostart":
        if previous and previous[-1] == "--method":
            candidates.extend(["desktop", "systemd"])
        elif previous and previous[-1] in ("enable", "disable", "status"):
            if prefix.startswith("-"):
                candidates.extend(["--method", "--profile"])
        elif previous and previous[-1] in ("desktop", "systemd"):
            candidates.extend(["enable", "disable", "status"])
        else:
            candidates.extend([
                "enable", "disable", "status", "--method", "--profile"
            ])
    elif prefix.startswith("-") or (not prefix and command in options):
        candidates.extend(options.get(command, []))
    elif command in ("apply", "remove"):
        if len(previous) == 0:
            add_manifest_terms()
        elif len(previous) == 1:
            filename_or_schema = previous[0]
            for setting in kde_settings:
                if setting.get("file") == filename_or_schema:
                    add_values(
                        [item for item in kde_settings
                         if item.get("file") == filename_or_schema],
                        "group"
                    )
            for setting in gnome_settings:
                if setting.get("schema") == filename_or_schema:
                    add_values(
                        [item for item in gnome_settings
                         if item.get("schema") == filename_or_schema],
                        "key"
                    )
        elif len(previous) == 2:
            filename, group = previous
            add_values(
                [setting for setting in kde_settings
                 if setting.get("file") == filename
                 and setting.get("group") == group],
                "key"
            )
    elif command in ("list", "update"):
        if not previous or all(item.startswith("-") for item in previous):
            add_manifest_terms()
    elif command == "save":
        if len(previous) == 0:
            add_values(kde_settings, "file")
            add_values(gnome_settings, "schema")
        elif len(previous) == 1:
            filename_or_schema = previous[0]
            add_values(
                [setting for setting in kde_settings
                 if setting.get("file") == filename_or_schema],
                "group"
            )
            add_values(
                [setting for setting in gnome_settings
                 if setting.get("schema") == filename_or_schema],
                "key"
            )
        elif len(previous) == 2:
            filename, group = previous
            add_values(
                [setting for setting in kde_settings
                 if setting.get("file") == filename
                 and setting.get("group") == group],
                "key"
            )
        elif len(previous) == 3:
            candidates.extend(sorted(ALLOWED_TYPES))
    elif command == "save-group":
        if len(previous) == 0:
            add_values(kde_settings, "file")
        elif len(previous) == 1:
            filename = previous[0]
            add_values(
                [setting for setting in kde_settings
                 if setting.get("file") == filename],
                "group"
            )
    prefix = prefix.casefold()
    return [
        candidate for candidate in candidates
        if candidate.casefold().startswith(prefix)
    ]


def missing_tool(backend):
    """Returns the name of a missing tool of the backend, or None."""

    for tool in BACKEND_TOOLS[backend]:
        if shutil.which(tool) is None:
            return tool

    return None


def require_backend_tools(backend):
    tool = missing_tool(backend)

    if tool:
        raise BackendUnavailableError(
            f"{tool} not found (needed for {backend} settings)."
        )


def validate_gsettings_names(schema, key):
    if not isinstance(schema, str) or not GSETTINGS_SCHEMA_PATTERN.match(schema):
        raise ValueError(f"Invalid GSettings schema: {schema}")

    if not isinstance(key, str) or not GSETTINGS_KEY_PATTERN.match(key):
        raise ValueError(f"Invalid GSettings key: {key}")


def validate_setting(setting):
    """Validates a manifest entry.

    Returns the resolved config path for KDE entries and None for
    GNOME entries."""

    backend = get_backend(setting)

    if backend == BACKEND_GNOME:
        validate_gsettings_names(setting.get("schema"), setting.get("key"))
        return None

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


def read_gsettings_value(schema, key):
    """Reads a GSettings value in GVariant text format.

    Returns None if the schema or key does not exist."""

    result = subprocess.run(
        ["gsettings", "get", schema, key],
        capture_output=True,
        text=True,
        env={**os.environ, "LC_ALL": "C"}
    )

    if result.returncode != 0:
        error = result.stderr.strip()

        if error.startswith(("No such schema", "No such key")):
            return None

        raise RuntimeError(f"gsettings failed: {error or 'unknown error'}")

    return result.stdout.rstrip("\n")


def save_manifest(data):
    """Writes the manifest atomically."""

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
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


def entry_matches(entry, backend, parts):
    """Checks whether a manifest entry has the given backend and identity."""

    if not isinstance(entry, dict):
        return False

    try:
        entry_backend = get_backend(entry)
    except ValueError:
        return False

    return (
        entry_backend == backend
        and entry_identity(entry) == tuple(parts)
    )


def find_setting(data, backend, parts):
    return next(
        (
            entry for entry in data["settings"]
            if entry_matches(entry, backend, parts)
        ),
        None
    )


def upsert_setting(data, new_entry):
    """Adds a new entry or updates an existing one.

    Returns 'updated' or 'newly saved'."""

    backend = get_backend(new_entry)
    existing = find_setting(data, backend, entry_identity(new_entry))

    if existing:
        existing.update(new_entry)
        return "updated"

    data["settings"].append(new_entry)
    return "newly saved"


def save_setting(filename, group, key, value_type):
    """Saves a current KDE value into the manifest."""

    if value_type not in ALLOWED_TYPES:
        raise ValueError(f"Unsupported type: {value_type}")

    require_backend_tools(BACKEND_KDE)

    config_path = resolve_config_file(filename, require_exists=True)

    data = load_manifest()

    current_value = read_current_value(config_path, group, key)

    if current_value is None:
        raise ValueError(
            f"Key not found: {filename} / {group} / {key}"
        )

    # KDE entries stay in their original format (no "backend" field).
    action = upsert_setting(data, {
        "file": filename,
        "group": group,
        "key": key,
        "type": value_type,
        "value": current_value
    })

    save_manifest(data)

    print("MNEMOSYNE SAVE KDE")
    print("==================")
    print(f"File:      {filename}")
    print(f"Group:     {group}")
    print(f"Key:       {key}")
    print(f"Value:     {current_value}")
    print(f"Status:    {action}")
    print("\nManifest saved successfully.")


def list_kde_group_keys(path, group):
    """Lists keys in a KConfig group without changing their values."""

    keys = []
    current_group = None

    with path.open("r", encoding="utf-8") as file:
        for line in file:
            stripped = line.strip()

            if not stripped or stripped.startswith(("#", ";")):
                continue

            if stripped.startswith("[") and stripped.endswith("]"):
                current_group = stripped[1:-1]
                current_group = re.sub(r"\]\[\$[ie]$", "", current_group)
                current_group = re.sub(r"\[\$[ie]\]$", "", current_group)
                continue

            if current_group != group or "=" not in line:
                continue

            key = line.split("=", 1)[0].strip()
            if key.endswith("[$d]"):
                continue
            key = re.sub(r"\[\$[ie]\]$", "", key)

            if key and key not in keys:
                keys.append(key)

    return keys


def infer_kde_type(value):
    """Suggests a KDE type from a value's text; the user can override it."""

    if value.lower() in {"true", "false"}:
        return "bool"
    if re.fullmatch(r"[+-]?\d+", value):
        return "int"
    if re.fullmatch(
        r"[+-]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)", value
    ) or re.fullmatch(r"[+-]?(?:\d+\.\d*|\.\d+)", value):
        return "double"
    return "string"


def save_group(filename, group):
    """Saves every key in a KDE group, prompting for each value type."""

    if not isinstance(group, str) or not group:
        raise ValueError("Invalid or missing group name.")
    if not sys.stdin.isatty():
        raise ValueError("save-group requires an interactive terminal to select types.")

    require_backend_tools(BACKEND_KDE)
    config_path = resolve_config_file(filename, require_exists=True)
    keys = list_kde_group_keys(config_path, group)

    if not keys:
        raise ValueError(f"No keys found in group: {filename} / {group}")

    data = load_manifest()
    values = {}
    for key in keys:
        value = read_current_value(config_path, group, key)
        if value is None:
            raise ValueError(f"Key not found: {filename} / {group} / {key}")
        values[key] = value

    entries = []
    type_choices = ", ".join(sorted(ALLOWED_TYPES))
    for key, value in values.items():
        suggested_type = infer_kde_type(value)
        while True:
            selected_type = input(
                f"Type for {key} ({type_choices}; suggested {suggested_type}): "
            ).strip()
            if not selected_type:
                selected_type = suggested_type
            if selected_type in ALLOWED_TYPES:
                break
            print(f"Unsupported type. Choose one of: {type_choices}")

        entries.append({
            "file": filename,
            "group": group,
            "key": key,
            "type": selected_type,
            "value": value
        })

    actions = [upsert_setting(data, entry) for entry in entries]
    save_manifest(data)

    print("MNEMOSYNE SAVE KDE GROUP")
    print("========================")
    print(f"File:      {filename}")
    print(f"Group:     {group}")
    for entry, action in zip(entries, actions):
        print(f"{entry['key']}: {entry['value']} ({entry['type']}, {action})")
    print("\nManifest saved successfully.")


def save_gnome_setting(schema, key):
    """Saves a current GNOME (GSettings) value into the manifest."""

    validate_gsettings_names(schema, key)
    require_backend_tools(BACKEND_GNOME)

    data = load_manifest()

    current_value = read_gsettings_value(schema, key)

    if current_value is None:
        raise ValueError(f"Key not found: {schema} / {key}")

    action = upsert_setting(data, {
        "backend": BACKEND_GNOME,
        "schema": schema,
        "key": key,
        "value": current_value
    })

    save_manifest(data)

    print("MNEMOSYNE SAVE GNOME")
    print("====================")
    print(f"Schema:    {schema}")
    print(f"Key:       {key}")
    print(f"Value:     {current_value}")
    print(f"Status:    {action}")
    print("\nManifest saved successfully.")


def remove_setting(backend, parts):
    """Removes an entry from the manifest. The system stays unchanged."""

    data = load_manifest()

    remaining = [
        entry for entry in data["settings"]
        if not entry_matches(entry, backend, parts)
    ]

    if len(remaining) == len(data["settings"]):
        raise ValueError(
            f"Setting not found in manifest: {' / '.join(parts)}"
        )

    data["settings"] = remaining
    save_manifest(data)

    print("MNEMOSYNE REMOVE")
    print("================")

    for label, value in zip(IDENTITY_FIELDS[backend], parts):
        print(f"{label.capitalize() + ':':<11}{value}")

    print("\nRemoved from manifest.")


def apply_setting(backend, parts):
    """Applies a saved value to the current session."""

    data = load_manifest()

    setting = find_setting(data, backend, parts)

    if setting is None:
        raise ValueError(
            f"Setting not found in manifest: {' / '.join(parts)}"
        )

    apply_entry(setting)


def apply_entry(setting):
    """Validates a manifest entry and applies it."""

    backend = get_backend(setting)
    config_path = validate_setting(setting)

    require_backend_tools(backend)

    if backend == BACKEND_GNOME:
        apply_gnome_entry(setting)
    else:
        apply_kde_entry(setting, config_path)


def apply_kde_entry(setting, config_path):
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

    print("MNEMOSYNE APPLY KDE")
    print("===================")
    print(f"File:        {filename}")
    print(f"Group:       {group}")
    print(f"Key:         {key}")
    print(f"Applied:     {current_value}")
    print("\nApply successful!")


def apply_gnome_entry(setting):
    schema = setting["schema"]
    key = setting["key"]

    value = setting.get("value")

    if not isinstance(value, str) or not value:
        raise ValueError("Invalid or missing setting value.")

    # GVariant text never starts with "--"; this also keeps the value
    # from being read as a gsettings option.
    if value.startswith("--") or "\0" in value:
        raise ValueError("Unsafe setting value.")

    # Values like -0.5 work as they are; gsettings does not accept "--".
    result = subprocess.run(
        ["gsettings", "set", schema, key, value],
        capture_output=True,
        text=True,
        env={**os.environ, "LC_ALL": "C"}
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"gsettings set failed: {result.stderr.strip() or 'unknown error'}"
        )

    current_value = read_gsettings_value(schema, key)

    if current_value != value:
        raise RuntimeError(
            f"Apply failed! Expected: {value}, got: {current_value}"
        )

    print("MNEMOSYNE APPLY GNOME")
    print("=====================")
    print(f"Schema:      {schema}")
    print(f"Key:         {key}")
    print(f"Applied:     {current_value}")
    print("\nApply successful!")


def get_current_state(setting):
    """Validates a manifest entry and reads its current value.

    Returns (location, state, current). The state is one of:
      "ok"                 – current holds the current value
      "key_missing"        – key (or GSettings schema) does not exist
      "file_missing"       – KDE config file does not exist
      "backend_unavailable" – current holds the name of the missing tool
    """

    backend = get_backend(setting)
    path = validate_setting(setting)

    location = path if backend == BACKEND_KDE else setting["schema"]

    tool = missing_tool(backend)
    if tool:
        return location, "backend_unavailable", tool

    if backend == BACKEND_KDE:
        if not path.is_file():
            return location, "file_missing", None

        current = read_current_value(path, setting["group"], setting["key"])
    else:
        current = read_gsettings_value(setting["schema"], setting["key"])

    if current is None:
        return location, "key_missing", None

    return location, "ok", current


def apply_all(dry_run=False):
    """Applies all permanently saved settings.

    With dry_run=True nothing is written; MNEMOSYNE only reports
    what apply-all would change.

    Entries whose backend is not installed on this system are skipped."""

    data = load_manifest()
    settings = data["settings"]

    total = len(settings)
    successful = 0
    failed = 0
    skipped = 0
    would_change = 0
    unchanged = 0

    if dry_run:
        print("MNEMOSYNE APPLY-ALL (DRY RUN)")
        print("=============================")
        print("Nothing will be written.")
    else:
        print("MNEMOSYNE APPLY-ALL")
        print("===================")

    print(f"Saved settings: {total}\n")

    for index, setting in enumerate(settings, start=1):
        print(f"[{index}/{total}] {describe_setting(setting)}")

        try:
            if dry_run:
                location, state, current = get_current_state(setting)

                if state == "backend_unavailable":
                    skipped += 1
                    print(
                        f"Status: SKIPPED – {current} not found "
                        f"(needed for {get_backend(setting)} settings).\n"
                    )
                    continue

                if state == "file_missing":
                    raise FileNotFoundError(
                        f"Config file is missing: {location}"
                    )

                if state == "key_missing" and get_backend(setting) == BACKEND_GNOME:
                    raise ValueError("GSettings schema or key not found.")

                if state == "ok" and current == setting.get("value"):
                    unchanged += 1
                    print("Status: unchanged\n")
                else:
                    would_change += 1
                    shown = "<missing key>" if current is None else current
                    print(f"Status: would change: {shown} -> {setting.get('value')}\n")

            else:
                apply_entry(setting)
                successful += 1
                print("Status: OK\n")

        except BackendUnavailableError as error:
            skipped += 1
            print(f"Status: SKIPPED – {error}\n")

        except (
            OSError,
            ValueError,
            KeyError,
            subprocess.CalledProcessError,
            RuntimeError
        ) as error:
            failed += 1
            print(f"Status: ERROR – {error}\n")

    if dry_run:
        print("=============================")
        print(f"{total} settings checked (dry run).")
        print(f"{would_change} would change.")
        print(f"{unchanged} already up to date.")
    else:
        print("===================")
        print(f"{total} settings processed.")
        print(f"{successful} successful.")

    print(f"{failed} failed.")

    if skipped:
        print(f"{skipped} skipped (backend not installed).")

    return failed


def setting_matches(setting, search):
    """Checks whether a setting matches the search term (case-insensitive).

    Searches in the file name, group, schema and key."""

    if not search:
        return True

    needle = search.casefold()

    return any(
        needle in str(setting.get(field, "")).casefold()
        for field in ("file", "group", "schema", "key")
    )


def format_current(backend, state, current):
    if state == "backend_unavailable":
        return f"Not available ({current} not found)"

    if state == "file_missing":
        return "File is missing!"

    if state == "key_missing":
        return "Schema or key not found!" if backend == BACKEND_GNOME else "Key is missing!"

    return current


def list_settings(search=None, changed_only=False):
    data = load_manifest()
    total = len(data["settings"])

    rows = []

    for index, setting in enumerate(data["settings"], start=1):
        if not setting_matches(setting, search):
            continue

        location, state, current = get_current_state(setting)

        # Entries that cannot be checked here are not "changed".
        changed = (
            state in ("file_missing", "key_missing")
            or (state == "ok" and current != setting["value"])
        )

        if changed_only and not changed:
            continue

        rows.append((index, setting, location, state, current))

    print("MNEMOSYNE Linux Environment Management System")
    print("=============================================")
    print(f"Manifest: {MANIFEST}")
    print(f"Version:  {data['version']}")

    if search:
        print(f"Search:   {search}")

    if changed_only:
        print("Filter:   changed only")

    if search or changed_only:
        print(f"Entries:  {len(rows)} of {total}\n")
    else:
        print(f"Entries:  {total}\n")

    if not rows:
        if changed_only and search:
            print(f"No changed settings found for: {search}")
        elif changed_only:
            print("No changed settings. Everything matches the manifest.")
        elif search:
            print(f"No settings found for: {search}")
        return

    for index, setting, location, state, current in rows:
        backend = get_backend(setting)

        print(f"--- Setting {index} ---")
        print(f"Backend:     {backend}")

        if backend == BACKEND_GNOME:
            print(f"Schema:      {setting['schema']}")
            print(f"Key:         {setting['key']}")
        else:
            print(f"File:        {location}")
            print(f"Group:       {setting['group']}")
            print(f"Key:         {setting['key']}")
            print(f"Type:        {setting['type']}")

        print(f"Saved:       {setting['value']}")
        print(f"Current:     {format_current(backend, state, current)}")
        print()


def update_settings(search=None, update_all=False):
    """Re-reads the current values of saved settings into the manifest."""

    if search and update_all:
        raise ValueError("Use either a search term or --all, not both.")

    if not search and not update_all:
        raise ValueError(
            "Please give a search term or use --all to update every setting."
        )

    data = load_manifest()

    targets = [
        setting for setting in data["settings"]
        if isinstance(setting, dict) and setting_matches(setting, search)
    ]

    if not targets:
        raise ValueError(f"No settings found for: {search}")

    updated = 0
    unchanged = 0
    skipped = 0

    print("MNEMOSYNE UPDATE")
    print("================")
    print(f"Settings to check: {len(targets)}\n")

    for setting in targets:
        label = describe_setting(setting)
        backend = get_backend(setting)

        location, state, current = get_current_state(setting)

        if state != "ok":
            skipped += 1
            reason = format_current(backend, state, current)
            print(f"{label}\n  Skipped: {reason[0].lower() + reason[1:]}\n")

        elif current == setting["value"]:
            unchanged += 1
            print(f"{label}\n  Unchanged: {current}\n")

        else:
            print(f"{label}\n  Updated: {setting['value']} -> {current}\n")
            setting["value"] = current
            updated += 1

    if updated:
        save_manifest(data)

    print("================")
    print(f"{updated} updated.")
    print(f"{unchanged} unchanged.")
    print(f"{skipped} skipped.")

    if updated:
        print("\nManifest saved successfully.")


def select_setting(search):
    """Finds exactly one manifest entry by search term.

    With several matches the user can choose one in an interactive
    terminal. Without a terminal MNEMOSYNE refuses to guess."""

    data = load_manifest()

    matches = [
        setting for setting in data["settings"]
        if isinstance(setting, dict) and setting_matches(setting, search)
    ]

    if not matches:
        raise ValueError(f"No settings found for: {search}")

    if len(matches) == 1:
        return matches[0]

    print(f"{len(matches)} settings match '{search}':\n")

    for number, setting in enumerate(matches, start=1):
        print(f"  [{number}] {describe_setting(setting)}")

    if not sys.stdin.isatty():
        raise ValueError(
            "Search is ambiguous. Use a more specific term "
            "or give the full identifier."
        )

    try:
        choice = input("\nSelect a number (Enter to cancel): ").strip()
    except EOFError:
        choice = ""

    if not choice:
        raise ValueError("Cancelled.")

    if not choice.isdigit() or not 1 <= int(choice) <= len(matches):
        raise ValueError("Invalid selection.")

    print()
    return matches[int(choice) - 1]


def resolve_target(parts):
    """Turns command arguments into (backend, identifying values).

    Accepts one search term, SCHEMA KEY (GNOME) or FILE GROUP KEY (KDE)."""

    if len(parts) == 1:
        setting = select_setting(parts[0])
        return get_backend(setting), entry_identity(setting)

    if len(parts) == 2:
        return BACKEND_GNOME, tuple(parts)

    if len(parts) == 3:
        return BACKEND_KDE, tuple(parts)

    raise ValueError(
        "Use one search term, SCHEMA KEY (GNOME) or FILE GROUP KEY (KDE)."
    )


def build_apply_all_command():
    command = [sys.executable, str(Path(__file__).resolve())]
    if ACTIVE_PROFILE != DEFAULT_PROFILE:
        command.extend(["--profile", ACTIVE_PROFILE])
    command.append("apply-all")
    return command


def build_autostart_entry():
    """Builds the content of the autostart file for apply-all."""

    command = (
        " ".join(shlex.quote(argument) for argument in build_apply_all_command())
        + " "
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


def systemd_quote_argument(value):
    """Quotes one argument for a systemd unit's ExecStart directive."""

    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
    escaped = escaped.replace("%", "%%")
    return f'"{escaped}"'


def build_systemd_user_service():
    """Builds a Plasma user service that applies the manifest at login."""

    command = " ".join(
        systemd_quote_argument(argument)
        for argument in build_apply_all_command()
    )

    return (
        f"{SYSTEMD_USER_UNIT_MARKER}\n"
        "[Unit]\n"
        "Description=MNEMOSYNE apply-all\n"
        "After=plasma-workspace.target\n"
        "\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={command}\n"
        "\n"
        "[Install]\n"
        "WantedBy=plasma-workspace.target\n"
    )


def systemd_user_command(*arguments, check=True, capture_output=False):
    return subprocess.run(
        ["systemctl", "--user", *arguments],
        check=check,
        capture_output=capture_output,
        text=True,
    )


def manage_systemd_autostart(action):
    """Enables or disables apply-all through a Plasma user service."""

    if SYSTEMD_USER_UNIT.is_symlink():
        raise ValueError(
            f"Refusing to manage a symlink: {SYSTEMD_USER_UNIT}"
        )

    unit_exists = SYSTEMD_USER_UNIT.is_file()
    if unit_exists:
        current_unit = SYSTEMD_USER_UNIT.read_text(encoding="utf-8")
        if not current_unit.startswith(f"{SYSTEMD_USER_UNIT_MARKER}\n"):
            raise FileExistsError(
                f"Refusing to overwrite an unmanaged unit: {SYSTEMD_USER_UNIT}"
            )

    if action == "enable":
        SYSTEMD_USER_DIR.mkdir(parents=True, exist_ok=True)
        SYSTEMD_USER_UNIT.write_text(
            build_systemd_user_service(), encoding="utf-8"
        )
        systemd_user_command("daemon-reload")
        systemd_user_command("enable", SYSTEMD_USER_UNIT_NAME)
        print(f"Autostart enabled: {SYSTEMD_USER_UNIT}")
        print(f"View logs with: journalctl --user -u {SYSTEMD_USER_UNIT_NAME}")
        return

    if not unit_exists:
        if action == "disable":
            print("Autostart was not active.")
        else:
            print("Autostart (systemd): inactive")
        return

    result = systemd_user_command(
        "is-enabled", SYSTEMD_USER_UNIT_NAME,
        check=False, capture_output=True
    )
    if result.returncode not in (0, 1):
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"systemctl --user failed: {detail}")

    if action == "disable":
        was_enabled = result.returncode == 0
        if was_enabled:
            systemd_user_command("disable", SYSTEMD_USER_UNIT_NAME)
        SYSTEMD_USER_UNIT.unlink()
        systemd_user_command("daemon-reload")
        if was_enabled or unit_exists:
            print("Autostart disabled.")
        else:
            print("Autostart was not active.")
        return

    if result.returncode == 0:
        print("Autostart (systemd): enabled")
    else:
        print("Autostart (systemd): inactive")

    if SYSTEMD_USER_UNIT.read_text(encoding="utf-8") != build_systemd_user_service():
        print("Autostart: service file is outdated or modified.")
        print("Run 'autostart enable --method systemd' to recreate it.")


def manage_autostart(action, method="desktop"):
    """Enables or disables apply-all at login."""

    if method == "systemd":
        manage_systemd_autostart(action)
        return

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
    if sys.argv[1:2] == ["__complete"]:
        try:
            candidates = get_completion_candidates(sys.argv[2:])
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            candidates = []
        if candidates:
            print("\n".join(candidates))
        return

    parser = argparse.ArgumentParser(
        prog="MNEMOSYNE",
        description=VERSION_STRING
    )

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION_STRING
    )
    parser.add_argument(
        "--profile",
        default=DEFAULT_PROFILE,
        help="Select a manifest profile (default: default)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Write machine-readable JSON output"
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
        help="Only show settings whose file, group, schema or key contains this text"
    )

    list_parser.add_argument(
        "--changed",
        action="store_true",
        help="Only show settings whose current value differs from the saved one"
    )

    apply_parser = subparsers.add_parser(
        "apply",
        help="Apply a saved setting"
    )

    apply_parser.add_argument(
        "target",
        nargs="+",
        help="A search term, SCHEMA KEY (GNOME) or FILE GROUP KEY (KDE)"
    )

    remove_parser = subparsers.add_parser(
        "remove",
        help="Remove a saved setting"
    )

    remove_parser.add_argument(
        "target",
        nargs="+",
        help="A search term, SCHEMA KEY (GNOME) or FILE GROUP KEY (KDE)"
    )

    apply_all_parser = subparsers.add_parser(
        "apply-all",
        help="Apply all permanently saved settings"
    )

    apply_all_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only show what would change, without writing anything"
    )

    update_parser = subparsers.add_parser(
        "update",
        help="Update saved values from the current system configuration"
    )

    update_parser.add_argument(
        "search",
        nargs="?",
        default=None,
        help="Only update settings whose file, group, schema or key contains this text"
    )

    update_parser.add_argument(
        "--all",
        action="store_true",
        help="Update every saved setting"
    )

    save_parser = subparsers.add_parser(
        "save",
        help="Save a current setting permanently"
    )

    save_parser.add_argument(
        "target",
        nargs="+",
        help=(
            "SCHEMA KEY for GNOME, or FILE GROUP KEY TYPE for KDE "
            f"(types: {', '.join(sorted(ALLOWED_TYPES))})"
        )
    )

    save_group_parser = subparsers.add_parser(
        "save-group",
        help="Save every current setting in a KDE group"
    )

    save_group_parser.add_argument("file", help="KDE config file inside ~/.config")
    save_group_parser.add_argument("group", help="KConfig group to save")

    autostart_parser = subparsers.add_parser(
        "autostart",
        help="Run apply-all automatically at login"
    )

    autostart_parser.add_argument(
        "action",
        choices=["enable", "disable", "status"]
    )
    autostart_parser.add_argument(
        "--method",
        choices=["desktop", "systemd"],
        default="desktop",
        help="Autostart mechanism (default: desktop entry)"
    )

    profiles_parser = subparsers.add_parser(
        "profiles",
        help="List available manifest profiles"
    )

    for command_parser in (
        list_parser, apply_parser, remove_parser, apply_all_parser,
        update_parser, save_parser, save_group_parser, autostart_parser,
        profiles_parser
    ):
        command_parser.add_argument(
            "--profile",
            default=argparse.SUPPRESS,
            help="Select a manifest profile"
        )
        command_parser.add_argument(
            "--json",
            action="store_true",
            default=argparse.SUPPRESS,
            help="Write machine-readable JSON output"
        )

    args = parser.parse_args()
    json_output = args.json
    global JSON_OUTPUT
    JSON_OUTPUT = json_output

    try:
        set_active_profile(args.profile)
        captured = io.StringIO()
        exit_code = 0

        with contextlib.redirect_stdout(captured):
            if args.command == "save":
                if len(args.target) == 2:
                    save_gnome_setting(*args.target)
                elif len(args.target) == 4:
                    save_setting(*args.target)
                else:
                    raise ValueError(
                        "Use SCHEMA KEY (GNOME) or FILE GROUP KEY TYPE (KDE)."
                    )

            elif args.command == "save-group":
                save_group(args.file, args.group)

            elif args.command == "apply":
                apply_setting(*resolve_target(args.target))

            elif args.command == "remove":
                remove_setting(*resolve_target(args.target))

            elif args.command == "apply-all":
                exit_code = apply_all(dry_run=args.dry_run)

            elif args.command == "update":
                update_settings(args.search, update_all=args.all)

            elif args.command == "autostart":
                manage_autostart(args.action, args.method)

            elif args.command == "profiles":
                list_profiles()

            elif args.command == "list":
                list_settings(args.search, changed_only=args.changed)

            else:
                parser.print_help()

        if json_output:
            emit_json(
                {
                    "ok": exit_code == 0,
                    "command": args.command,
                    "profile": ACTIVE_PROFILE,
                    "manifest": str(MANIFEST),
                    "exit_code": exit_code,
                    "output": captured.getvalue(),
                }
            )
            if exit_code:
                raise SystemExit(exit_code)
        else:
            sys.stdout.write(captured.getvalue())

    except (
        OSError,
        ValueError,
        KeyError,
        json.JSONDecodeError,
        subprocess.CalledProcessError,
        RuntimeError,
        EOFError
    ) as error:
        if json_output:
            emit_json_error(
                type(error).__name__,
                str(error),
                command=args.command,
                profile=ACTIVE_PROFILE,
                manifest=str(MANIFEST),
            )
        else:
            print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)

if __name__ == "__main__":
    if sys.argv[1:2] != ["__complete"]:
        ensure_installation()
    main()
