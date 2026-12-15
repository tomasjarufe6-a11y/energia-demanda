from datetime import date

import pytest

from energia.bess import split


def test_segments_contiguous():
    assert split.segment(date(2022, 12, 31)) == "fit"
    assert split.segment(date(2023, 1, 1)) == "validation"
    assert split.segment(date(2025, 1, 1)) == "test"
    assert split.segment(date(2026, 1, 1)) == "live"


def test_test_locked_by_default(monkeypatch):
    monkeypatch.delenv("BESS_FINAL_TEST", raising=False)
    assert split.dev_limit() == split.VAL_END
    with pytest.raises(split.FinalTestLocked):
        split.check_scored_day(date(2025, 6, 1))
    split.check_scored_day(date(2024, 6, 1))
    split.check_scored_day(date(2026, 3, 1))
