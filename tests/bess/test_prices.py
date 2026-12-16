from datetime import date

import pandas as pd
import pytest

from energia.bess.contracts import day_index
from energia.bess.prices import GapError, fill_isolated_hours


def test_fills_isolated_hour_including_dst_repeated_hour():
    idx = day_index(date(2024, 4, 6), 2)  # 25 h + 24 h
    s = pd.Series(range(len(idx)), index=idx, dtype=float)
    out, imp = fill_isolated_hours(s.drop(idx[24]), date(2024, 4, 6), date(2024, 4, 7))
    assert len(imp) == 1 and out.iloc[24] == pytest.approx(24.0) and out.notna().all()
    same, none = fill_isolated_hours(s, date(2024, 4, 6), date(2024, 4, 7))
    assert none == [] and same.equals(s)


def test_refuses_gaps_of_two_hours_or_at_the_edge():
    idx = day_index(date(2024, 5, 1), 2)
    s = pd.Series(1.0, index=idx)
    with pytest.raises(GapError):
        fill_isolated_hours(s.drop(idx[10:12]), date(2024, 5, 1), date(2024, 5, 2))
    with pytest.raises(GapError):
        fill_isolated_hours(s.drop(idx[-1]), date(2024, 5, 1), date(2024, 5, 2))
