# Abschluss der Forschungsstunde am 13. Dezember 2026

**Die Beobachtung bei 7354,906588 MHz bleibt unbestätigt.** In Green Bank dauerte die stärkste Spur des erweiterten C-Band-Tests 36,5 Sekunden und hatte eine Drift von −0,10 Hz/s. Die beiden späteren Green-Bank-Zielbeobachtungen blieben bei derselben Frequenz und Drift unter der Schwelle. Beim Allen Telescope Array erreichte die Frequenz in einer ersten Auswahl von sechs Beobachtungen Rang **2 von 81**. Das gab Anlass, die übrigen Beobachtungen getrennt zu prüfen. [Green-Bank-Gegenmessungen](survey-recurrence.csv) · [Sechs erste ATA-Beobachtungen](survey-ata-summary.json)

In **35 von 35** weiteren ATA-Beobachtungen mit jeweils zwei gleichzeitigen Himmelsrichtungen erreichte die vorab festgelegte Frequenz insgesamt Rang **30 von 81**. Unter den besten vier Frequenzen lag sie in 1 dieser 35 Beobachtungen. Die Ränge vergleichen dieselbe Frequenz mit 80 nahe gelegenen Kontrollfrequenzen bei identischer Suche. Die Messungen am gleichen Tag können gemeinsame Störungen enthalten. [Vorab festgelegte Gegenprobe](survey-ata-holdout-protocol.md) · [Ergebnis](ata-holdout-summary.json) · [Jede weitere Beobachtung](ata-holdout-by-scan.csv)

![Vergleich der sechs ersten und der 35 getrennt geprüften ATA-Beobachtungen.](pilot-holdout.png)

## Die ursprünglichen 45 Kandidaten

Alle 45 wurden mit dem bisherigen und dem neuen Filter in den sechs ursprünglichen Green-Bank-Beobachtungen geprüft. Die Tabelle zeigt, für wie viele komplette Folgen aus drei Ziel- und drei Referenzbeobachtungen zusätzliche Messungen bei denselben registrierten Frequenzen vorliegen. Die beiden Murriyang-Zeilen nutzen dieselben Beobachtungen mit unterschiedlichen Frequenzvorhersagen. [Alle 45 Bewertungen](candidate-review.csv) · [Abdeckung nach Kanal und Beobachtung](repeat-coverage.json) · [Messwerte der Teleskop-Gegenprüfung](cross-observatory.csv)

| Folge und Frequenzvorhersage | Vollständige Folgen | Gemessene Fenster und Pointings | Ziel über Schwelle | Getrennte Referenzen über Schwelle |
|---|---:|---:|---:|---:|
| Green Bank S · feste Empfangsfrequenz | 41/45 | 256/270 | 3/123 | 2/82 |
| Murriyang Oktober · feste Empfangsfrequenz | 45/45 | 270/270 | 10/135 | 6/90 |
| Murriyang Oktober · mitbewegte Quelle | 45/45 | 270/270 | 14/135 | 10/90 |

Für die stärkste ursprüngliche L-Spur pro Kanal blieb nach dem Abgleich mit den anderen Empfängern und Teleskopen kein Fall übrig, der zugleich die ursprüngliche Schwelle und die Schwelle für eine Wiederholung nur in der Zielrichtung überschritt. Einzelne Überschreitungen in neu ausgewerteten Spektren sind im Register enthalten. [Maschinenlesbarer Entscheidungsstand](decisions.json)

## Der Murriyang-Fall bei 1983,392898 MHz

Die 45-Sekunden-Spur mit angepasster Drift null erschien im Oktober in zwei Zielbeobachtungen. Im zeitlichen Medianspektrum lag die Frequenz in 3 von drei Oktober-Referenzen unter den vier stärksten der 81 geprüften Positionen. Bei der getrennten Prüfung des September-Termins waren die Ränge der kurzzeitigen Spur in den drei Zielbeobachtungen 13, 3, 13, in den Referenzen 2, 9, 1. In den drei September-Referenzen belegte der dauerhafte Träger die Ränge 1, 1, 1. Die Frequenz ist damit auch abseits des Ziels an einem zweiten Termin nachweisbar. [Messwerte beider Termine](september-check.csv) · [Archivbelege](september-samples.json)

## Entscheidung für den nächsten Lauf

Die vier wiederkehrenden Frequenzen im X-Band bleiben als Referenzfälle erhalten. An derselben digitalen Kanalposition in den übrigen 15 Teilbändern fand sich für keinen der vier Fälle eine gleichartige, mindestens zweimal in Referenzen herausragende Linie. Der genaue Störer bleibt offen. [Vergleich der Teilbänder](recorder-phase.json) · [Spektren der vier Frequenzen](EXTENDED-DE.md)

Die nächste Suche setzt bei fehlenden vollständigen Gegenmessungen an. Anschließend folgt der bislang ungetestete C-Band-Datenstrom blc26 mit vorab festgelegten Zeit-, Frequenz- und Driftgrenzen. Frequenzen, die diese Stunde nur einmal überschritten haben, behalten ihre Kennungen. [Suchplan und genaue Abdeckung](inventory.json) · [Ereignisregister](new-leads.csv)
