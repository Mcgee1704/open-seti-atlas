# 3I/ATLAS · Suche nach kurzen Radiosignalen am 15. Dezember 2026

**Kein bestätigtes Signal.** Das auffällige Paar vom Vortag zeigt am Allen Telescope Array (ATA) keinen stabilen Vorteil in Zielrichtung. Der größte messbare Fortschritt liegt in der Empfindlichkeit für sehr kurze Impulse.

[Inventar für die nächste Suche](inventory.json) · [Maschinenlesbare Interpretation](interpretation.json) · [Verfahren und Reproduktion](METHODS.md) · [Wiki](https://github.com/Mcgee1704/open-seti-atlas/wiki/Driftspuren-2026-12-15)

## Was aus dem Signalpaar bei 7.255,237403 MHz wurde

Die beiden Green-Bank-Spuren in **0047 und 0049, Fenster C26-b20-f48128**, waren am selben Teleskop im Abstand von 742 Sekunden zu sehen. Bei festgesetzter Form bestätigten sie einander nicht. Die für einen Sender mit konstanter Frequenz auf der Bahn von 3I/ATLAS berechnete Änderung von etwa −671 Hz passt ebenfalls nicht zum fast gleichen Empfangskanal. [Erste Messung und Bewegungsmodell](../2026-12-14/README.md)

Gestern lag das stärkste einzelne ATA-Ergebnis auf Rang 3 von 81, ohne dieses Messpaar auf Rang 48. Heute haben wir dieselben 41 archivierten Messpaare vom 8. Juli 2025 mit beiden vorgegebenen Profilen erneut ausgewertet. In 19 Paaren war der Zielstrahl stärker. Der Median der Differenz lag bei −0,027 und auf Rang 47 von 81. Für die ersten 20 und letzten 21 Paare ergeben sich Rang 44 und 43. **Eine häufige Verstärkung an dieser Empfangsfrequenz ist nicht erkennbar.** Ein seltenes Ereignis bleibt möglich. Eine erneute Beobachtung an einem weiteren Tag mit gleichzeitiger Referenz und lokalen Störprotokollen wäre aussagekräftiger als eine weitere Optimierung an den bekannten Messungen.

![Strahlvergleich und 80 Kontrollfrequenzen](contrast.png)

[Messwerte](contrast.csv) · [Median und Ränge](contrast.json) · [Archiv und Prüfsummen](../2026-12-14/next/pair/ata-samples.json) · [Frühere Robustheitsprüfung](../2026-12-14/next/pair/robustness.json)

Der erste Zielscan vom 30. Juli 2025 enthält die Frequenz in keinem seiner [28 geprüften Teilbänder](tuning.json). Das ist fehlende Abdeckung. Die [SETI@home-Schnittstelle Nebula](https://setiathome.berkeley.edu/nebula/) meldete sich offline. Die folgenden Resultate stammen aus dem [Breakthrough-Listen-Archiv](https://bldata.berkeley.edu/ATLAS/).

## Green Bank · dritter Abschnitt vollständig

Die noch offenen Blöcke 12–63 des C-Band-Datenstroms blc26 lieferten 1.664 neue Fenster mit je drei Ziel- und drei Referenzscans vom 18. Dezember 2025. Die Zentren liegen zwischen 7.129,117 und 7.278,620 MHz. Die tatsächlich geprüfte Breite der Mittenkanäle beträgt verteilt 4,761 MHz.

| Prüfung | Ergebnis |
|---|---|
| Zielscans 0045, 0047, 0049 | 408 von 4.992 über Schwelle |
| Referenzscans 0046, 0048, 0050 | 406 von 4.992 über Schwelle |
| Wiederholung mit gleicher Dauer und Steigung im anderen Zielscan | 0 bei gleicher Mittenfrequenz |
| Frei angepasste Maxima aus demselben Fenster | 0 von 174 Paaren innerhalb eines Kanals |
| Rang des Zielkontrasts nach Vertauschen der Scanrollen | 18 von 20, bei paarweisem Tausch 6 von 8 |

[Maxima](events.csv) · [Nachtests](recurrence.csv) · [Rangliste](leads.csv) · [Medianlinien](median-lines.csv) · [Paarvergleich](pairs.csv) · [Scanrollen](labels.json) · [Originaldateien und SHA-256](samples.json)

Bei fortgeschriebener Drift waren in 105 Gegenproben einzelne oder alle Startzeiten außerhalb des ursprünglichen Fensters. Die Wahl des nächstgelegenen gespeicherten Fensters vervollständigte 102 davon. Drei gezielte Archivabrufe schlossen die restlichen Lücken. Auch bei kontinuierlicher Drift blieb die Zahl bestätigender Wiederholungen null. [Vergleich der Abdeckung](adjacent.csv) · [Randprüfungen](boundary.csv) · [Quellnachweise](boundary-samples.json)

## Vierter Abschnitt und Gesamtvergleich

Die Blöcke 0–12 lieferten weitere 416 Fenster zwischen 7.278,440 und 7.313,684 MHz. Hier gab es **128 Überschreitungen im Ziel und 92 in der Referenz** bei je 1.248 Tests. Referenzscan 0048 hatte nur 19, Referenzscan 0050 dagegen 41. Zwei der acht paarweisen Vertauschungen einschließlich der Originalzuordnung erreichten mindestens den beobachteten Zielwert. In keinem der 56 freien Paare lagen die Maxima innerhalb eines Kanals. Auch nach [37 ergänzten Nachbartests](fourth/adjacent.csv) und [zwei weiteren Randfenstern](fourth/boundary.csv) gab es keine Wiederholung bei fortgeschriebener Drift. Wir prüfen den Überschuss an neuen Fenstern erneut und behalten die Schwelle unverändert.

![Überschreitungen pro Block für die beiden Abschnitte](blocks.png)

Beide Abschnitte zusammen ergeben **2.080 neue Fenster** oder verteilt 5,951 MHz und 12.480 Messwerte. Von jeweils 6.240 Maxima lagen im Ziel 536, in den Referenzen 498 über der Schwelle. Die nachträgliche Zählung ergab bei vier von 20 möglichen Rollenzuordnungen mindestens so viele Zieltreffer. Das liefert keinen belastbaren Herkunftsnachweis.

[Weitere Messwerte](fourth/events.csv) · [Gegenproben](fourth/recurrence.csv) · [Spuren](fourth/leads.csv) · [Paarvergleich](fourth/pairs.csv) · [Prüfsummen](fourth/samples.json) · [Vergleich der Häufigkeiten](combined-counts.json)

**Fortsetzung.** 6.560 Fenster sind einschließlich des Vortags ausgewertet. Für die nächste Stunde bleiben im vierten Abschnitt die Blöcke 13–63 mit den Offsets 100352–132096 in Schritten zu 1024. Die Abrufe endeten zugunsten der Auswertung und Veröffentlichung. Schon geladene Teilfolgen werden erst nach Vervollständigung gewertet. [Einzelstand pro Scan](fourth/coverage.json)

## Welche Spuren bleiben interessant?

**7.167,250602 MHz · 0047 · C26-b50-f81920.** Die stärkste geeignete Spur dauerte 48,68 s bei +0,35 Hz/s. Alle acht Intervalle trugen positiv zum Suchwert 6,342 bei. Bei gleicher Mittenfrequenz kamen die beiden anderen Zielmessungen auf höchstens 3,640 und die Referenzen auf 2,753. Die Schwelle liegt bei 5,359. Bei [39 vollständigen ATA-Messpaaren](ata-scans.csv) erreichte die Frequenz Rang 46 von 81 und bei Strahltausch Rang 57. [Archiv und Prüfsummen](ata-samples.json). 2 der 41 Paare konnten innerhalb der Abruffrist nicht vollständig geladen werden. [Offene Strahlen](ata-coverage.json). Wir konnten weder eine Wiederholung noch eine Modulation belegen.

![Sechs Spektren im gleichen Maßstab. Die beiden roten Linien flankieren die angepasste Spur im Zielscan.](waterfall.png)

[Einzelbeiträge](profile.csv) · [Bildwerte](pixels.csv) · [Sechs-Scan-Ergebnis](selection.json)

**7.252,206270 MHz · 0045 · C26-b21-f83968.** Diese Spur führte nach den ersten 14 Blöcken. 14 von 16 Integrationen trugen positiv bei, insgesamt 6,210 bei −0,10 Hz/s über 97,35 s. Keine Wiederholung. In 41 ATA-Messpaaren Rang 45 von 81, bei Strahltausch Rang 36. Niedrige Priorität. [Spektren](pilot/waterfall.png) · [Profil](pilot/profile.csv) · [Suchwerte](pilot/selection.json) · [ATA-Vergleich](pilot/ata-scans.csv) · [Quelle](pilot/ata-samples.json)

Für jede der beiden Spuren haben wir dieselbe relative Kanalposition in den 51 anderen Blöcken aller sechs Scans untersucht. Keine der jeweils 306 Gegenproben überschritt die Schwelle. Das spricht gegen einen identischen, regelmäßig wiederkehrenden Effekt der Blockverarbeitung. Ortsgebundene Funkstörungen bleiben möglich. [Test 0047](instrument.csv) · [Test 0045](pilot/instrument.csv) · [Green Bank Interference Protection Group](https://www.gb.nrao.edu/IPG/)

**7.290,216431 MHz · 0045 · C26-b8-f111616.** Im vierten Abschnitt war eine 97,35 s lange Spur mit +0,70 Hz/s am stärksten. Alle 16 Beiträge waren positiv. Der Suchwert von 6,074 blieb ein Einzelbefund, die anderen Zielscans erreichten bei fester Mittenfrequenz höchstens 2,355. Bei [sechs ATA-Messpaaren](fourth/ata-scans.csv) erreichte die Frequenz Rang 31 von 81, bei Strahltausch Rang 59. Auch in 72 Vergleichen gleicher relativer Kanalposition blieb die Schwelle unüberschritten. [Spektren](fourth/waterfall.png) · [Profil](fourth/profile.csv) · [Gegenproben](fourth/selection.json) · [Instrumententest](fourth/instrument.csv)

## Was der neue Einzelfilter besser erkennt

![Wiederfindung bei zwei Stärken und Überschreitungen in der Kontrolle](benchmark.png)

Für schwache künstliche Signale von einer Integration stieg die Wiederfindung von 22 auf 75 von 512. 58 erkannte nur der Einzelfilter, fünf nur der bisherige Kurzfilter. Der Gewinn beträgt 10,35 Prozentpunkte, mit einem geschätzten 95-%-Intervall von 7,62 bis 13,09 Punkten. Bei starken Signalen stieg die Zahl von 483 auf 491. Die Kontrollüberschreitungen sanken von 64 auf 53 von 1.024. Das Intervall für ihre Differenz reicht von −2,93 bis +0,78 Prozentpunkten. Ein Rückgang der Fehlalarme ist damit nicht gesichert. Die Intervalle beruhen auf 20.000 gemeinsamen Ziehungen mit Zurücklegen aus 16 Blöcken bei festgehaltenen Schwellen. Sie gelten für dieses Testmodell.

In 1.152 getrennten Fenstern (Blöcke 28–63) überschritten 122 von 3.456 Zielwerten und 132 von 3.456 Referenzwerten die Schwelle. Keine zwei überschreitenden Maxima im selben Fenster lagen höchstens zwei Kanäle auseinander. Der höchste Zielwert bei 7.146,742931 MHz blieb unter dem höchsten Referenzwert an anderer Frequenz. Eine einzelne Integration von 6,08 Sekunden reicht nicht zur Bestimmung der Driftrichtung. **Den Einzelfilter ergänzend einsetzen und an einem anderen Beobachtungstag prüfen.**

[Injektionen und Kontrollen](benchmark.csv) · [Gepaarter Vergleich](paired.json) · [Einzelimpulse](pulses.csv) · [Zusammenfassung](pulses.json)

## Vergleich mit der ursprünglichen Suche

[Jacobson-Bell et al., S. 2](https://seti.berkeley.edu/atlas/Breakthrough_Listen_Observations_of_3I_Atlas_with_the_GBT.pdf) untersuchten Drift bis ±4 Hz/s und ordneten alle neun verbliebenen Ereignisse als Funkstörungen ein. Unsere Auswertung prüft kurze Zeitintervalle bis ±2 Hz/s mit einer eigenen Skala. Weder die Schwellen noch die Ereigniszahlen sind direkt vergleichbar. Die fehlende Bestätigung ist mit der Primäranalyse vereinbar. Sie beweist weder, dass alle Einzelereignisse terrestrisch sind, noch dass in nicht untersuchten Bereichen keine Signale vorliegen.
