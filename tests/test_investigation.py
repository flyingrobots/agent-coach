"""Tests for the investigation record: its acceptance-critical claims are checked
against the real sources, not taken on trust."""

from __future__ import annotations

import json
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INVESTIGATION = os.path.join(REPO, "docs", "investigations", "0001-context-exhaustion.md")
LEDGER = os.path.join(REPO, "ledger", "incidents.jsonl")


def _records():
    with open(LEDGER, "r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _text():
    with open(INVESTIGATION, "r", encoding="utf-8") as handle:
        return handle.read()


class TestFalsifierTable:
    def test_every_falsifier_is_testable_under_rfc0002(self):
        """Issue #3 acceptance: the experiment task can start without re-deriving.

        RFC 0002 fixes the v1 evaluation level at E1 (isolated transcript turn)
        and states that server-log-only incidents have no replayable slice until
        the v2 proxy exists. A falsifier that can only be tested by changing the
        server configuration, or that names a rate with no denominator, cannot
        be tested by the experiment task and must be restated.
        """
        text = _text()
        falsifier_section = text.split("## What would falsify it", 1)[1]
        falsifier_section = falsifier_section.split("\n## ", 1)[0]
        rows = [line for line in falsifier_section.splitlines() if line.startswith("|") and "Falsifier" not in line and "---" not in line]
        assert len(rows) == 3, f"expected three falsifier rows, found {len(rows)}"
        for row in rows:
            cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
            assert len(cells) == 2, f"falsifier row must have two cells: {row}"
            falsifier, shows = cells
            assert "E1" in falsifier or "slice" in falsifier or "denominator" in falsifier, (
                f"falsifier must be stated as an E1-testable comparison: {falsifier}"
            )

    def test_no_falsifier_requires_a_server_configuration_change(self):
        """A falsifier that only a server-config change can test is not an E1 test."""
        text = _text()
        falsifier_section = text.split("## What would falsify it", 1)[1]
        falsifier_section = falsifier_section.split("\n## ", 1)[0]
        rows = [line for line in falsifier_section.splitlines() if line.startswith("|") and "Falsifier" not in line and "---" not in line]
        for row in rows:
            cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
            falsifier = cells[0].lower()
            assert "lower" not in falsifier and "config" not in falsifier, (
                f"a server-config falsifier is not testable under the E1 contract: {falsifier}"
            )


class TestInventoryTable:
    def test_inventory_totals_match_the_ledger(self):
        """Table 3 must account for every record in the committed ledger."""
        records = _records()
        text = _text()
        inventory_section = text.split("## The full ledger inventory", 1)[1]
        inventory_section = inventory_section.split("\n## ", 1)[0]
        rows = [line for line in inventory_section.splitlines() if line.startswith("|") and "Pattern" not in line and "---" not in line]
        total = 0
        for row in rows:
            cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
            count = int(cells[1])
            total += count
        assert total == len(records), f"inventory totals {total} do not match the ledger's {len(records)} records"

    def test_client_abort_row_covers_the_whole_burst(self):
        """The abort row must account for all seven aborts, not the five on one day."""
        records = _records()
        aborts = [r for r in records if r["payload"]["class"] == "client-abort"]
        assert len(aborts) == 7
        text = _text()
        inventory_section = text.split("## The full ledger inventory", 1)[1]
        inventory_section = inventory_section.split("\n## ", 1)[0]
        abort_row = [line for line in inventory_section.splitlines() if line.startswith("| client-abort")][0]
        assert "7" in abort_row
        assert "2026-12-10" in abort_row, "the abort row must name both abort days"