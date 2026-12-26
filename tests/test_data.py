"""Data-quality checks on the built database. Run: python -m pytest -v"""
from pathlib import Path

import duckdb
import pytest

DB = Path("data/trials.duckdb")
MARTS = Path("data/marts")


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect(str(DB), read_only=True)
    yield c
    c.close()


def one(con, sql):
    return con.execute(sql).fetchone()[0]


def test_enough_ctgov_trials(con):
    # Guards against a broken download (e.g. the API returning 0 pages)
    assert one(con, "SELECT count(*) FROM stg_trials") > 1000


def test_ctgov_trials_unique(con):
    assert one(con, "SELECT count(*) - count(DISTINCT nct_id) FROM stg_trials") == 0


def test_ctis_download_complete(con):
    assert one(con, "SELECT count(*) FROM raw_ctis_trials") > 400


def test_every_ctis_status_decoded(con):
    # A new Irish status code would show up as Unknown: add it to ctis_status_codes.csv
    assert one(con, "SELECT count(*) FROM stg_ctis_trials WHERE status = 'Unknown'") == 0


def test_every_ctis_phase_mapped(con):
    assert one(con, "SELECT count(*) FROM stg_ctis_trials WHERE phase = 'Not reported'") == 0


def test_merge_has_no_duplicates(con):
    # Catches double matches like the KEYVIBE-010 resubmission
    assert one(con, "SELECT count(*) - count(DISTINCT trial_id) FROM int_all_trials") == 0


def test_merge_keeps_every_ctgov_trial(con):
    merged = one(con, """SELECT count(*) FROM int_all_trials
                         WHERE registry IN ('Both', 'ClinicalTrials.gov only')""")
    assert merged == one(con, "SELECT count(*) FROM stg_trials")


def test_marts_exported():
    files = list(MARTS.glob("mart_*.csv"))
    assert len(files) >= 8
    for f in files:
        assert f.stat().st_size > 0, f"{f.name} is empty"