"""The coach CLI: run ingestion over configured sources."""

from __future__ import annotations

import argparse
import json
import os
import sys

from ingest import ingest_crush_database, ingest_server_log
from ledger import Ledger


def _source_id_for_log(log_path: str) -> str:
    """Distinct, stable identity per log file: the file's own name, not its directory.

    Two logs sharing a directory must not collapse into one identity, or the
    second file's incidents are silently deduplicated away (CodeRabbit:
    distinct log sources need distinct identities).
    """
    return f"lmstudio:{os.path.basename(log_path)}"


def _source_id_for_db(db_path: str) -> str:
    """Distinct, stable identity per client database: the database's own name."""
    return f"crush:{os.path.basename(db_path)}"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="coach", description="agent-coach ingestion")
    parser.add_argument("--ledger", required=True, help="path to the canonical JSONL ledger")
    parser.add_argument("--crush-db", action="append", default=[], help="client transcript database (repeatable)")
    parser.add_argument("--server-log", action="append", default=[], help="LM Studio server log file (repeatable)")
    parser.add_argument("--report", action="store_true", help="print an exposure report to stdout")
    parser.add_argument("--exposure-out", default=None, help="path to retain the exposure report as JSON")
    args = parser.parse_args(argv)

    ledger_path = os.path.realpath(args.ledger)
    sources = [os.path.realpath(p) for p in args.crush_db] + [os.path.realpath(p) for p in args.server_log]
    outputs = []
    if args.exposure_out:
        outputs.append(os.path.realpath(args.exposure_out))
    for output in outputs:
        if output in sources or output == ledger_path:
            parser.error(f"output path aliases a source or the ledger: {output}")

    ledger = Ledger(args.ledger)
    report = {}
    for db_path in args.crush_db:
        exposure = ingest_crush_database(db_path, _source_id_for_db(db_path), ledger)
        report[_source_id_for_db(db_path)] = exposure.to_payload()
    for log_path in args.server_log:
        exposure = ingest_server_log(log_path, _source_id_for_log(log_path), ledger)
        report[_source_id_for_log(log_path)] = exposure.to_payload()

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