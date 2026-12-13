# Vier wiederkehrende Frequenzen im X-Band

In der erweiterten Suche waren vier Frequenzbereiche besonders interessant. Kurze Spuren erschienen dort in mehr als einer Zielbeobachtung. Bei der ersten Prüfung blieben die drei Referenzbeobachtungen jeweils unter der Schwelle des Kurzspurfilters. Ein zweiter Blick auf die ursprünglichen Spektren änderte die Einordnung. **Bei allen vier Frequenzen war auch in mindestens zwei Referenzbeobachtungen eine schmale Erhöhung der Leistung sichtbar.** Das spricht gegen eine Zuordnung zu 3I/ATLAS. Die Daten lassen den Verursacher offen. [Acht Ereignisse und weitere Einzelbefunde](new-leads.csv) · [Vier Frequenzprofile und Messwerte](x-controls.csv)

![Vier gemessene Linienprofile in Ziel- und Referenzrichtungen.](x-reference-carriers.png)

Der Kurzspurfilter zieht für jede Frequenz den zeitlichen Median ab. Das macht vorübergehende Änderungen sichtbar und kann einen dauerhaften Träger ausblenden. Für die Gegenprüfung haben wir genau diesen Median ausgewertet. Für jede Beobachtung wurde die Stärke der schmalen Erhöhung an der Ereignisfrequenz mit 80 benachbarten Vergleichsfrequenzen verglichen. Rang 1 bedeutet hier die stärkste Erhöhung. Diese nachträglichen Ränge bewerten das lokale Spektrum, sie liefern keine Wahrscheinlichkeit für die Herkunft. [Bilddaten](x-control-profiles.json) · [Rechenverfahren](x_controls.py)

| Frequenz am Ereignismittelpunkt | Ränge in den drei Referenzbeobachtungen |
|---|---|
| 11 386,1545853 MHz | 1, 1, 1 |
| 11 351,0288517 MHz | 37, 1, 1 |
| 11 327,6275314 MHz | 77, 1, 1 |
| 11 327,6023977 MHz | 30, 1, 2 |

Die Auswertung behält die acht ursprünglichen Ereignis-IDs und kennzeichnet ihren gemeinsamen Frequenzhintergrund. Ein zusätzliches kurzzeitiges Signal auf demselben Träger wäre mit dieser Prüfung allein schwer zu trennen. [Entscheidungen für KI-Systeme](decisions.json)

## Was in den neuen Frequenzfenstern auffiel

Die Suche prüfte 512 neue Fenster im C-Band und 512 im X-Band. Pro Empfänger sind das 524 288 verschiedene Startfrequenzen am Scanmittelpunkt, verteilt auf 16 getrennte Abschnitte. Zusammen entsprechen sie je **1,465 MHz** untersuchter Frequenzbreite. Pro Fenster wurden drei Zielbeobachtungen und drei Referenzen durchsucht. Die Schwellen stammten aus anderen Frequenzfenstern. Im C-Band überschritten 115 von 1 536 Zielfenstern und 132 von 1 536 Referenzfenstern die Schwelle. Im X-Band waren es 110 beziehungsweise 68. Die stärkste einzelne X-Spur bei 11 362,728129 MHz überschritt die Schwelle auch in allen drei Referenzen. [Alle 6 144 Messungen](survey-events.csv) · [Gesamtergebnis](survey-summary.json)

Zusammen mit der ersten C/X-Stichprobe ergaben sich 243 Überschreitungen in Zielbeobachtungen. Davon blieben 214 auf eine Zielbeobachtung beschränkt, 21 hatten bereits im Kurzspurfilter ein Gegenstück in den Referenzen, und acht führten zu den vier oben untersuchten Frequenzen. Benachbarte Fenster können dasselbe Ereignis erfassen. Nach Zusammenführung überlappender Spuren innerhalb derselben Beobachtung verbleiben 241 Gruppen. Einzelne Auffälligkeiten bleiben im Register für spätere Verfahren erhalten. [Ereignisregister](new-leads.csv) · [Räumlicher Vergleich](survey-recurrence.csv)

## Was ein anderes Teleskop gesehen hat

