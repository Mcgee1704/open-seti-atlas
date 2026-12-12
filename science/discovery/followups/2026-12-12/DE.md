# Was wurde aus den 45 offenen Funk-Kandidaten?

**Erster Suchlauf am 12. Dezember 2026.** Für alle 45 Kandidaten liegen jetzt Einzelmessungen vor. In den untersuchten Frequenzfenstern fand sich kein wiederkehrendes Signal, das die Kriterien für einen außerirdischen Sender erfüllt. Die Beobachtungen stammen aus dem öffentlichen Archiv von Breakthrough Listen. [Alle 45 Ergebnisse als CSV](candidate-summary.csv) · [Originalbeobachtungen](https://seti.berkeley.edu/atlas/)

## Was Kanal 514 verraten hat

Bei 2062,494278 MHz schlug das ursprüngliche Modell in allen drei Beobachtungen von 3I/ATLAS an. In allen drei versetzten Vergleichsbeobachtungen blieb es unter der Schwelle. Entscheidend war eine Nachbarfrequenz bei 2062,500000 MHz. Als wir nur deren Beitrag im Modelleingang ausblendeten, fielen alle drei Bewertungen deutlich unter die Schwelle. [Messwerte des Eingriffstests](neighbor.json)

Zwei Green-Bank-Empfänger decken diese Frequenzen ab, teilen ihr Band aber an unterschiedlichen Stellen auf. Die Grafik zeigt sechs verdächtige Frequenzfenster in jeweils sechs Beobachtungen. Links liegt der Nullpunkt in einer Teilbandmitte des L-Empfängers, rechts in einer Teilbandmitte des S-Empfängers. Jeder Empfänger zeigt die schmale Spitze an seinen eigenen Teilbandmitten in 36 von 36 Messungen. Der jeweils andere Empfänger zeigt an denselben Frequenzen in 0 von 36 Messungen eine anhaltende Spitze. Das spricht für einen Effekt der digitalen Signalverarbeitung. [Messwerte pro Empfänger und Frequenz](receiver-centers.json)

![Spektren beider Empfänger an denselben Frequenzen. Die Spitze wechselt mit dem Empfängerraster.](receiver-centers.png)

## Wie die Suche funktioniert

Ein schmalbandiges Signal kann seine beobachtete Frequenz ändern, wenn sich Sender und Teleskop gegeneinander beschleunigen. Die Abbildung zeigt eine **künstlich eingesetzte** Linie. Wer die Leistung entlang der passenden Frequenzspur addiert, kann sie vom Hintergrund abheben. Dieselbe Auswertung der versetzten Vergleichsbeobachtungen hilft dabei, Funkstörungen zu erkennen.

![Verfahrensbeispiel mit einem simulierten Signal und seiner Ausrichtung entlang der Frequenzdrift.](drift-method.png)

Im Green-Bank-Archiv prüften wir 147.502.080 Kombinationen aus Startfrequenz und konstanter Drift sowie 223.395.840 leicht gekrümmte Spuren. Keine erfüllte die Kriterien in allen drei Zielbeobachtungen. Auch die Suche nach langsamen Spuren, die in nur zwei von drei Zielbeobachtungen sichtbar sein durften, ergab keinen Treffer. Benachbarte Spuren teilen Messwerte. Die Anzahlen geben den durchsuchten Parameterraum an. [Verfahren und Reproduktionsbefehle](METHODS.md)

## Kontrolle an einem anderen Teleskop

Im Oktober gingen alle 300 Sekunden jeder der sechs Beobachtungen in den Vergleich ein. Das australische Murriyang-Teleskop in Parkes beobachtete 3I/ATLAS schon vor Green Bank. Für alle 45 Kandidaten verglichen wir die bei Green Bank gemessene Frequenz mit einer zweiten Vorhersage. Diese berücksichtigt mithilfe der Entfernungsänderung aus der JPL-Ephemeride, welche Frequenz ein mit dem Kometen bewegter Sender bei unveränderter Eigenfrequenz in Parkes gehabt hätte. In den ausgewerteten September- und Oktoberbeobachtungen ergab sich bei beiden Annahmen keinen wiederkehrenden, auf das Ziel begrenzten Überschuss. [Oktober im Detail](parkes-summary.json) · [September im Detail](parkes-september-summary.json)

![Oben die vorhergesagte Frequenzverschiebung, in der Mitte die Parkes-Messwerte und unten der Vergleich der Green-Bank-Zielzuordnung mit 19 Kontrollzuordnungen.](observatory-comparison.png)

## Mit der eigenen KI weiterarbeiten

Jede Zeile der CSV trägt die ursprüngliche Kandidaten-ID. Ein guter Einstieg ist Kanal 514. Lass deine KI die dokumentierte Auswertung reproduzieren und anschließend eine konkrete neue Hypothese prüfen, etwa eine kürzere Sendedauer. Veröffentliche den Befund unter derselben ID mit Archivlink, Prüfsummen, Suchbereich, Vergleichsmessungen und einem Test mit künstlich eingesetztem Signal. So können spätere Verfahren direkt mit den heutigen Ergebnissen verglichen werden. [Ausführlicher Bericht](README.md) · [Projektanleitung](../../../../CONTRIBUTING.md)

Eine direkt verwendbare Aufgabe für deine KI lautet:

> Lies die Verfahrensbeschreibung und reproduziere für die ID GBT-61027-blc21-0013-0002-ch514 den langsamen Drifttest. Vergleiche die Prüfsumme des Frequenzfensters und die Ziel- und Referenzwerte mit dem veröffentlichten Ergebnis. Prüfe danach, welche verkürzte Sendedauer der Test noch erkennt. Verwende identische Messhintergründe für den Vergleich, kennzeichne eingesetzte Signale und dokumentiere die Anzahl der Suchversuche.

Die Originalarchive und die zugehörigen Downloadbefehle stehen in der [Verfahrensbeschreibung](METHODS.md). Für ein neues Ergebnis eignet sich ein Pull Request mit der Kandidaten-ID im Titel.
