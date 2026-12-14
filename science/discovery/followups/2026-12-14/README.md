# 3I/ATLAS · Kurze Driftspuren am 14. Dezember 2026

**Zwei Messungen bei 7.255,237403 MHz verdienen eine weitere Gegenprobe.** In den Green-Bank-Zielscans 0047 und 0049 vom 18. Dezember 2025 liegen zwei kurze, abwärts driftende Spuren im selben Frequenzkanal. Ihre Herkunft ist offen. Weder ein außerirdischer Ursprung noch eine Nachricht sind belegt. Alle 14 ausstehenden S-Band-Messungen sind abgeschlossen.

| Zielscan | Dauer | Drift | Suchwert | Gegenprobe mit der jeweils anderen Schablone |
|---|---:|---:|---:|---:|
| 0047 | 36,51 s | −0,75 Hz/s | 5,437 | 5,164 |
| 0049 | 48,68 s | −0,70 Hz/s | 5,442 | 4,281 |

Beide Werte überschritten bei freier Anpassung knapp die Schwelle 5,359. Hält man Dauer und Drift der einen Spur fest, bleibt die jeweils andere unter der Schwelle. Alle 14 beteiligten Zeitintervalle tragen positiv zum jeweiligen Suchwert bei. Die rechnerische Differenz der Mittenfrequenzen von 0,017 Hz ist kleiner als die Kanalbreite von 2,794 Hz. Wir können daraus keine Genauigkeit im Hundertstel-Hertz-Bereich ableiten. [Ziel- und Referenzmessungen](next/leads.csv) · [Einzelbeiträge](next/pair-support.csv) · [Spektren](next/pair-profile.json)

![Die beiden kurzen Spuren und die gleich ausgewerteten Referenzrichtungen](next/pair.png)

### Wie belastbar ist die Übereinstimmung?

- **Vergleich mit Zufallstreffern.** Unter 458 Paaren von Überschreitungen im selben Fenster erfüllte nur dieses Paar die nachträglich gewählte Bedingung von höchstens einem Frequenzkanal und 0,10 Hz/s Driftunterschied. Bei 20.000 zufälligen zyklischen Verschiebungen der Fenster fand sich in 593 Fällen ein entsprechendes Zielpaar. Pro Paar existieren nur 32 relative Verschiebungen. Bei 4 von 20 möglichen Zuordnungen ganzer Scans lagen beide Treffer im Ziel. Diese Vergleiche liefern keine kalibrierte Entdeckungswahrscheinlichkeit. [Alle Paare](pairs.csv) · [Zuordnungen](pairs.json) · [Verschiebungen](rotations.json)
- **Bewegung von 3I/ATLAS.** Für eine Quelle mit konstanter Sendefrequenz auf der Bahn des Objekts ergibt die Näherung aus JPL Horizons in den 742 Sekunden zwischen den Ereignissen eine Abnahme um etwa 671 Hz. Die gemessenen Mitten liegen fast gleich. Am vorhergesagten Ort in Scan 0049 erreichten die beiden getesteten Dauern höchstens 2,616. Das spricht gegen genau dieses Quellenmodell. [Rechnung und JPL-Abfrage](next/pair-doppler.json) · [Sechs Vorhersagetests für beide Dauern](next/pair-prediction.csv)
- **Instrument und Referenzen.** Keiner der 40 anderen gleichzeitig geprüften Blöcke erreichte an der gleichen digitalen Position mit diesen Schablonen den Schwellenwert. Die Referenzen zeigen an der Ereignisfrequenz keine durchgehend dominante Linie. Kurzzeitige Funkstörungen bleiben möglich. [Empfängervergleich](next/pair-recorder.csv) · [Zeitmediane](next/median-lines.csv)
- **Zweites Teleskop.** Am Allen Telescope Array erreichte die Frequenz bei fest vorgegebener Drift von −0,70 Hz/s am 8. Juli 2025 Rang 3 von 81. Entfernt man das stärkste der 41 Messpaare, fällt sie auf Rang 48. Bei freier Wahl aus 81 Driften für jede Vergleichsfrequenz ergibt sich Rang 38. Diese Messungen liefern keine unabhängige Bestätigung. [Messpaare](next/pair/ata-scans.csv) · [Robustheit](next/pair/robustness.json) · [Driftvergleich](next/pair/all-slopes.json) · [Quellnachweise](next/pair/ata-samples.json)

**Nächster Test.** Die beiden Schablonen vor einer unabhängigen Beobachtung festlegen, Ziel und Vergleichsfeld gleichzeitig prüfen und lokale Funkstörungen abgleichen. Der Einzelwert bei 7.184,875657 MHz mit Drift null und die mögliche Hintergrundlinie bei 7.313,695703 MHz folgen mit geringerer Priorität. [Maschinenlesbare Interpretation und IDs](interpretation.json)

## Suchabdeckung und neuer Kurzfilter

4.384 getrennte Frequenzfenster mit je 1.024 Startpositionen ergeben 4.489.216 Frequenzpositionen pro Scan. Über drei Zielscans und drei Referenzen lagen 1.096 von 13.152 Zielwerten und 1.067 von 13.152 Referenzwerten über der Schwelle. Kein Zielereignis wiederholte sich über der Schwelle mit unveränderter Dauer und Drift in den abgedeckten Tests. Bei 51 Ereignissen verließ mindestens eine fortgesetzte Drift das gespeicherte Zielfenster. Die Daten umfassen Ausschnitte zwischen rund 7,13 und 7,31 GHz. [Inventar und nächste Frequenzen](inventory.json)

