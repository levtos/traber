# Entscheidung zum Domainwechsel

[Auftrag #5](https://github.com/Levtos/traber/issues/5) und
[ADR 0003, Punkt 4](https://github.com/Levtos/control/blob/main/docs/adr/0003-kaleido-app.md)
legen die Rolle von Orbis fest. Prisma beschreibt die Funktionen. Orbis übermittelt
einen einzelnen Befehl und wertet weder Beleuchtung noch Tastenbelegung aus.

## Warum der bisherige Eintrag bleibt

In HA Core 2026.10.0 hat
[ConfigEntries.async_update_entry](https://github.com/home-assistant/core/blob/2026.10.0/homeassistant/config_entries.py#L2668-L2704)
keinen Parameter zum Ändern der Domain. Orbis übernimmt deshalb die Daten,
Optionen und den benutzerdefinierten Titel in einen eigenen Eintrag. Dessen
eindeutige Kennung verweist auf den deaktivierten Traber-Eintrag. Der
veröffentlichte Traber hat keine eigene Sperre gegen Parallelbetrieb. Orbis
verweigert den Start, solange HA noch Traber laden kann, dessen Dienste
existieren oder der bisherige Eintrag nicht vollständig deaktiviert ist.

1. Vor dem Anlegen der Plattformen prüft Orbis Besitzer, geladene Entitäten
   und belegte Zielkennungen. Unbekannte Untereinträge und Geräte mit
   untergeordneten Geräten führen zum Abbruch. Die alte Integration erzeugt
   selbst keine solchen Hierarchien.
2. HA erlaubt [async_update_entity_platform](https://github.com/home-assistant/core/blob/2026.10.0/homeassistant/helpers/entity_registry.py#L2194-L2229)
   nur für ungeladene Entitäten. Orbis übergibt die neue Plattform und
   Eintrags-ID. Die Registry-Zeile, die Entitäts-ID und die eindeutige
   Kennung bleiben bestehen. Die frühere Umstellung des Präfixes von
   `wuschel_` auf `prisma_` wird bei einer Übernahme nicht erneut ausgeführt.
3. Erst danach wechselt die Gerätezuordnung mit
   [async_update_device](https://github.com/home-assistant/core/blob/2026.10.0/homeassistant/helpers/device_registry.py#L3727-L3767).
   Die Reihenfolge schützt vor der [automatischen Entfernung noch am alten
   Eintrag hängender Entitäten](https://github.com/home-assistant/core/blob/2026.10.0/homeassistant/helpers/entity_registry.py#L1821-L1834).
   Während der Übertragung gibt es kein Warten auf andere Aufgaben. Bei
   einem Fehler werden die bereits verschobenen Zeilen zurückgegeben.
4. Der Optionsdialog deaktiviert Orbis vor der Rückgabe. Die Reihenfolge
   bleibt gleich. Die neue Knopfplattform gehört nur zu Orbis. Die
   Registry-Dateien und die Recorder-Datenbank werden nie von Hand bearbeitet.

## Nachrichten

Die HA-Dienste liegen ausschließlich unter `orbis`. Während der Übergangszeit
nimmt derselbe geprüfte WebSocket-Handler auch die bisherigen
`traber/…`-Nachrichten von Prisma an. Die Verbindung hat eine gemeinsame
Sitzung, Besitzerprüfung und Quittung. Das vermeidet einen zweiten Boten
bei unterschiedlichen App-Versionen.

Nach Aushandlung von `command_buttons_v1` und dem Befehlsabo liefert Prisma
optional `buttons` in `orbis/project_contracts`. Jede Beschreibung enthält
`key`, `name`, `available`, `contract_id`, `command` und `arguments`.
Die Kennung setzt sich aus Quelle und Funktion zusammen. Ohne Liste entstehen
keine neuen Knöpfe. Entfernte Quellen bleiben für bestehende Zuordnungen
nicht verfügbar. Eine veraltete Projektion oder ein getrenntes Befehlsabo
sperrt den Versand. Ein Druck nutzt einmal `orbis.send_command`, ohne
Warteschlange oder automatische Wiederholung.

## Nachweise

- [Registry- und Recorder-Tests](../tests/test_migration.py) prüfen eigene
  Namen, Geräte, deaktivierte Sensoren, Optionen, Konflikte und Rücknahme.
- [Vier getrennte Core-Prozesse](../tests/check_roundtrip.py) verwenden
  dieselbe temporäre Einrichtung und denselben Recorder. Traber 1.0.0rc1
  legt den Sensor an. Orbis übernimmt ihn und startet erneut. Traber übernimmt
  zurück. Am Ende müssen alle vier Werte unter derselben ID stehen.
- [Knopftests](../tests/test_buttons.py) nutzen den HA-Dienst `button.press`,
  echte WebSocket-Schemata und synthetische Quittungen.
- Die Schritte in HACS und die Belegung im Switch Manager bleiben Teil der
  späteren Live-Abnahme.
