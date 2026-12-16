# Kurze Driftspuren in blc26 · 16. Dezember 2026

[Messwerte](events.csv) · [Kandidaten](leads.csv) · [KI-Auswertung](interpretation.json) · [Methode und Reproduktion](METHODS.md) · [Prüfsummen](SHA256SUMS) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Driftspuren-2026-12-16)

**Eine kurze Driftspur bei 7.164,236009 MHz bleibt offen.** Sie tritt im Zielscan 0045 auf. In den beiden weiteren Zielmessungen und in allen drei Referenzen bleibt die Gegenprobe unter der Schwelle. Wir finden keine unabhängige Bestätigung für eine außerirdische Quelle.

## Was aus dem Überschuss vom Vortag wurde

Wir haben den vierten Abschnitt im Green-Bank-Datenstrom blc26 für 3I/ATLAS abgeschlossen. Die Blöcke 13 bis 63 ergänzen 1.632 Fenster in allen sechs Scans vom 18. Dezember 2025, also 9.792 Einzelwerte. Die neuen Fenstermitten liegen zwischen 7.129,025459 und 7.275,598526 MHz. Die tatsächlich untersuchte Breite der inneren Kanäle beträgt zusammen 4,669 MHz mit Lücken. Insgesamt sind jetzt 8.192 Fenster geprüft. [Abdeckung](coverage.json) · [Positionen und Datenprüfsummen](samples.json) · [Nächster Suchabschnitt](inventory.json)

| Blöcke | Ziel über Schwelle | Referenz über Schwelle | Differenz in Prozentpunkten |
|---|---:|---:|---:|
| 0–12 vom 15. Dezember | 128/1.248 | 92/1.248 | +2,88 |
| 13–63 neu | 433/4.896 | 443/4.896 | −0,20 |

**Der Überschuss hat sich nicht wiederholt.** Das 95-%-Intervall aus der Wiederholungsstichprobe ganzer Blöcke reicht von −1,35 bis +0,96 Prozentpunkten. Die drei zeitlich benachbarten Scanpaare tragen −39, +37 und −8 bei. Sechs von acht paarweisen und 14 von 20 freien Zuordnungen der Scans ergeben mindestens ebenso viele Zieltreffer. Auch bei Ausschluss der driftfreien Maxima bleiben 416 Ziel- gegenüber 428 Referenztreffern. Die Messzeiten sind dieselben wie im ersten Teil. Eine über viele Tage gleichbleibende Rate lässt sich daraus nicht ableiten.

![Anteil der Überschreitungen in jedem der sechs Scans](comparison.png)

[Prüfplan](protocol.md) · [Blockwerte](counts.csv) · [Vergleich](comparison.json) · [Aufteilung nach Dauer und Drift](strata.csv) · [Auslassprobe](leave-pair-out.json)

## Welche Spur wir weiterverfolgen

**GBT-61027-blc26-0045-C26-b51-f112640** beginnt rund 79 Sekunden nach Scanbeginn. Bei +0,10 Hz/s verschiebt sich die Frequenz über 73,01 Sekunden um etwa 7,3 Hz, also knapp drei Kanäle. Der Suchwert erreicht 6,692 bei einer Schwelle von 5,359. Alle zwölf Zeitzeilen tragen positiv bei. Ohne die stärkste Zeile bleibt ein Wert von 6,120. Dieser Test prüft Robustheit, seine eigene Fehlalarmrate ist unbekannt. Von 433 Ziel- und 443 Referenzüberschreitungen bleiben nach diesem Eingriff auf jeder Seite neun über der ursprünglichen Schwelle.

| Gegenprobe für dieselbe Form | Stärkster weiterer Zielwert | Stärkster Referenzwert |
|---|---:|---:|
| Feste Mittenfrequenz | 2,547 | 2,697 |
| Drift bis zum nächsten Scan fortgesetzt | 2,288 | 2,109 |

An der gleichen relativen Kanalposition der 50 anderen Blöcke blieben alle 300 Tests unter der Schwelle. Das spricht gegen eine regelmäßig wiederholte Kopie im Empfänger. Einzelne Störungen oder Rauschen bleiben möglich. Der stärkste Wiederholungskontrast im gesamten neuen Abschnitt erreicht nur Rang 4 von 8 paarweisen und 8 von 20 freien Scanzuordnungen.

![Zeit und Frequenz in allen sechs Scans, markierter Bereich in 0045](waterfall.png)

