# Projektanweisungen für MNEMOSYNE

## Projektübersicht

- Diese Repository enthält die Linux-CLI MNEMOSYNE (`MLEMS.py`) und das Manifest `manifest.json`.
- Die Engine verwaltet KDE-KConfig-Einträge und GNOME/GSettings-Einträge.
- Die Sprache ist Python 3 mit der Standardbibliothek; es gibt kein externes Python-Framework und keine Abhängigkeiten.
- Änderungen sollen klein, direkt und rückwärtskompatibel zur Manifest-Version 2 bleiben.

## Architektur und Datenformat

- Behalte die aktuelle Struktur bei, solange keine größere Umstrukturierung ausdrücklich verlangt ist. Die CLI ist absichtlich weitgehend in `MLEMS.py` monolithisch organisiert.
- KDE-Einträge verwenden `file`, `group`, `key`, `type` und `value`. Das Feld `backend` wird für KDE nicht benötigt.
- GNOME-Einträge verwenden `backend: "gnome"`, `schema`, `key` und `value`. Werte bleiben GVariant-Text.
- Unterstützte KDE-Typen sind nur `string`, `int`, `double` und `bool`.
- Manifeständerungen müssen `manifest.json` atomar über `save_manifest()` schreiben.
- Manifest-Einträge für KDE und GNOME müssen über ihre Identitätsfelder eindeutig auflösbar sein.
- Prüfe Versionen, Manifest-Schema und beschreibende Ausgabe gemeinsam, wenn sich die öffentliche CLI oder das Datenformat ändert.

## Sicherheit und Systemzugriff

- KDE-Konfigurationspfade dürfen nur in `~/.config` liegen. Erhalte die Prüfung in `resolve_config_file()` gegen absolute Pfade, `..`, Symlinks und ungültige Zeichen.
- GNOME-Schema- und Schlüsselnamen müssen über die bestehenden Validierungsregeln geprüft werden.
- Vermeide Shell-Aufrufe für externe Kommandos; verwende `subprocess` mit expliziten Argumentlisten.
- Verhindere, dass Werte als Befehlsoptionen interpretiert werden und verhindere unsichere Eingaben wie NUL-Bytes.
- Teste zustandsändernde Befehle nicht direkt auf dem Arbeitsplatz. Verwende `--help`, `--version`, Syntaxprüfung oder isolierte Umgebungen.
- Änderungen an `apply`, `apply-all`, `update`, `save`, `remove` oder `autostart` müssen prüfen, ob ein Fehler den lokalen Benutzerstatus oder das Manifest unerwartet verändert.

## Implementierungsstil

- Verwende vorhandene Konstanten, Validierungsfunktionen, Backend-Dispatch und Exception-Behandlung statt parallele Hilfslogik einzuführen.
- Behalte aussagekräftige Funktionsnamen und die bestehende Textausgabe für CLI-Befehle bei.
- Verwende Typpragmatik nur dort, wo sie Klarheit erhöht; das Projekt enthält keine Typ-Annotationen als feste Vorgabe.
- Erzeuge keine neuen Abhängigkeiten oder Build-Werkzeuge, wenn eine Lösung mit der Python-Standardbibliothek möglich ist.
- Aktualisiere `README.md`, wenn sich Befehle, Argumente, Manifestfelder oder unterstützte Backends ändern.

## CLI und Fehlerbehandlung

- Neue Unterbefehle werden in `main()` über `argparse` und Unterparser definiert.
- Eingaben werden zu validierten Backend-Identitäten aufgelöst; Mehrdeutigkeiten dürfen ohne interaktive Auswahl nicht erraten werden.
- Fehler sollen als `stderr`/`ERROR:` enden und einen von `main()` kontrollierten Exit-Code ungleich 0 verwenden.
- Ein fehlendes Backend-Werkzeug darf einen Eintrag überspringen, aber keine unbeabsichtigte Manifest- oder Systemänderung auslösen.
- `apply-all --dry-run` muss schreibgeschützt bleiben.
- Re-Reads nach `apply` sollen bestätigen, dass der gewünschte Wert tatsächlich gesetzt wurde.

## Prüfung

- Es gibt derzeit keine Testsuite. Bei Verhalten mit fehlender Abdeckung mindestens gezielte Prüfungen ergänzen oder, wenn keine Test-Infrastruktur sinnvoll ist, reproduzierbare CLI-Prüfungen dokumentieren.
- Nach Änderungen mindestens ausführen:
  - `python3 -m py_compile MLEMS.py`
  - `python3 MLEMS.py --help`
  - `python3 MLEMS.py --version`
- Zusätzliche Prüfungen nach Betroffenen auswählen:
  - Manifestlogik mit temporären oder isolierten Manifestdaten testen.
  - KDE-Änderungen mit einem isolierten KConfig-Testpfad oder Mocking der externen Kommandos prüfen.
  - GNOME-Änderungen nur mit nicht kritischen, temporären GSettings-Werten oder gemockten `gsettings`-Aufrufen prüfen.
  - `apply-all --dry-run` vor jedem zustandsändernden Restore-Befehl verwenden.
