"""Offline checks for the live suite's catalog guard (catalog_guard.py).

The live tests can only be as good as their two inputs: the recorded catalog
and the set of tables the server queries. Both are checked here, without the
network, so a broken recording or a mis-read source shows up in every CI run and
not first on a Monday.
"""

from __future__ import annotations

import hashlib
import re

import catalog_guard
import pytest

TABLE = re.compile(r"^px-[a-z]-\d{8,12}_\d{1,4}$")


def test_the_recording_is_what_its_provenance_says():
    rec = catalog_guard.recorded_catalog()
    ids, prov = rec["dbids"], rec["_provenance"]
    assert prov["count"] == len(ids)
    assert ids == sorted(set(ids)), "sorted and without duplicates"
    assert all(TABLE.match(i) for i in ids)
    assert prov["sha256_sorted_dbids"] == hashlib.sha256("\n".join(ids).encode()).hexdigest()
    assert re.match(r"^\d{4}-\d{2}-\d{2}T", prov["recorded_at"]), "a recording without a date"


def test_the_used_tables_are_read_from_the_code():
    used = catalog_guard.used_table_ids()
    # Tables tools query by name: population, construction, teachers.
    assert {"px-x-0102010000_101", "px-x-0904010000_205", "px-x-1504000000_173"} <= used
    # Mentioned, but never queried: a comment's shape example, and the cubes a
    # hint says are «not queried here».
    assert "px-x-1234567890_123" not in used
    assert "px-x-0904030000_101" not in used


def test_every_used_table_was_listed_when_the_catalog_was_recorded():
    # A table added to the server that STAT-TAB did not list at recording time
    # either does not exist or the recording is stale: both need a look.
    missing = catalog_guard.used_table_ids() - set(catalog_guard.recorded_catalog()["dbids"])
    assert not missing, f"not in the recorded catalog: {sorted(missing)}"


@pytest.fixture
def base():
    return set(catalog_guard.recorded_catalog()["dbids"])


def test_drift_within_tolerance_passes_but_names_what_is_gone(base):
    gone = sorted(base)[:3]
    shrunk, vanished, report = catalog_guard.drift_report(base - set(gone))
    assert not shrunk
    assert vanished == gone
    assert all(g in report for g in gone)


def test_drift_past_tolerance_fails(base):
    keep = int(len(base) * (1 - catalog_guard.DRIFT_TOLERANCE)) - 1
    shrunk, vanished, _ = catalog_guard.drift_report(set(sorted(base)[:keep]))
    assert shrunk
    assert len(vanished) == len(base) - keep


def test_a_growing_catalog_is_not_drift(base):
    shrunk, vanished, _ = catalog_guard.drift_report(base | {"px-x-9999999999_999"})
    assert not shrunk and vanished == []
