from datetime import date

import pytest

from energia.bess import split


def test_segments_contiguous():
    assert split.segment(date(2022, 12, 31)) == "fit"
    assert split.segment(date(2023, 1, 1)) == "validation_perfect_weather"
    assert split.segment(date(2024, 3, 15)) == "validation"
    assert split.segment(date(2025, 1, 1)) == "test"
    assert split.segment(date(2026, 1, 1)) == "replica"
    assert split.segment(date(2026, 12, 1)) == "gap"
    assert split.segment(split.LIVE_START) == "live"


@pytest.mark.parametrize("d", [date(2025, 6, 1), date(2026, 3, 1), date(2026, 12, 5)])
def test_protected_by_default(monkeypatch, d):
    monkeypatch.delenv("BESS_FINAL_TEST", raising=False)
    with pytest.raises(split.FinalTestLocked):
        split.check_scored_day(d)
    with pytest.raises(split.FinalTestLocked):
        split.check_price_stats_day(d)


def test_open_days(monkeypatch):
    monkeypatch.delenv("BESS_FINAL_TEST", raising=False)
    split.check_scored_day(date(2024, 6, 1))
    split.check_price_stats_day(date(2024, 12, 31))
    split.check_scored_day(split.LIVE_START)


def test_phrase_opens_test_and_replica_together(monkeypatch):
    monkeypatch.setenv("BESS_FINAL_TEST", split.FINAL_TEST_PHRASE)
    split.check_scored_day(date(2025, 6, 1))
    split.check_scored_day(date(2026, 6, 1))
    with pytest.raises(split.FinalTestLocked):
        split.check_scored_day(date(2026, 12, 5))
