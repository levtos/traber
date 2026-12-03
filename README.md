# Traber

Traber verbindet die [Prisma-App](https://github.com/Levtos/prisma) mit Home Assistant.

## Über HACS installieren

1. Öffne HACS und im Dreipunkt-Menü **Benutzerdefinierte Repositories**.
2. Füge `https://github.com/Levtos/traber` mit der Kategorie **Integration** hinzu.
3. Öffne **Traber** in HACS, lade die gewünschte Version herunter und starte Home Assistant neu.
4. Bei einer Neuinstallation füge Traber unter **Einstellungen → Geräte & Dienste** hinzu.

### Von der bisherigen Bezugsquelle wechseln

1. Entferne den bisherigen Traber-Download für `Levtos/wuschel` bzw. `Levtos/prisma` in **HACS**. Entferne bei Bedarf auch das alte benutzerdefinierte Repository aus der HACS-Liste.
2. Füge `Levtos/traber` als benutzerdefiniertes Repository der Kategorie **Integration** hinzu und lade **Traber 1.0.0rc1** herunter.
3. Starte Home Assistant erst nach erfolgreichem Download neu und prüfe den vorhandenen Traber-Eintrag unter **Einstellungen → Geräte & Dienste**.

Lass den Integrations-Eintrag unter **Geräte & Dienste** bestehen. Beim Entfernen des HACS-Downloads löscht HACS die Integrationsdateien und seine eigenen Repository-Daten. Der Home-Assistant-Config-Entry und die Entitäten bleiben erhalten. [HACS-Dokumentation](https://hacs.xyz/docs/use/repositories/dashboard/#removing-a-repository)

## HA-Schnittstelle v1 entwickeln

Die [Schnittstellenbeschreibung](https://github.com/Levtos/prisma/blob/main/docs/ha-interface.md) liegt bei Prisma.
Traber testet seinen aktuellen Code mit der in [Traber CI](.github/workflows/ci.yml) gepinnten Prisma-Revision. Prisma prüft seinerseits den veröffentlichten Traber-Tag mit den gemeinsamen Kerneltests.

Bei einer kompatiblen Schnittstellenänderung zuerst die empfangende Seite so erweitern, dass beide Stände zusammenarbeiten. Beide PRs verlinken, die zwei Update-Reihenfolgen mit den Vertrags- und Aushandlungstests abdecken und nach dem Merge bzw. Release die Gegenseite auf die neue Prisma-Revision oder den neuen Traber-Tag pinnen. Eine inkompatible Änderung braucht eine neue Schnittstellenversion und eine eigene Entscheidung.

Für lokale Kerneltests dieselbe gepinnte Prisma-Revision auschecken, die Traber-Komponente und die Tests wie im Job `tests` in den separaten Test-Checkout kopieren und dort den angegebenen Pytest-Befehl ausführen.
Traber – Home-Assistant-Integration für Prisma
