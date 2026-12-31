# Changelog

## 1.0.0rc2

Erst die Anleitung lesen. Dieses Update ersetzt Traber durch Orbis. Bis Orbis eingerichtet ist, fehlen die Prisma-Geräte in Home Assistant.

### So wechselst du

1. Du brauchst Home Assistant ab 2026.10 und passende Versionen von Prisma und Kaleido. Halte eine aktuelle Sicherung bereit. Merke dir an einem Sensor den Namen, die Entitäts-ID und einen Wert im Verlauf.
2. Deaktiviere Traber unter **Einstellungen → Geräte & Dienste**. Lass seinen Eintrag stehen. Entferne nur den Traber-Download in HACS.
3. Zeige in HACS die Vorabversionen an und lade Orbis 1.0.0rc2 aus **Levtos/traber**. Starte Home Assistant neu. Füge Orbis unter **Geräte & Dienste** hinzu und bestätige die Übernahme. Gibt es schon einen Orbis-Eintrag, aktiviere ihn.
4. Warte auf die Verbindung mit Prisma. Vergleiche Namen, IDs und Verlauf. Stelle direkte Traber-Dienstaufrufe und die Belegung im Switch Manager auf Orbis um.

### So gehst du zurück

1. Lass Orbis installiert und Traber deaktiviert. Wähle bei Orbis **Konfigurieren → Zurück zu Traber**. Warte auf die Bestätigung der Rückgabe.
2. Entferne nach der Bestätigung den Orbis-Download in HACS und lade dort die vorige Traber-Version. Starte Home Assistant neu. Aktiviere den vorhandenen Traber-Eintrag und lass Orbis aus.
3. Stelle die früheren Dienstaufrufe und Tasten wieder her. Prüfe Namen, IDs und Verlauf. Fehlt die Bestätigung der Rückgabe, lass Traber aus. Lass beide Einträge stehen.

### Was sich ändert

- Traber heißt jetzt Orbis. Die Dienste heißen `orbis.send_command` und `orbis.register_context`.
- Orbis übernimmt deine Geräte und Sensoren mit ihren bisherigen Namen, IDs und Verläufen. Lass den alten Eintrag deaktiviert stehen. So kannst du zurückwechseln.
- Pro Tasterquelle gibt es die Knöpfe „Licht an“, „Licht aus“ und „Arbeitslicht“. Die Belegung wählst du im Switch Manager.
- Orbis hat ein neues Logo: ein Haus mit Antenne, das bunte Signale sendet.
- Die ausführliche Anleitung steht im [README](https://github.com/levtos/traber#readme).

## 1.0.0rc1

- Bezugsquelle jetzt Levtos/traber. Wechsle das Repository in HACS wie im README beschrieben.
- Dieser Release übernimmt den Integrationscode von Traber 1.0.0rc1 aus Prisma. Die bestehende Einrichtung in Home Assistant bleibt beim HACS-Wechsel erhalten.
