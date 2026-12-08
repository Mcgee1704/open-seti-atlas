#!/usr/bin/env python3
"""Read BOINC database decisions and verify the corresponding uploaded files."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree

PROJECT = Path("/srv/atlas-boinc")


def sql(query):
    data = subprocess.check_output(
        ["sudo", "mariadb", "--batch", "--skip-column-names", "atlas_boinc", "-e", query],
        text=True,
    )
    return [line.split("\t") for line in data.splitlines()]


def inspect(run_name, input_hash=None):
    rows = sql(
        "SELECT id, min_quorum, target_nresults, canonical_resultid "
        f"FROM workunit WHERE name='{run_name}' AND appid=(SELECT id FROM app WHERE name='atlas_radio')"
    )
    if len(rows) != 1:
        raise ValueError(f"Expected one BOINC workunit named {run_name}.")
    workunit, quorum, replicas, canonical = map(int, rows[0])
    rows = sql(
        "SELECT r.id, r.name, r.hostid, COALESCE(h.os_name,''), COALESCE(h.os_version,''), "
        "r.app_version_num, r.server_state, r.outcome, r.validate_state, r.received_time, HEX(r.xml_doc_out) "
        "FROM result r LEFT JOIN host h ON h.id=r.hostid "
        f"WHERE r.workunitid={workunit} ORDER BY r.id"
    )
    results = []
    for rid, name, host, os_name, os_version, app_version, state, outcome, validation, received, output_xml in rows:
        result = {
            "id": int(rid), "name": name, "host_id": int(host), "os_name": os_name,
            "os_version": os_version, "app_version": int(app_version), "server_state": int(state),
            "outcome": int(outcome), "validate_state": int(validation), "received_unix": int(received),
        }
        if int(state) == 5 and int(outcome) == 1:
            xml = ElementTree.fromstring(b"<result>" + bytes.fromhex(output_xml) + b"</result>")
            upload_name = xml.findtext("file_info/name")
            if not upload_name or not re.fullmatch(r"[a-z0-9_]+", upload_name):
                raise ValueError(f"Invalid upload name for {name}.")
            paths = list((PROJECT / "upload").rglob(upload_name))
            if len(paths) != 1:
                raise ValueError(f"Expected one uploaded JSON file for {name}.")
            payload = paths[0].read_bytes()
            report = json.loads(payload)
            result.update({
                "output_sha256": hashlib.sha256(payload).hexdigest(),
                "input_sha256": report["input_sha256"], "atlas_unit": report["id"],
                "model": report["model"], "flagged_channels": report["flagged_count"],
            })
            if input_hash is not None and report["input_sha256"] != input_hash:
                raise ValueError(f"Uploaded result {rid} identifies a different input package.")
        results.append(result)
    accepted = [item for item in results if (
        item["server_state"] == 5 and item["outcome"] == 1 and item["validate_state"] == 1
    )]
    verified = (
        quorum == 2 and replicas == 2 and len(accepted) == 2
        and len({item["host_id"] for item in accepted}) == 2
        and all(item["os_name"].split()[:1] == ["Linux"] for item in accepted)
        and len({item["output_sha256"] for item in accepted}) == 1
        and canonical in {item["id"] for item in accepted}
    )
    return {
        "workunit_id": workunit, "workunit_name": run_name, "min_quorum": quorum,
        "target_nresults": replicas, "canonical_result_id": canonical,
        "two_linux_clients_verified": verified, "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workunit")
    parser.add_argument("--input-sha256")
    parser.add_argument("--require-valid", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", args.workunit):
        parser.error("invalid workunit name")
    report = inspect(args.workunit, args.input_sha256)
    print(json.dumps(report, indent=2))
    if args.require_valid and not report["two_linux_clients_verified"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
