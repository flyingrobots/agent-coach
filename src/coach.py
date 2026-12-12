"""The coach CLI: run ingestion over configured sources."""

from __future__ import annotations

import argparse
import json
import os
import sys

from ingest import ingest_crush_database, ingest_server_log
from ledger import Ledger


def main(argv=None):
    parser = argparse.ArgumentParser(prog="coach", description="agent-coach ingestion")
    parser.add_argument("--ledger", required=True, help="path to the canonical JSONL ledger")
    parser.add_argument("--crush-db", action="append", default=[], help="client transcript database (repeatable)")
    parser.add_argument("--server-log", action="append", default=[], help="LM Studio server log file (repeatable)")
    parser.add_argument("--report", action="store_true", help="print an exposure report to stdout")
    parser.add_argument("--exposure-out", default=None, help="path to retain the exposure report as JSON")
    args = parser.parse_args(argv)

    ledger = Ledger(args.ledger)
    report = {}
    for db_path in args.crush_db:
        source_id = f"crush:{os.path.basename(os.path.dirname(os.path.dirname(db_path)))}"
        exposure = ingest_crush_database(db_path, source_id, ledger)
        report[source_id] = exposure.to_payload()
    for log_path in args.server_log:
        source_id = f"lmstudio:{os.path.basename(os.path.dirname(log_path))}"
        exposure = ingest_server_log(log_path, source_id, ledger)
        report[source_id] = exposure.to_payload()

    if args.exposure_out:
        parent = os.path.dirname(args.exposure_out)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(args.exposure_out, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, sort_keys=True)
            handle.write("\n")
    if args.report:
        print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())