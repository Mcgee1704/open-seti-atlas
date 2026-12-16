# Reproduktion und Grenzen · 16. Dezember 2026

[Vorab festgelegter Vergleich](protocol.md) · [Vorheriger Stand](https://github.com/Mcgee1704/open-seti-atlas/tree/d0db8b0da9a01bf54f914eed29b56627cdcbf853/science/discovery/followups/2026-12-15) · [Prüfsummen](SHA256SUMS)

## Vom Archiv zum Kandidaten

```mermaid
flowchart TD
  A[Green Bank · sechs HDF5-Dateien] --> B[ETag und Bytebereiche prüfen]
  B --> C[32 Fenster je Block · Hash je Ausschnitt]
  C --> D{Sechs Scans vollständig?}
  D -->|nein| E[Fehlenden Block pro Scan vermerken]
  D -->|ja| F[Formfilter mit unveränderter Schwelle]
  F --> G[Ziel und Referenz nach ganzen Scans vergleichen]
  F --> H[Dauer und Drift festhalten und weitere Scans prüfen]
  F --> I[Freie Maxima über Fenstergrenzen vergleichen]
  H --> J[Blockkopien und Medianlinien kontrollieren]
  J --> K[Andere Epoche mit zwei ATA-Strahlen testen]
  C --> L[Einzelfilter und Kurzfilter an denselben Kontrollfeldern]
  L --> M[Wiederfindung und Kontrollrate getrennt ausweisen]
```

Der [öffentliche Datensatz](https://bldata.berkeley.edu/ATLAS/) zu 3I/ATLAS stammt von Breakthrough Listen. [Green Bank](sources.json) beobachtete am 18. Dezember 2025 in Zielrichtung (0045, 0047, 0049) und Referenzrichtung (0046, 0048, 0050). Die [ATA-Aufnahmen](https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/2025-07-08-04:52:40/) stammen vom 8. Juli 2025. Die Originaldaten bleiben im Archiv. Die Manifeste enthalten URLs, Größen, Versionskennungen und SHA-256 der dekodierten Leistungsausschnitte. Fehlende Daten sind unbekannt. Die [45 ursprünglich offenen Kanäle](../../gbt-0013.json) und der [S-Band-Abschluss](../2026-12-14/s-check.csv) bleiben mit ihren ursprünglichen IDs erhalten.

## Formfilter

49 Zeitzeilen zu 6,084537 s und 1.801 Kanäle je Ausschnitt. Die 1.024 inneren Kanäle definieren die Frequenzpositionen zur Scanmitte. Der Rest dient als Puffer. Die Kanalbreite beträgt rund 2,794 Hz. Frequenzen mit sechs Nachkommastellen in MHz bezeichnen rechnerische Mitten. Die Summenbreite zählt ausschließlich die inneren Kanäle, keine Zwischenräume. Referenz- und Zielmessungen werden gleich behandelt.

Der [Formfilter](../2026-12-13/matched.py) standardisiert die logarithmische Leistung je Zeile robust, zieht den Median je Kanal ab und modelliert die Verschmierung in einer Integration. Zwei Phasen pro Frequenzkanal, 81 Steigungen von −2 bis +2 Hz/s und sieben Dauern von 12,17 bis 97,35 s. Pro Scan und Fenster bleibt das Maximum. Seine Schwelle ist ein empirischer Suchwert. [Wiederholungen](recurrence.csv) testen dieselbe Ereignismitte oder die mit der Steigung fortgeschriebene Frequenz. Die Startzeit bleibt frei, die Abweichung ist auf zwei Kanäle je Seite begrenzt. Weniger gültige Tests als möglich zeigen eine eingeschränkte Abdeckung. [Nachbarfenster](adjacent.csv) werden vor Kenntnis des Messwerts anhand der vorhergesagten Frequenz gewählt. Eine veränderte örtliche Normierung kann den Wert geringfügig verändern.

Die [Rangliste](leads.csv) verlangt drei feste Referenztests unter der Schwelle und weniger als zwei auffällige Medianlinien in diesen Referenzen. Dann zählen Wiederholung und Suchwert. Bei 81 vollständig abgedeckten Positionen zählen die ersten vier Plätze als auffällige Medianlinie. [Instrumententest](instrument.csv) prüft den gleichen relativen Kanal der anderen verfügbaren Aufnahmeblöcke. Das erfasst eine bestimmte Form periodischer Kopien. [Lokale Störprotokolle](https://www.gb.nrao.edu/IPG/) für die Einzelereignisse liegen uns nicht vor. Die Wasserfallgrafik zeigt normierte logarithmische Leistung. Zwei rote Linien markieren den angepassten Zeitbereich jeweils 11 Hz neben der Mitte. Sie sind keine Unsicherheitsgrenzen.

## Was unabhängig ist

Der neue Abschnitt nutzt andere Frequenzpositionen in denselben sechs Scans. Bei der Zählung bleiben alle Zeilen eines Scans zusammen. Acht Vertauschungen sind innerhalb der aufeinanderfolgenden Ziel-Referenz-Paare möglich, 20 bei beliebiger Dreierwahl. Die beobachtete Zuordnung zählt mit. Der [Häufigkeitsvergleich](comparison.json) betrachtet alle Überschreitungen. Die [Wiederholungsprüfung](labels.json) bewertet dagegen den größten Abstand zwischen dem schwächeren von zwei Zielwerten und der stärksten Referenz. Die Ränge beantworten verschiedene Fragen. Beim Block-Bootstrap ziehen wir 20.000 Mal ganze Blöcke mit Zurücklegen. Die zentralen 95 % beschreiben die Streuung über die untersuchten Frequenzblöcke, ohne weitere Beobachtungstage vorzutäuschen.

Die [fensterübergreifende Suche](global_pairs.py) verwendet auch die älteren Maxima aus demselben Datenstrom. Pro Scanpaar testen wir gleiche Mittenfrequenz sowie eine Fortsetzung der früheren Drift bis zur Mitte des späteren Ereignisses. Die enge Frequenzgrenze begünstigt präzise passende Gitterwerte. Über 600 s kann schon ein halber Driftschritt von 0,025 Hz/s einen Fehler von 15 Hz verursachen. Die freie Paarsuche und der erzwungene Vergleich ergänzen einander. Fenster können sich an den Rändern überlappen. Die Zahl der Tests ist keine Zahl unabhängiger Versuche.

## Gegenproben mit dem Allen Telescope Array

[Ergänzung der zwei fehlenden Paare](previous/comparison.json) und [getrennte 35 Paare](holdout/ata-scans.csv) verwenden zwei zeitgleiche Strahlen und 80 benachbarte Kontrollfrequenzen. Der Zielwert ist die normierte Leistung entlang der Spur abzüglich des positiven Anteils im anderen Strahl zum gleichen Zeitpunkt. Die längsten und kürzesten ganzzahligen Zeitfenster direkt um die Green-Bank-Dauer werden bei allen erlaubten Startzeiten geprüft. Eine ATA-Integration dauert 16,777216 s. Wir vergleichen die stärksten Kontraste über alle Paare sowie die umgekehrte Strahlzuordnung. Eine feste Empfangsfrequenz bildet keine vollständige Bahnvorhersage ab.

Die nachträgliche [Robustheitsprüfung](holdout/robustness.json) entfernt jedes Paar einzeln und lässt versuchsweise die Steigung für jede Position frei. Die [Hintergrundprüfung](holdout/background.csv) vergleicht fünf gleichzeitige Kanäle je Position in beiden Strahlen nach zeilenweiser Normierung. Das ist eine Kontrolle auf gemeinsame Leistung und Gleichlauf. Negative und positive Ergebnisse sind keine isolierten Herkunftsbeweise.

## Empfindlichkeit

Die Schwellen beider Filter bleiben auf dem [Stand vom 15. Dezember](../2026-12-15/benchmark.json). Die künstlichen Impulse werden auf identischen Ausschnitten des Scans 0050 mit einer Dauer von einer Integration und integrierten Stärken 8 und 16 relativ zur robusten Streuung je Kanal erzeugt. Amplituden teilen Ort, Zeit und Steigung. Zeitliche Schnittmenge geteilt durch Vereinigung mindestens 0,5 und maximal zwei Kanäle Fehler zusätzlich zur Schwelle ergeben einen Treffer. Die [Kontrollen](benchmark.csv) nutzen alle drei unveränderten Referenzscans der ausgewählten Blöcke. Sie können reale Störungen enthalten. Vergleiche mit dem Vortag müssen dessen andere Kontrollauswahl berücksichtigen. [Gepaarte Intervalle](paired.json) ziehen ganze Blöcke. Ein Signal in einer einzelnen Integration liefert keine belastbare Driftrichtung.

## Reproduktion unter Linux

Im Stammverzeichnis des veröffentlichten Commits mit Python, NumPy, h5py, hdf5plugin, Matplotlib und g++ ausführen. Die Skripte schreiben die abgeleiteten Dateien im Checkout neu. Dafür eine frische Kopie verwenden. Zum Prüfen vor der Ausführung genügt der erste Befehl. Die Datensuche benötigt Netzwerkzugriff und mehrere GB lokalen Speicher. Beim Nachspielen werden nur die dokumentierten vollständigen Blöcke geladen. Bereits gespeicherte Teilausschnitte sind für die Analyse entbehrlich. Die beiden älteren Zielpositionen stehen in `previous/selection.json` und `holdout/selection.json`.

```bash
(cd science/discovery/followups/2026-12-16 && sha256sum -c SHA256SUMS)
set -eu
export PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1
d=science/discovery/followups/2026-12-16
p=science/discovery/followups/2026-12-13
w=$(mktemp -d)
g++ -O3 -march=native -ffp-contract=off -fopenmp-simd -shared -fPIC "$p/matched.cpp" -o "$w/matched.so"
sed 's/std::array<int, 7> durations = {2, 3, 4, 6, 8, 12, 16}/std::array<int, 3> durations = {1, 2, 3}/' "$p/matched.cpp" > "$w/short.cpp"
g++ -O3 -march=native -ffp-contract=off -fopenmp-simd -shared -fPIC "$w/short.cpp" -o "$w/short.so"
python "$d/independent.py" "$w" --previous
python "$d/independent.py" "$w" --holdout
for script in previous_check robustness background; do python "$d/$script.py" "$w"; done
python "$d/partial.py" "$w" --replay
for script in rank pairs profile labels adjacent instrument compare strata contributions benchmark paired pulses; do
    python "$d/$script.py" "$w"
done
if test -f "$d/boundary.csv"; then python "$d/boundary.py" "$w"; fi
if test -f "$d/ata-summary.json"; then python "$d/independent.py" "$w" --pilot; fi
if test -f "$d/fifth/coverage.json"; then
    python "$d/partial.py" "$w" --replay --fifth
    for script in rank pairs profile labels adjacent instrument compare; do
        python "$d/$script.py" "$w" --fifth
    done
fi
for script in check_ata global_pairs inventory interpret; do python "$d/$script.py" "$w"; done
python "$d/plot.py"
```

Der [Ausgangsstand](https://github.com/Mcgee1704/open-seti-atlas/commit/d0db8b0da9a01bf54f914eed29b56627cdcbf853) enthält den gemeinsam genutzten C++-Filter und den Suchplan. [Quellen und Parameter](inventory.json) sowie die Programme in diesem Ordner gehören zum selben Git-Stand wie der Bericht. Änderungen an Compiler, Prozessor oder Grafikbibliotheken können Rundung und Bilddateien beeinflussen.

Verwendete Versionen waren Python 3.14.10, NumPy 2.5.5, h5py 3.16.0, hdf5plugin 7.1.0, g++ 16.2.1 und Matplotlib 3.11.2. Die [Aufteilung nach Dauer und Vorzeichen](strata.csv) zählt jeweils die Gewinner des gesamten Suchrasters. Die Zahl der möglichen Startpositionen hängt von der Dauer ab. Die [Auslassprobe](leave-pair-out.json) entfernt jeweils ein zeitlich benachbartes Scanpaar. Beide Ergänzungen dienen der Beschreibung und liefern keine separat kalibrierten Signifikanztests.

[Beiträge der Zeitzeilen](contributions.csv) berechnet für jede Überschreitung die Leistung entlang des bereits gewählten Profils erneut in Python und vergleicht die Summe mit dem C++-Ergebnis. Die Spalte `without_peak` entfernt den größten positiven Beitrag und teilt die verbleibende Summe durch die Wurzel der verbleibenden Zeilenzahl. Die Spur wird dabei nicht neu angepasst. Das Verfahren beschreibt den Einfluss einer einzelnen Zeitzeile. Für diesen Auslassversuch gibt es keine eigene Kalibrierung.

Der lokale Prüfplan von 19:37 Uhr MEZ umfasst die ersten 1.778 Bytes von [protocol.md](protocol.md) mit SHA-256 `1eaa80292e50ccea3d0b3c1001e9be7b01bea455e4b0d8baf6ca01b78aad82c1`. Bis 19:43 Uhr wurden die Abschnitte zum fensterübergreifenden Test und zur getrennten ATA-Stichprobe angehängt. Dieser lokale Verlauf ist keine externe Präregistrierung.