Die auffälligste C-Spur der ersten Stichprobe bei 7 466,285543 MHz wurde in früheren Beobachtungen des **Allen Telescope Array** geprüft. Dieses Teleskop beobachtete das Ziel und eine versetzte Himmelsposition gleichzeitig. In 41 Beobachtungen vom 8. Juli 2025 erreichte die GBT-Frequenz Rang **32 von 81** gegenüber benachbarten Frequenzen. In sechs über den Beobachtungszeitraum verteilten Scans belegte die auf die Kometenbewegung korrigierte Frequenz Rang **23 von 81**. Mit einer alternativen radialen Dopplerformel verschob sich die Vorhersage um rund 89–92 Hz und erreichte ebenfalls Rang 23. Keine dieser Prüfungen liefert eine unabhängige Bestätigung. Sie setzen jeweils eine bestimmte Entwicklung der Sendefrequenz voraus. [Feste Frequenz](ata-summary.json) · [Bewegung des Kometen](ata-comet-summary.json) · [Alternative Dopplerkorrektur](ata-radial-summary.json)

![Wertung der Ereignisfrequenz im Vergleich zu benachbarten Frequenzen bei unabhängigen ATA-Messungen.](ata-control-ranks.png)

Die erwartete Drift durch die Bewegung von Komet und Teleskop allein betrug beim ursprünglichen GBT-Ereignis rund −0,90 Hz/s, die angepasste Spur hatte −0,20 Hz/s. Die Angabe gilt für eine konstante Sendefrequenz und lässt Eigenrotation und Modulation offen. Bei simulierten 12,2-Sekunden-Signalen lag selbst unter den erfolgreich lokalisierten Spuren der 90. Perzentilwert des absoluten Driftfehlers im C- und X-Band bei etwa 0,25 Hz/s. [Dopplervergleich](doppler-comparison.csv) · [Gemessene Anpassungsfehler](fit-errors.csv)

Die beiden Kurzspurtreffer aus der ursprünglichen L-Kanalliste wurden in sechs ATA-Beobachtungen an zwei weiteren Terminen geprüft. Kanal 18462 belegte Rang 36 von 81, Kanal 43039 Rang 16 von 81. Eine zwölf Sekunden lange Spur ist in einer einzelnen ATA-Integration von rund 16,8 Sekunden zeitlich verdünnt. [Messwerte beider Himmelsrichtungen und Nächte](ata-low-summary.json)

Sheikh und Mitarbeitende berichten für ihre eigene ATA-Suche ohne glaubwürdigen Befund über mehrere Störfrequenzbereiche. **16 der 45 ursprünglichen GBT-Kanäle** liegen mit ihrer Mittenfrequenz in einem dieser Bereiche. Dazu gehört Kanal 514 bei 2062,494278 MHz im Intervall 2062,3–2062,8 MHz. Die Übereinstimmung ist ein unabhängiger Hinweis auf eine störungsanfällige Frequenzregion. Sie identifiziert die Quelle einer GBT-Spur nicht. [Originalarbeit, Tabelle 4](https://arxiv.org/html/2512.18142v2#A0.T4) · [Abgleich aller 45 Kanäle](ata-mask-crossmatch.csv)

![Ursprüngliche Kanäle im Vergleich zu veröffentlichten ATA-Störbereichen.](frequency-masks.png)

## Unterbrochene Signale

Ein zweites Verfahren prüft einen Zeitraum von acht Messintervallen und erlaubt, dass ein Signal in zwei davon aussetzt. Es kombiniert die sechs stärksten ausgerichteten Intervalle und gewichtet benachbarte Frequenzen passend zu einer verbreiterten Linie. Die Auswahl der stärksten Intervalle verstärkt auch zufällige Spitzen. Deshalb wurde dieser Test eigens mit Referenzdaten kalibriert. [Vorab festgelegter Test](gaps-protocol.md) · [Unabhängige numerische Gegenrechnung](gaps-verification.json)

Bei exakt sechs Referenzüberschreitungen je 128 Fenster fand der bisherige spektrale Filter im C-Band 20 von 64 unterbrochenen simulierten Spuren mittlerer Stärke, das neue Verfahren 41. Im X-Band waren es 0 und 18. Bei der geringsten getesteten Stärke fand auch das neue Verfahren im X-Band keine der 64 Einspeisungen. Im vorab kalibrierten Test stieg die Zahl der C-Fehlalarme von 6 auf 9, im X-Band sank sie von 11 auf 7. Deshalb ist das Verfahren als zusätzlicher Test für unterbrochene Signale geeignet. Alle realen Zieltreffer des neuen Filters blieben entweder einmalig oder hatten ein direktes Gegenstück in einer Referenz. [Zahlen zu allen Stärken](gaps-summary.json) · [Tatsächliche Ereignisse](gaps-leads.csv)