Die erste Gegenprobe mit sechs zeitgleichen Strahlpaaren des Allen Telescope Array ergibt Rang 50 von 81, bei Strahltausch Rang 45. In keinem Paar liegt der Zielwert unter den vier stärksten Positionen. Deshalb bleibt die Spur eine offene Einzelbeobachtung. Nach der älteren Doppelspur bei 7.255,237403 MHz hat die getrennte Prüfung der übrigen 35 ATA-Paare Priorität. [Einzelmessungen](ata-scans.csv) · [Rangvergleich](ata-summary.json) · [Quellnachweise](ata-samples.json)

[Spurparameter](selection.json) · [Zeitbeiträge](profile.csv) · [Bildwerte](pixels.csv) · [Alle Überschreitungen](contributions.csv) · [Wiederholungen](recurrence.csv) · [Blockvergleich](instrument.csv) · [Scanzuordnungen](labels.json)

## Zwei auffällige Linien in allen Richtungen

Die einzigen Wiederholungen mit festgehaltener Form im Ziel liegen in **C26-b20-f132096**. Bei 7.255,002641 und 7.255,003257 MHz beträgt die angepasste Drift jeweils 0 Hz/s. Beide Positionen erreichen in allen sechs Scans Rang 1 unter jeweils 81 lokalen Vergleichspositionen im Medianspektrum. Das spricht stark für eine gemeinsame Störung. Die Quellenart bleibt offen. Die rund 234 kHz entfernte ältere Spur bei 7.255,237403 MHz ist davon getrennt zu beurteilen.

![Vergleich der Driftspur und der beiden stationären Linien](lines.png)

Sieben von 201 Paaren überschreitender Maxima im selben Fenster erfüllen beide Toleranzen. Alle sieben gehören zu diesen stationären Linien. Über sämtliche 8.192 Fenster gab es je Hypothese 2.689.338 Paarvergleiche mit mindestens einem neuen Ereignis. Die beiden Rechenwege liefern dieselben sieben neuen Paare, da die erste Drift jeweils null ist. Kein neues Paar verbindet unterschiedliche Fenster. Die Nachbarfenster vervollständigten alle 107 am Rand gekürzten Driftprüfungen, davon 44 im Ziel und 63 in der Referenz. Keine ergab eine weitere Überschreitung.

[Medianlinien](median-lines.csv) · [Paarmessungen](pairs.csv) · [Vergleich über alle Fenster](global-pairs.json) · [Randprüfungen](adjacent.csv)

## Was der Einzelfilter besser erkennt

Bei künstlichen Signalen von 6,08 Sekunden Dauer fand der Einzelfilter bei Stärke 8 **56 von 416** Impulsen wieder, der Kurzfilter 18. Der Gewinn beträgt 9,13 Prozentpunkte mit einem 95-%-Intervall von 6,49 bis 12,26 Punkten über 13 Blöcke. Bei Stärke 16 waren es 407 gegenüber 403. In unveränderten Referenzmessungen überschritten 41 von 1.248 statt 71 von 1.248 die jeweilige Schwelle. Diese Kontrollrate umfasst mögliche reale Funkstörungen. Für schwache Impulse bleibt die Empfindlichkeit mit etwa 13,5 % gering. Eine einzelne Zeitzeile lässt keine zuverlässige Driftrichtung erkennen.

![Wiederfindung und Kontrollen beider Methoden](benchmark.png)

[Testmessungen](benchmark.csv) · [Schwellen](benchmark.json) · [Gepaarter Vergleich](paired.json) · [Einzelimpulse](pulses.csv)

In den unveränderten Daten überschritten 186 Ziel- und 197 Referenzmaxima die Einzelfilterschwelle. Alle sieben Scanpaare mit Maxima innerhalb von zwei Kanälen im selben Fenster liegen in C26-b20-f132096, dem bereits auffälligen Fenster mit den stationären Linien. [Impulsvergleich](pulses.json)

## Welche früheren Kandidaten bleiben interessant?

**7.255,237403 MHz** bleibt wegen zweier kurzer Spuren in 0047 und 0049 die erste Wahl für eine Beobachtung an einem anderen Tag. Die beiden Ereignisse passen bei freier Wahl von Dauer und Drift zusammen. Mit festgehaltener Form bleiben die Gegenproben unter der Schwelle. Auch der ATA-Vergleich hängt von einem einzelnen Messpaar ab. Für einen mit 3I/ATLAS mitbewegten Sender mit konstanter Sendefrequenz wäre eine andere Frequenzänderung zu erwarten. [Bewegungsmodell und Messungen](../2026-12-14/README.md) · [Vergleich beider Strahlen](../2026-12-15/README.md)

