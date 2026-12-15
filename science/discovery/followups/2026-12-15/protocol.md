# Prüfplan vom 15. Dezember 2026

Vor Sichtung der neuen Green-Bank-Ergebnisse festgelegt. Die Nachprüfung der ATA-Daten vom 8. Juli ist explorativ, diese Daten waren bereits bekannt.

1. Das [Inventar](../2026-12-14/inventory.json) bestimmt die Reihenfolge. Das dritte Teilstück in blc26 hat noch 52 offene Blöcke mit je 32 Fenstern. Nur vollständige Folgen aus drei Ziel- und drei Referenzscans zählen. Danach bei Offset 100352 mit weiteren 32 Fenstern pro Block beginnen.
2. Unveränderte Formfilter aus dem 13. Dezember, Schwelle 5,359151704977687, Drift −2 bis +2 Hz/s in 0,05er Schritten, Dauer 2/3/4/6/8/12/16 Integrationen. Identische Analyse der Referenzen. Prüfe Wiederholung mit fixierter Dauer und Steigung sowie unabhängig angepasste Paare innerhalb eines Kanals und 0,10 Hz/s. Letztere Regel entstand am Vortag, heute auf neue Fenster anwenden. Medianlinien und alle 20 Zuordnungen der drei Zielscans kontrollieren. Für den ersten geeigneten Eintrag der Rangliste beide ATA-Strahlen am 8. Juli prüfen, soweit verfügbar.
3. Methodenvergleich für sechs Sekunden kurze Ereignisse. Eine einzelne Integration erlaubt keine Bestimmung des Driftvorzeichens. Vergleiche den Kurzfilter vom Vortag mit der größten normierten Summe über 1–5 benachbarte Kanäle in einer Zeile, mit linearer Leistung statt Logarithmus und Abzug des zeitlichen Medians. Blöcke 12–27, je 32 Fenster. Schwelle getrennt als 26. höchster Wert aus 512 Fenstern von Scan 0046. Kontrollüberschreitungen in 0048 und 0050. In 0050 auf identischen Hintergründen synthetische Profile der Stärke 8 und 16 (integriert, in robusten Streuungen pro Kanal) mit identischen Zufallszahlen injizieren. Erfolg bei Überschreitung und höchstens zwei Kanälen Fehler, zeitliches Verhältnis von Schnitt zu Vereinigung mindestens 0,5. Kontrollen können reale Störungen enthalten. Weder Kontrollraten noch Trefferquoten sind Entdeckungswahrscheinlichkeiten.

## Zusatz nach dem Benchmark, vor Auswertung mit dem neuen Filter

Den Einzelfilter mit seiner unveränderten Schwelle nur auf Blöcke 28–63 des dritten Abschnitts anwenden. Je Fenster das Maximum jedes Scans vergleichen, bei Überschreitung in zwei Scans mit höchstens zwei Kanälen Abstand beide IDs speichern. Das ist eine ergänzende Suche, die Spurensuche bleibt unverändert. Dieses Kriterium erfasst keine schwächeren Zweitmaxima.

## Vierter Abschnitt

Für den vierten Abschnitt wegen der verbleibenden Abrufzeit zunächst jeden achten der 41 chronologisch sortierten ATA-Scans für die Gegenprobe vorsehen. Falls der Abruf abbricht, nur vollständige Messpaare verwenden und fehlende Strahlen ausweisen. Keine Auswahl nach dem Messwert.
