# Kurze Driftspuren bei 3I/ATLAS · 13. Dezember 2026

**Eine Spur, die nur zwölf Sekunden lang sendet, lässt sich im gemessenen Rauschen besser finden, wenn man auch die Verteilung ihrer Leistung auf benachbarte Frequenzen berücksichtigt.** Bei gleicher beobachteter Fehlalarmrate fand das neue Verfahren im C-Band 26 von 64 eingesetzten Zwölf-Sekunden-Signalen, das bisherige Verfahren 7. Im X-Band waren es 31 gegenüber 3. In den echten Zielbeobachtungen ergab sich daraus bisher kein bestätigtes Signal außerirdischen Ursprungs. [Vergleich bei gleicher Fehlalarmrate](operating-points.csv) · [Einzelmessungen](events.csv)

[Abschlussbericht mit der unabhängigen Gegenprobe und den Ergebnissen zu allen 45 Kanälen](ABSCHLUSS.md)

**Erweiterte Suche.** Acht erneut auftretende X-Band-Ereignisse konzentrieren sich auf vier Frequenzen. An jeder davon zeigt die unabhängige Auswertung der zeitlichen Mediane auch schmale Träger in den Referenzrichtungen. Die Messdaten, die Gegenprüfung mit dem Allen Telescope Array und der Test für unterbrochene Signale stehen im [Folgebericht mit Abbildungen](EXTENDED-DE.md).

## Was das Teleskop tatsächlich gemessen hat

Die stärkste C-Band-Spur des ersten Tests lag bei **7466,285543 MHz**. Sie dauerte im angepassten Modell **36,5 Sekunden**, mit einer Drift von **−0,20 Hz/s**. In der ersten Zielbeobachtung erreichte sie 5,71 Punkte bei einer Schwelle von 5,36. Bei erneuter Suche nach derselben Frequenz und Drift erreichten die beiden späteren Zielbeobachtungen 2,06 und 2,35 Punkte, die drei Referenzen 2,41, 2,01 und 3,19. Die einzelne Auffälligkeit bleibt nachprüfbar. Die Daten erlauben weder die Bestimmung eines Senders noch die Deutung einer Nachricht. [Alle Gegenprüfungen](recurrence.csv)

![Sechs gemessene Spektren. Die kurze markierte Spur gehört zur ersten Zielbeobachtung.](waterfall.png)

Die obere Reihe zeigt das Ziel, die untere drei versetzte Himmelspositionen. Die Skala ist für alle sechs Bilder gleich. Die Farbe gibt den Kontrast innerhalb einer Messung an. [Zahlen hinter dem Bild](waterfall.json.gz) · [Zeichenanleitung](figures.py)

## Wie viel die Methode gewinnt

Das bisherige Verfahren summiert für jeden Zeitpunkt die Leistung eines Frequenzkanals entlang einer geraden Spur. Das neue Verfahren berücksichtigt, wie sich die Leistung durch die endliche Messzeit und eine Drift auf mehrere Kanäle verteilt. Beide müssen Start, Dauer und Frequenz innerhalb vorab festgelegter Grenzen treffen. Die folgende Darstellung zeigt ein künstliches Beispiel. [Festgelegtes Suchverfahren](protocol.md) · [Spektrales Modell](extension-protocol.md)

![Künstliche Driftspur, Frequenzausrichtung und Wahl der aktiven Zeitspanne.](method.png)

| Dauer und eingesetzte Leistung | C bisher → neu | X bisher → neu |
|---|---:|---:|
| 12,2 s · 8-fache robuste Streuung | 7 → 26 von 64 | 3 → 31 von 64 |
| 48,7 s · 4-fache robuste Streuung | 21 → 44 von 64 | 21 → 40 von 64 |

Für diese Tabelle wurden die Schwellen nachträglich so gewählt, dass **jedes Verfahren in genau 6 von 128 Referenzfenstern** anschlägt. Der vorab festgelegte Test kalibrierte dagegen mit einer separaten ersten Referenz. Mit dessen unveränderten Schwellen waren die Fehlalarme im C-Band 15 gegenüber 12 von 128 und im X-Band jeweils 3 von 128. Die 64 Frequenzfenster eines Empfängers teilen eine Beobachtung. Die Versuchszahlen lassen sich deshalb nicht wie unabhängige Himmelsbeobachtungen zusammenzählen. [Ursprüngliche Schwellen](summary.json) · [Gepaarte Ergebnisse und Unsicherheit](operating-points.csv)

![Wiederfindungsrate nach Dauer, Empfänger und Stärke bei gleicher Zahl von Referenztreffern.](recovery.png)

Für eine absichtlich verbreiterte, in zwei von acht Messintervallen unterbrochene Linie bei achtfacher Streuung verbesserte sich die Wiederfindung von 13 auf 46 von 64 im C-Band und von 3 auf 39 im X-Band. Bei halber eingesetzter Leistung fand das neue Verfahren nur 2 beziehungsweise 1 von 64 dieser Linien. Eine absolute Empfindlichkeit in Watt lässt sich aus dieser Kalibrierung nicht ableiten. [Einzeltests auf realen Messhintergründen](profile.csv)

## Einordnung

Bei den ursprünglichen 45 Frequenzen stimmen alle 270 Ergebnisse des bisherigen Verfahrens mit dem Vortag überein. Das neue Verfahren markiert 2 von 135 L-Band-Zielfenstern und 3 von 90 zurückgehaltenen Referenzfenstern. Die ursprüngliche Kanalauswahl entstand aus denselben L-Beobachtungen und liegt teilweise außerhalb der nominellen Empfängergrenze. In den neu geprüften C- und X-Fenstern innerhalb des nominellen Empfangsbereichs lagen die tatsächlichen Zielzuordnungen für die Wiederholung gleichartiger Spuren jeweils auf Rang 14 von 20 möglichen Zuordnungen. Eine günstige Wiederholung allein hatte dort wenig Aussagekraft. [Vergleich aller Zuordnungen](exchange.json) · [Bericht vom Vortag](../2026-12-12/DE.md)

Jacobson-Bell und Mitarbeitende fanden in ihrer Suche über ganze Green-Bank-Beobachtungen neun Ereignisse nach räumlicher Filterung und stuften alle neun als Funkstörungen ein. Unsere Auswertung prüft kürzere Zeitabschnitte, eine andere Statistik und nur bezeichnete Frequenzfenster. Ihr Ergebnis ist mit den bisherigen Befunden vereinbar. Ihre Empfindlichkeitsgrenze von rund 0,1 Watt gilt für die Bedingungen ihrer Studie. [Green-Bank-Originalarbeit, Abschnitte 2–3](https://seti.berkeley.edu/atlas/Breakthrough_Listen_Observations_of_3I_Atlas_with_the_GBT.pdf) · [Beobachtungsarchiv](https://seti.berkeley.edu/atlas/)

Die Daten dieses Laufs stammen aus **Breakthrough Listen**. Zum historischen **SETI@home** ist die Originalauswertung zugänglich. Die öffentliche Nebula-Abfrage meldete am 13. Dezember „Nebula is offline“. In diesen Suchlauf gingen daher keine historischen Arecibo-Messwerte aus Nebula ein. [SETI@home-Originalarbeit](https://doi.org/10.3847/1538-3881/ade5ab) · [Nebula](https://setiathome.berkeley.edu/nebula/)
