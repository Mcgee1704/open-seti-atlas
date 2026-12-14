# 3I/ATLAS · Green Bank am 18. Dezember 2025, ausgewertet am 14. Dezember 2026

**Alle 14 fehlenden S-Messungen sind jetzt ausgewertet.** Damit liegen für alle 45 Frequenzen drei Ziel- und drei Referenzmessungen vor (270 von 270). Bei keinem der vier ergänzten Kandidaten überschritt die an die frühere L-Spur angepasste Suche die bisherige S-Schwelle 15,815. Die höchsten Werte der neuen Messungen lagen bei 3,08 im Ziel und 3,03 in einer Referenz. Das schränkt Wiederholungen bei derselben Empfangsfrequenz ein. Eine zeitweilige oder inzwischen verschobene Quelle bleibt möglich.

| Ende der Kandidaten-ID | Neue Zielscans | Neue Referenzscans | Neu | Gesamt |
|---|---|---|---:|---:|
| ch27679 | 0031 | 0034 | 2 | 6/6 |
| ch28162 | 0031 | 0034 | 2 | 6/6 |
| ch30783 | 0029, 0031, 0033 | 0030, 0034 | 5 | 6/6 |
| ch31234 | 0029, 0031, 0033 | 0030, 0034 | 5 | 6/6 |

[Einzelmessungen und vollständige IDs](s-check.csv) · [Quellen, Prüfsummen und freie Suchwerte](s-samples.json) · [Bisheriger Stand](../2026-12-13/inventory.json)

## Vorab festgelegte C-Band-Suche in blc26

In den 512 Fenstern der 16 festgelegten Blöcke lagen 139 von 1.536 Zielwerten und 121 von 1.536 Referenzwerten über 5,359. Jede Richtung enthält nur drei Scans, benachbarte Fenster können gemeinsame Störer enthalten. Keine der 139 Zielspuren erreichte bei gleicher Drift und Dauer in einer weiteren abgedeckten Zielmessung erneut die Schwelle. Wir prüften sowohl die feste Ereignisfrequenz als auch eine fortgesetzte lineare Drift. Ein Fall zeigte eine auffällige dauerhafte Linie in mindestens zwei Referenzen. [Alle Maxima](events.csv) · [Wiederholungsversuche einschließlich Abdeckung](recurrence.csv) · [Rangfolge](leads.csv) · [Linienkontrolle](median-lines.csv)

![Neue und frühere S-Messungen sowie Ziel- und Referenzmaxima in den ersten 16 C-Blöcken](comparison.png)

Die stärkste Zielspur im ersten Abschnitt liegt bei **7.261,174830 MHz** in Scan 0045. Die Anpassung ergibt +1,00 Hz/s über 73,01 Sekunden. Der Suchwert von 6,284 fiel in den beiden weiteren Zielmessungen bei gleicher Empfangsfrequenz auf höchstens 2,273. Die stärkste Referenz im gesamten Suchabschnitt erreichte an einer anderen Frequenz 6,300. Der stärkste Wiederholungskontrast der realen Zielzuordnung lag auf Rang 8 von 20 möglichen Zuordnungen und 6 von 8 paarweisen Vertauschungen. Das spricht für eine geringe Priorität des Einzelereignisses. [Auswahl](selection.json) · [Vertauschungen](labels.json) · [Messwerte je Zuordnung](anchor-scores.csv)

![Sechs Spektren am selben Frequenzanker mit dem angepassten Verlauf in 0045](waterfall.png)

[Spektraldaten der Grafik](profile.json) · [Vorab festgelegte Regeln](protocol.md) · [Methoden, Ablaufgrafik und Reproduktion](METHODS.md) · [Archivnachweise](samples.json)

## Gegenprobe mit einem zweiten Teleskop

Das Allen Telescope Array erfasste am 8. Juli 2025 dieselbe Empfangsfrequenz in 41 Messungen mit zwei gleichzeitigen Blickrichtungen. Bei 7.261,174830 MHz und der in Green Bank angepassten Drift erreichte die Zielrichtung nach Abzug positiver Referenzwerte Rang **52 von 81** gegenüber benachbarten Frequenzen. In 2 von 41 Einzelmessungen lag sie unter den besten vier. Bei vertauschten Richtungen ergab sich insgesamt Rang 78. Eine unabhängige Bestätigung fehlt. Die Beobachtungen liegen Monate auseinander. Wir haben hier eine feste Empfangsfrequenz geprüft, die Bewegung einer möglichen Quelle kann die erwartete Frequenz verschieben.

[41 Messpaare](ata-scans.csv) · [Vergleichswerte](ata-events.csv) · [Ergebnis](ata-summary.json) · [Originaldateien und Prüfsummen](ata-samples.json)
