"""Write the final coverage and decision page directly from the published results."""

import argparse, csv
from pathlib import Path
from search import read, write


def generate(d):
    cov = read(d / "repeat-coverage.json")
    rep = read(d / "repeat-summary.json")
    hold = read(d / "ata-holdout-summary.json")
    pilot = read(d / "survey-ata-pilot.json")["0"]
    val = hold["beam_results"]["0"]
    german = [
        "# Abschluss der Forschungsstunde am 13. Dezember 2026",
        "",
        f"**Die Beobachtung bei 7354,906588 MHz bleibt unbestätigt.** In Green Bank dauerte die stärkste Spur des erweiterten C-Band-Tests 36,5 Sekunden und hatte eine Drift von −0,10 Hz/s. Die beiden späteren Green-Bank-Zielbeobachtungen blieben bei derselben Frequenz und Drift unter der Schwelle. Beim Allen Telescope Array erreichte die Frequenz in einer ersten Auswahl von sechs Beobachtungen Rang **{pilot['rank_of_81']} von 81**. Das gab Anlass, die übrigen Beobachtungen getrennt zu prüfen. [Green-Bank-Gegenmessungen](survey-recurrence.csv) · [Sechs erste ATA-Beobachtungen](survey-ata-summary.json)",
        "",
        f"In **{hold['completed']} von 35** weiteren ATA-Beobachtungen mit jeweils zwei gleichzeitigen Himmelsrichtungen erreichte die vorab festgelegte Frequenz insgesamt Rang **{val['rank_of_81']} von 81**. Unter den besten vier Frequenzen lag sie in {val['scans_top4']} dieser {hold['completed']} Beobachtungen. Die Ränge vergleichen dieselbe Frequenz mit 80 nahe gelegenen Kontrollfrequenzen bei identischer Suche. Die Messungen am gleichen Tag können gemeinsame Störungen enthalten. [Vorab festgelegte Gegenprobe](survey-ata-holdout-protocol.md) · [Ergebnis](ata-holdout-summary.json) · [Jede weitere Beobachtung](ata-holdout-by-scan.csv)",
        "",
        "![Vergleich der sechs ersten und der 35 getrennt geprüften ATA-Beobachtungen.](pilot-holdout.png)",
        "",
        "## Die ursprünglichen 45 Kandidaten",
        "",
        "Alle 45 wurden mit dem bisherigen und dem neuen Filter in den sechs ursprünglichen Green-Bank-Beobachtungen geprüft. Die Tabelle zeigt, für wie viele komplette Folgen aus drei Ziel- und drei Referenzbeobachtungen zusätzliche Messungen bei denselben registrierten Frequenzen vorliegen. Die beiden Murriyang-Zeilen nutzen dieselben Beobachtungen mit unterschiedlichen Frequenzvorhersagen. [Alle 45 Bewertungen](candidate-review.csv) · [Abdeckung nach Kanal und Beobachtung](repeat-coverage.json) · [Messwerte der Teleskop-Gegenprüfung](cross-observatory.csv)",
        "",
        "| Folge und Frequenzvorhersage | Vollständige Folgen | Gemessene Fenster und Pointings | Ziel über Schwelle | Getrennte Referenzen über Schwelle |",
        "|---|---:|---:|---:|---:|",
    ]
    for b, label in [
        ("S", "Green Bank S · feste Empfangsfrequenz"),
        ("Pf", "Murriyang Oktober · feste Empfangsfrequenz"),
        ("Pc", "Murriyang Oktober · mitbewegte Quelle"),
    ]:
        v = cov[b]
        stats = rep[b]["detectors"]["shape"]
        a = stats["ON"]
        r = stats["unseen_OFF"]
        german.append(
            f"| {label} | {v['complete_cadences']}/45 | {v['available_pointing_windows']}/270 | {a['count']}/{a['total']} | {r['count']}/{r['total']} |"
        )
    ge = []
    rows = list(csv.DictReader((d / "candidate-review.csv").open()))
    for r in rows:
        if r["assessment"] == "retain_for_independent_repeat":
            ge.append(r["candidate_id"])
    german += [
        "",
        (
            "Für die stärkste ursprüngliche L-Spur pro Kanal blieb nach dem Abgleich mit den anderen Empfängern und Teleskopen kein Fall übrig, der zugleich die ursprüngliche Schwelle und die Schwelle für eine Wiederholung nur in der Zielrichtung überschritt."
            if not ge
            else "Für weitere unabhängige Messungen vorgemerkt: " + ", ".join(ge)
        )
        + " Einzelne Überschreitungen in neu durchsichtig gemachten Spektren sind im Register enthalten. [Maschinenlesbarer Entscheidungsstand](decisions.json)".replace(
            "neu durchsichtig gemachten", "neu ausgewerteten"
        ),
        "",
    ]
    if (d / "september-check.csv").is_file():
        re = list(csv.DictReader((d / "september-check.csv").open()))
        se = [x for x in re if x["epoch"] == "2025-09-12"]
        octo = [x for x in re if x["epoch"] == "2025-10-05"]
        n = sum(int(x["carrier_rank_of_81"]) <= 4 and x["role"] == "OFF" for x in octo)
        german += [
            "## Der Murriyang-Fall bei 1983,392898 MHz",
            "",
            f"Die 45-Sekunden-Spur mit angepasster Drift null erschien im Oktober in zwei Zielbeobachtungen. Im zeitlichen Medianspektrum lag die Frequenz in {n} von drei Oktober-Referenzen unter den vier stärksten der 81 geprüften Positionen. Bei der getrennten Prüfung des September-Termins waren die Ränge der kurzzeitigen Spur in den drei Zielbeobachtungen {', '.join(x['temporal_rank_of_81'] for x in se if x['role'] == 'ON')}, in den Referenzen {', '.join(x['temporal_rank_of_81'] for x in se if x['role'] == 'OFF')}. In den drei September-Referenzen belegte der dauerhafte Träger die Ränge {', '.join(x['carrier_rank_of_81'] for x in se if x['role'] == 'OFF')}. Die Frequenz ist damit auch abseits des Ziels an einem zweiten Termin nachweisbar. [Messwerte beider Termine](september-check.csv) · [Archivbelege](september-samples.json)",
            "",
        ]
    german += [
        "## Entscheidung für den nächsten Lauf",
        "",
        "Die vier wiederkehrenden Frequenzen im X-Band bleiben als Referenzfälle erhalten. An derselben digitalen Kanalposition in den übrigen 15 Teilbändern fand sich für keinen der vier Fälle eine gleichartige, mindestens zweimal in Referenzen herausragende Linie. Der genaue Störer bleibt offen. [Vergleich der Teilbänder](recorder-phase.json) · [Spektren der vier Frequenzen](EXTENDED-DE.md)",
        "",
        "Die nächste Suche setzt bei fehlenden vollständigen Gegenmessungen an. Anschließend folgt der bislang ungetestete C-Band-Datenstrom blc26 mit vorab festgelegten Zeit-, Frequenz- und Driftgrenzen. Frequenzen, die diese Stunde nur einmal überschritten haben, behalten ihre Kennungen. [Suchplan und genaue Abdeckung](inventory.json) · [Ereignisregister](new-leads.csv)",
    ]
    (d / "ABSCHLUSS.md").write_text("\n".join(german) + "\n")
    write(
        d / "interpretation.json",
        dict(
            schema_version=1,
            date="2026-12-13",
            target="3I/ATLAS",
            confirmed_extraterrestrial_origin=False,
            source_identification=None,
            modulation_or_message_decoded=False,
            observed_repeat_windows_X=4,
            repeat_events_X=8,
            interpretation_X="Persistent narrow carriers also appear in at least two reference pointings in every one of these four frequency windows. Emitter undetermined.",
            new_C_event=dict(
                stable_id="OSA-GBT-61027-blc25-0045-b50-f26624-shape",
                frequency_mhz=7354.9065876937,
                drift_hz_s=-0.1,
                GBT_duration_s=36.507222,
                ATA_first_six_rank_of_81=pilot["rank_of_81"],
                ATA_additional_scan_rank_of_81=val["rank_of_81"],
                ATA_additional_scans=hold["completed"],
                ATA_additional_scans_top_four=val["scans_top4"],
                status="unconfirmed",
            ),
            coverage={k: v["complete_cadences"] for k, v in cov.items()},
            confirmed_followup_gate=ge,
            readable_report="ABSCHLUSS.md",
            measured_events="new-leads.csv",
            source_comparison="EXTENDED-DE.md",
            next_search="inventory.json",
        ),
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    generate(o.dir)
