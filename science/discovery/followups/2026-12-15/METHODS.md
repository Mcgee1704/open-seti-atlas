# So lässt sich der Lauf vom 15. Dezember nachrechnen

[Prüfplan](protocol.md) · [Archivdateien](sources.json) · [Suchstand und nächste Fenster](inventory.json) · [Code des vorherigen Stands](https://github.com/Mcgee1704/open-seti-atlas/tree/b2c0298ed346e39141c2baea6021fd82ae87c3fa)

## Messweg

```mermaid
flowchart TD
  A[6 HDF5-Dateien im Berkeley-Archiv] --> B[Version prüfen und je Zeitzeile einen Bereich lesen]
  B --> C[32 Fenster pro Block und SHA-256 je Ausschnitt]
  C --> D{Alle sechs Scans vorhanden?}
  D -->|nein| E[Fortsetzung im Inventar]
  D -->|ja| F[Formfilter über Dauer, Start, Frequenz und Drift]
  F --> G[Andere Zielscans und Referenzen mit festem Profil prüfen]
  F --> H[Freie Maxima paarweise vergleichen]
  G --> I[Kontrolllinien und 20 Zuordnungen prüfen]
  H --> I
  I --> J[Ausgewählte Frequenz in beiden ATA-Strahlen prüfen]
  C --> K[Getrennter Test kurzer Impulse]
  K --> L[Kalibrierung 0046 und Kontrolle 0048, 0050]
  L --> M[Einzelimpulse in anderen Blöcken suchen]
```

[Green Bank](https://bldata.berkeley.edu/ATLAS/GB_ATLAS/) beobachtete 3I/ATLAS am 18. Dezember 2025 in den Scans 0045, 0047 und 0049. Dazwischen und danach lagen die Referenzen 0046, 0048 und 0050. Für jedes Fenster liegen 49 Zeitzeilen zu je 6,084537 Sekunden und 1.801 Leistungskanäle mit absteigender Frequenz vor. Die inneren 1.024 Kanäle sind Startpositionen bezogen auf die Scanmitte. Der Rand hält Platz für Drift und Nachtests frei. Fensterzentren sind keine lückenlose Bandabdeckung. Die nominelle Breite zählt jeden durchsuchten Mittenkanal nur einmal.

Die Rohdaten bleiben bei Berkeley. Die Manifeste enthalten URL, Dateigröße, ETag, Frequenz- und Zeitraster und je Ausschnitt SHA-256 der dekodierten Werte. Die Reproduktion verwendet einen frischen Cache und vergleicht die Manifeste. Die IDs setzen sich aus Teleskop, Tag, Datenstrom, Scan und Fenster zusammen. Für Einzelimpulse gibt es das Suffix `-pulse`.

## Statistische Grenzen

Der [Formfilter](../2026-12-13/matched.py) standardisiert die logarithmische Leistung je Zeitzeile, zieht den Median je Kanal ab und berücksichtigt die Verbreiterung innerhalb einer Integration. Er prüft zwei Kanalphasen. Die Dauer und Drift folgen dem [Prüfplan](protocol.md). Der Suchwert ist kein kalibrierter Signifikanzwert. Die Schwelle stammt aus einem anderen Abschnitt. Benachbarte Fenster teilen Randkanäle und Störungen können mehrere Scans betreffen.

[Wiederholung](recurrence.csv) prüft dieselbe Ereignismitte oder eine zeitlich fortgeschriebene Drift bei fester Dauer und Steigung. Die Startzeit bleibt frei, die Anpassung reicht zwei Kanäle nach beiden Seiten. Ein leeres Feld bedeutet fehlende Abdeckung. Bei durchgehender Drift können auch einzelne Startzeiten fehlen, siehe `valid_trials`. [Rangliste](leads.csv) verlangt drei abgedeckte feste Referenzen ohne Überschreitung und weniger als zwei auffällige Medianlinien in den Referenzen. Eine solche Linie gehört lokal zu den besten vier von 81 vollständig messbaren Positionen. Danach zählen Wiederholung und Suchwert. [Freie Paare](pairs.csv) vergleichen nur die jeweiligen Maxima im selben Fenster. Grenzüberschreitende Paare können fehlen. [Zuordnungen](labels.json) vertauschen die Rollen ganzer Scans. Der Rang misst den besten Abstand zwischen dem schwächeren von zwei Zielwerten und der stärksten Referenz. Die 20 Zuordnungen sind abhängig.

[Synthetische Tests](benchmark.csv) verwenden das [Injektionsmodell](../2026-12-13/search.py). Die verwendete Streuung ist der 1,4826-fache Median der absoluten Abweichungen. Die Breite des Einzelfilters ist auf ein bis fünf Kanäle begrenzt. Ein einzelner Zeitwert belegt weder die exakte Signaldauer noch eine Drift. Die Kontrollüberschreitungen dienen als Näherung für Fehlalarme. Das Modell bildet reale Störungen und unbekannte Modulationen nur teilweise ab.

## Teleskopvergleich

Die [ATA-Daten vom 8. Juli](https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/2025-07-08-04:52:40/) stammen aus einem anderen Beobachtungszeitraum. Für neue Kandidaten wird der maximale Kontrast des ersten Strahls gegen den zweiten am gleichen Zeitpunkt mit 80 gleich behandelten Nachbarfrequenzen verglichen. Wir prüfen die beiden benachbarten ganzzahligen Integrationszahlen, alle Startzeiten und ±2 Kanäle. Der Strahltausch ist eine Gegenprobe. Die 41 Messpaare sind keine 41 unabhängigen Tage.

Für das [Paar vom Vortag](../2026-12-14/README.md) prüft [confirm.py](confirm.py) eine andere Frage. Ist das Ziel *typischerweise* stärker? Beide Strahlen werden getrennt maximiert. Die Differenzen für −0,75 und −0,70 Hz/s werden pro Scan gemittelt, anschließend nehmen wir den Median über alle Scans. Bei 16,777216 s je ATA-Integration werden 36,51 und 48,68 s auf zwei und drei Integrationen gerundet. Die Messdaten waren bereits bekannt. Ein fester Empfangskanal testet keine vollständige Bahn- oder Senderhypothese. Die Auswertung nutzt keine Phaseninformation. Lokale Störprotokolle fehlen.

## Reproduktion

Vom Repository-Stamm mit Linux, Python 3.14, [Projektpaketen](../../../../requirements.txt), Matplotlib 3.11.2 und g++ ausführen. Die Untersuchung benötigt freien Speicher für mehrere Gigabyte. Nur die Archivschritte benötigen Netzwerk. Den Versionsstand des Berichts über den Git-Commit festhalten. Tabellen mit Fließkommazahlen können sich in letzten Stellen unterscheiden.

```bash
set -eu
export PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1
d=science/discovery/followups/2026-12-15
p=science/discovery/followups/2026-12-13
w=$(mktemp -d)
g++ -O3 -march=native -ffp-contract=off -fopenmp-simd -shared -fPIC "$p/matched.cpp" -o "$w/matched.so"
sed 's/std::array<int, 7> durations = {2, 3, 4, 6, 8, 12, 16}/std::array<int, 3> durations = {1, 2, 3}/' "$p/matched.cpp" > "$w/short.cpp"
g++ -O3 -march=native -ffp-contract=off -fopenmp-simd -shared -fPIC "$w/short.cpp" -o "$w/short.so"
python "$d/tuning.py"
python "$d/observe.py" "$w"
for s in rank pairs profile labels benchmark pulses; do
    python "$d/$s.py" "$w"
done
python "$d/profile.py" "$w" --first14
python "$d/independent.py" "$w" --first14
# Für die 82 bereits archivierten Vergleichsausschnitte vom Vortag
python "$d/../2026-12-14/independent.py" "$w" --next --pair
python "$d/confirm.py" "$w/next/ata"
python "$d/paired.py" "$w"
python "$d/adjacent.py" "$w"
python "$d/boundary.py" "$w"
python "$d/instrument.py" "$w"
python "$d/partial.py" "$w" --fourth --replay
for s in rank pairs profile labels adjacent instrument; do
    python "$d/$s.py" "$w" --fourth
done
python "$d/boundary.py" "$w" --fourth
python "$d/independent.py" "$w" --fourth --pilot
python "$d/ata_subset.py" "$w" --replay
python "$d/counts.py" "$w"
python "$d/inventory.py" "$w"
python "$d/interpret.py" "$w"
python "$d/plot.py"
(cd "$d" && sha256sum -c SHA256SUMS)
```

[Prüfsummen des veröffentlichten Stands](SHA256SUMS) vor dem Nachrechnen kontrollieren. Für den vierten Abschnitt lädt die Reproduktion nur die vollständigen Blöcke laut [Abdeckung](fourth/coverage.json). Im ursprünglichen Lauf wurden die Blöcke während des Abrufs vorab ausgewertet und die Hashes gegen die fertigen Manifeste geprüft. Beim Einzelfilter stammten die vorläufigen Ausschnitte aus denselben Blöcken 12–27. Die nachträgliche Prüfung bestätigte ihre Übereinstimmung. Der erste Teil des dritten Abschnitts nutzte die Referenzkompilierung ohne zusätzliche SIMD-Optionen.

## Zusatzprüfungen

- [Randfenster](adjacent.py) wählen das der vorhergesagten Frequenz nächstgelegene gespeicherte Fenster, ohne die Hypothese anhand der Leistung auszuwählen. Das ändert die örtliche Normierung geringfügig. [Grenzfälle](boundary.py) benutzen gezielt einen zusätzlichen Nachbarausschnitt. Die ursprünglichen Lücken bleiben in den Tabellen nachvollziehbar. Die abschließende Wertung berücksichtigt beide Ergänzungen.
- [Blockvergleich](instrument.py) prüft in allen anderen Blöcken dieselbe relative Kanalposition, Dauer und Steigung. Das kontrolliert ein periodisches Abbild der Empfängerverarbeitung. Es ist kein allgemeiner Ausschluss von Funkstörungen.
- In den Wasserfalldiagrammen markieren zwei Linien mit je 11 Hz Abstand zur Mitte das angepasste Zeitintervall im ersten Fundscan. Sie zeigen keine Fehlergrenzen. Die Kanalbreite beträgt 2,794 Hz. Die Diagramme verwenden eine gemeinsame Farbskala. Für die Nachrechnung der Suchwerte die numerischen Profile verwenden.
- Die Zählung über ganze Scans in [counts.py](counts.py) war eine nachträgliche Prüfung des beobachteten Unterschieds und ersetzt keine unabhängige Wiederholung. 20 Kombinationen stehen für alle Dreiergruppen, acht für Vertauschungen nur innerhalb der drei aufeinanderfolgenden Ziel-Referenz-Paare.