| Abschnitt | Fenster | Ziel über Schwelle | Referenz über Schwelle | Messwerte |
|---|---:|---:|---:|---|
| Erste 16 Blöcke | 512 | 139 | 121 | [CSV](events.csv) |
| Weitere 48 Blöcke | 1.536 | 372 | 376 | [CSV](extension/events.csv) |
| Zweiter Abschnitt, erste 41 Blöcke | 1.312 | 338 | 317 | [CSV](next/events.csv) |
| Zweiter Abschnitt, weitere 23 Blöcke | 736 | 171 | 181 | [CSV](next/remainder/events.csv) |
| Dritter Abschnitt, neun vollständige Blöcke | 288 | 76 | 72 | [CSV](third/events.csv) |

**Nachtrag nach Abschluss des Paarvergleichs.** Die teilweise geladenen Blöcke 9, 10 und 11 ließen sich durch erneute Archivabrufe vervollständigen. Sie liefern weitere 96 Fenster mit 25 Ziel- und 24 Referenzüberschreitungen in jeweils 288 Messungen. Bei der Prüfung mit unveränderter Drift und Dauer ergaben sich 0 Wiederholungen über der Schwelle im Ziel. Damit umfasst der Lauf insgesamt **4.480 Fenster** mit 1.121 Ziel- und 1.091 Referenzüberschreitungen in jeweils 13.440 Messungen. Bei 54 Zielereignissen fehlt mindestens eine vollständige Driftvorhersage. Die oben beschriebenen Paarvergleiche und Verschiebungen beziehen sich auf die ersten 4.384 Fenster. Die nächste Suche beginnt im dritten Abschnitt bei Block 12. [Nachtrag](third/remainder/events.csv) · [Gegenproben](third/remainder/recurrence.csv) · [Vorheriger Stand je Scan](third/coverage.json)

Der zusätzliche Filter prüft Signale von einer bis drei Integrationen. In 320 weiteren Fenstern fand er bei der höheren simulierten Stärke 302 von 320 künstlichen Sechs-Sekunden-Signalen, das bisherige Verfahren 152. Der Vorteil lag bei 46,9 Prozentpunkten, mit einem Intervall von 41,6 bis 51,9 Punkten beim erneuten Ziehen ganzer Blöcke. Gleichzeitig stiegen die Überschreitungen in den Referenzdaten von 36 auf 38 von 640. Die Tests beruhen auf derselben Beobachtungsnacht. Für eine einzige Integration lässt sich die Driftrichtung nicht bestimmen. Der Filter eignet sich als Ergänzung. [Erster Versuch](short-summary.json) · [Weitere Frequenzen](next/short-summary.json) · [Unsicherheit](next/uncertainty.json) · [Testsignale](next/short-injections.csv)

![Simultane Strahlen am Allen Telescope Array und Wiederfindung künstlicher Signale](validation.png)

Der zusätzliche Test von 2,05 bis 4 Hz/s in beiden Richtungen ergab bei 296 Zielüberschreitungen keine abgedeckte Wiederholung über der angepassten Schwelle. Er nutzt dieselben ersten 2.048 Fenster. [Erste Teilmenge](fast-recurrence.csv) · [Weitere Blöcke](extension/fast-recurrence.csv)

Jacobson-Bell und Mitarbeitende stuften die neun nach räumlicher Filterung verbleibenden Ereignisse ihrer Green-Bank-Suche als Funkstörungen ein. Unsere kürzeren Zeitfenster und anderen Schwellen liefern eine eigene Auswahl. Das hier beobachtete Paar gibt keinen Anlass, das veröffentlichte Fazit zu ändern. Die Beobachtungen stammen aus Breakthrough Listen. Die historische SETI@home-Schnittstelle meldete am 14. Dezember „Nebula is offline“. [Originalarbeit](https://seti.berkeley.edu/atlas/Breakthrough_Listen_Observations_of_3I_Atlas_with_the_GBT.pdf) · [SETI@home](https://setiathome.berkeley.edu/nebula/) · [Methoden und Reproduktion](METHODS.md)

## S-Band im Einzelnen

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

## Alle Gegenproben am Allen Telescope Array

Je Zeile wurde der stärkste Kontrast gegen 80 benachbarte Positionen mit denselben Suchparametern verglichen. Ein kleiner Rang ist auffälliger. Die Gegenproben verwenden mehrfach dieselben Messzeiten am 8. Juli 2025. Diese Zeilen zählen deshalb keine unabhängigen Beobachtungstage.

| Empfangsfrequenz (MHz) | Messpaare | Zielrang | Rang bei vertauschten Strahlen | Unter den besten vier | Messwerte |
|---|---:|---:|---:|---:|---|
| 7.255,237403 | 41 | 3 | 73 | 4 | [Paar](next/pair/ata-scans.csv) |
| 7.261,174830 | 41 | 52 | 78 | 2 | [Erster Abschnitt](ata-scans.csv) |
| 7.149,887667 | 6 | 73 | 73 | 0 | [Erweiterung](extension/ata-scans.csv) |
| 7.264,004226 | 41 | 55 | 69 | 2 | [Zweiter Abschnitt](next/ata-scans.csv) |
| 7.184,875657 | 41 | 70 | 38 | 0 | [Rest des zweiten Abschnitts](next/remainder/ata-scans.csv) |
| 7.313,695703 | 41 | 27 | 25 | 3 | [Dritter Abschnitt](third/ata-scans.csv) |
| 7.287,403095 | 6 | 46 | 20 | 0 | [Nachtrag](third/remainder/ata-scans.csv) |