**7.290,216431 MHz** bleibt als schwächere Prüfspur im Archiv. Wir haben die sechs Pilotpaare ausgeschlossen und die übrigen 35 Paare mit der vorgegebenen Drift von +0,70 Hz/s geprüft. Der stärkste Zielkontrast erreicht Rang 16 unter 81 Frequenzen, bei Strahltausch Rang 44. Ohne das stärkste Paar fällt der Zielrang auf 43. Bei freier Drift liegen die Mediane beider Strahlrichtungen weit oben (Rang 2 und 3). Das Merkmal trennt die Richtungen schlecht. Die gleichzeitige Leistung beider Strahlen erreicht nur Rang 53. Damit ist auch keine gemeinsame Störquelle identifiziert. [Messpaare](holdout/ata-scans.csv) · [Auslassprobe](holdout/deletion.csv) · [Driftvergleich](holdout/robustness.json) · [Gleichzeitigkeit](holdout/background.json)

![Vergleich der 35 bisher zurückgehaltenen Messpaare](holdout/ranks.png)

**7.167,250602 MHz** hat geringe Priorität. Die zwei nachgeholten Paare erreichen auf der Zielseite Platz 6 und 12, vertauscht Platz 4 und 81. Nach Ergänzung aller 41 Paare liegt der stärkste Zielkontrast auf Platz 47 statt 46, vertauscht auf Platz 30. Die Werte der ersten 39 Paare stimmen mit dem Vortag überein. [Vorher und nachher](previous/comparison.json) · [Einzelmessungen](previous/ata-scans.csv)

![Alle 41 ATA-Messpaare mit Markierung der zwei Ergänzungen](previous/ranks.png)

Die ATA-Daten stammen von einem anderen Teleskop und aus einer früheren Epoche. Eine Übereinstimmung der Empfangsfrequenz allein würde keine gemeinsame Quelle beweisen. Bei einer erneuten Beobachtung sollten zwei Observatorien zeitgleich Ziel und Vergleichsfeld messen, ihre Frequenzsysteme und Bewegungen berücksichtigen und lokale Funkaktivität protokollieren.

## Die 14 S-Band-Messungen

Alle 14 waren bereits am 14. Dezember vollständig. Die folgenden Scans bezeichnen die damals ergänzten Werte. In jedem der vier Fälle liegen nun drei Ziel- und drei Referenzmessungen vor.

| Kanal | Ziel | Referenz | Ergänzt |
|---|---|---|---:|
| ch27679 | 0031 | 0034 | 2 |
| ch28162 | 0031 | 0034 | 2 |
| ch30783 | 0029, 0031, 0033 | 0030, 0034 | 5 |
| ch31234 | 0029, 0031, 0033 | 0030, 0034 | 5 |

Kein ergänzter Wert überschritt die S-Band-Schwelle. Insgesamt liegen damit 270 von 270 Vergleichen für die 45 Ausgangsfrequenzen vor. [Einzelwerte mit vollständiger ID und Markierung previously_missing](../2026-12-14/s-check.csv)

## Vergleich mit der Quelle

[Jacobson-Bell et al., S. 2](https://seti.berkeley.edu/atlas/Breakthrough_Listen_Observations_of_3I_Atlas_with_the_GBT.pdf) prüften mit Green Bank Driftraten bis ±4 Hz/s und führten alle neun verbliebenen Ereignisse auf Funkstörungen zurück. Unsere Suche prüft kürzere Zeitabschnitte bis ±2 Hz/s in einem Teil des C-Bands. Die unterschiedlichen Suchräume und Filter liefern keine direkt vergleichbaren Trefferzahlen. Die eigenen Messungen liefern keinen belastbaren Widerspruch zu diesem Befund. Einzelne Kurzspuren bleiben ungeklärt. Aus diesen Leistungsspektren lässt sich keine Nachricht ableiten.

Die [SETI@home-Schnittstelle Nebula](https://setiathome.berkeley.edu/nebula/) meldete sich beim Abruf offline. Die hier ausgewerteten [Beobachtungen](sources.json) stammen aus dem [öffentlichen Archiv von Breakthrough Listen](https://bldata.berkeley.edu/ATLAS/).
