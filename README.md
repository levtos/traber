# Orbis

Orbis verbindet [Prisma](https://github.com/Levtos/prisma) mit Home Assistant.
Du siehst die von Prisma freigegebenen Sensoren und kannst Befehle über Knöpfe
senden. Die Zuordnung zu deinen Tasten bleibt im Switch Manager. Orbis schaltet
keine Lampen und hat keine direkte Verbindung zu Kaleido.

## Von Traber zu Orbis wechseln

**Lass den Traber-Eintrag unter Einstellungen → Geräte & Dienste bestehen.**
Wenn du ihn löschst, kann Home Assistant auch die zugehörigen Entitäten entfernen.
Die Dateien in HACS und der Eintrag unter Geräte & Dienste sind zwei verschiedene Dinge.

### Vorher

- Warte auf die freigegebenen Versionen. Aktualisiere zuerst Prisma und Kaleido
  auf Versionen, die beide Namen verstehen. Prüfe, ob Traber damit noch funktioniert.
- Du brauchst Home Assistant ab 2026.10. Notiere dir die installierte Traber-Version
  und prüfe, ob du sie in HACS wieder auswählen kannst. Halte eine aktuelle
  Sicherung von Home Assistant bereit.
- Wähle einen Sensor zum Vergleichen aus. Merke dir seine Entitäts-ID, seinen
  Namen und den letzten Wert im Verlauf. Plane eine kurze Unterbrechung ein.
  Während des Wechsels werden Tastendrücke nicht nachgeholt.

### Wechseln

1. Öffne **Einstellungen → Geräte & Dienste → Traber**. Wähle am Eintrag
   **Deaktivieren**. Lass den Eintrag stehen.
2. Entferne **nur in HACS** den bisherigen Download über das Dreipunkt-Menü.
   Lade danach Orbis aus demselben Repository herunter. Falls es fehlt, füge
   `https://github.com/Levtos/traber` unter **Benutzerdefinierte Repositories**
   als **Integration** hinzu. [So entfernst oder wählst du einen Download in HACS](https://www.hacs.xyz/docs/use/repositories/dashboard/#removing-a-repository).
3. Starte Home Assistant nach dem erfolgreichen Download neu. Wähle unter
   **Einstellungen → Geräte & Dienste → Integration hinzufügen** die Integration
   **Orbis**. Bestätige die Übernahme. Falls du schon einmal zurückgewechselt
   bist, aktiviere stattdessen den vorhandenen Orbis-Eintrag.
4. Warte, bis Prisma die Verbindung meldet. Vergleiche den Sensor mit deinen
   Notizen. Der bisherige Verlauf und eigene Namen sollen erhalten sein. Prüfe,
   dass nur Orbis aktiv ist und kein zweiter Sensor entstanden ist.
5. Ändere bestehende direkte Aufrufe von `traber.send_command` und
   `traber.register_context` auf `orbis.send_command` und
   `orbis.register_context`. Die Felder bleiben gleich. Kaleido wählt den
   passenden Dienst selbst.

**Falls die Übernahme stoppt**, lass beide Einträge bestehen. Prüfe, ob Traber
deaktiviert ist und der alte Download entfernt wurde. Starte Home Assistant neu.
Lade den vorhandenen Orbis-Eintrag erneut. Bei einem Konflikt um eine Entität
lösche nichts. Prüfe zunächst, wem der Eintrag gehört. Aktiviere Traber erst
wieder nach einer erfolgreichen Rückgabe oder nach Wiederherstellung der Sicherung.

## Knöpfe im Switch Manager

1. Wähle im Switch Manager die Taste und die gewünschte Geste.
2. Wähle als Aktion **Knopf drücken** (`button.press`). Suche nach dem Namen
   der Quelle aus Prisma und wähle **Licht an**, **Licht aus** oder **Arbeitslicht**.
3. Speichere die Zuordnung dort. Lege sie weder in Orbis noch in Prisma ein
   zweites Mal an. Mit jedem Druck sendet Orbis einen neuen Befehl.

Eine ältere Prisma-Version liefert noch keine Knöpfe. Auch ohne aktive
Tasterquelle erscheint keiner. Ist eine Funktion an einer Quelle nicht
freigegeben oder fehlt die Verbindung, ist der Knopf nicht verfügbar.
Für das Arbeitslicht gelten dieselben Regeln wie beim langen Druck auf „An“.
Ein Druck, der nur weckt, schaltet kein Arbeitslicht ein.

## Zurück zu Traber

1. Lass Orbis zunächst installiert und den Traber-Eintrag deaktiviert.
   Öffne **Einstellungen → Geräte & Dienste → Orbis → Konfigurieren**.
2. Bestätige **Zurück zu Traber**. Orbis deaktiviert sich und gibt Geräte
   und Sensoren an den bisherigen Eintrag zurück. Warte auf die Meldung,
   dass die Rückgabe abgeschlossen ist. Die neuen Knöpfe bleiben bei Orbis
   und sind deaktiviert.
3. Nur nach erfolgreicher Rückgabe entfernst du den Orbis-Download in HACS
   und lädst dort die vorherige Traber-Version. Starte Home Assistant neu.
4. Aktiviere den vorhandenen Traber-Eintrag. Lass Orbis deaktiviert. Stelle
   direkte Aufrufe wieder auf `traber.send_command` und `traber.register_context`
   um. Verwende im Switch Manager wieder die früheren Aktionen.
5. Vergleiche Namen, IDs und Verlauf. Fehlt die Bestätigung aus Schritt 2,
   lass Traber aus. Prüfe die Meldung und aktiviere Orbis bei Bedarf erneut,
   solange nur dessen Dateien installiert sind.

## Neu einrichten

Wenn du noch keinen Traber-Eintrag hast, lade Orbis über HACS aus
[Levtos/traber](https://github.com/Levtos/traber) als Integration herunter.
Starte Home Assistant neu und füge **Orbis** unter **Geräte & Dienste** hinzu.
Die Rückgabe ist nur mit einer übernommenen Traber-Einrichtung möglich.

## Entwicklung

Die [HA-Schnittstelle v1](https://github.com/Levtos/prisma/blob/main/docs/ha-interface.md)
bleibt für Sensoren stabil. Die [Entscheidungsnotiz](docs/umzug.md) erklärt
den Wechsel und die zusätzlichen Nachrichten. Für lokale Tests nutze die
Prisma-Revision, den Traber-Stand, die Testumgebung und die Aufrufe aus
[Orbis CI](.github/workflows/ci.yml). Die Testkopie von Prisma und das
HA-Testverzeichnis müssen getrennt von einer laufenden Installation bleiben.
Bei einer Erweiterung zuerst den Empfänger bereitstellen, beide PRs verlinken
und beide Aktualisierungsreihenfolgen prüfen. Nach der Freigabe den Versionsverweis
in der jeweils anderen CI aktualisieren.
