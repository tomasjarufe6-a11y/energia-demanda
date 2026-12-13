from datetime import date

import pandas as pd
import pytest

from energia.split import FinalTestLocked, check_target_day, dev_limit
from energia.timeutil import gate, local_day_hours_utc


def test_gate_is_8am_local_previous_day():
    g = gate(date(2025, 7, 15))  # invierno: UTC-4
    assert g == pd.Timestamp("2025-07-14 12:00", tz="UTC")
    g = gate(date(2025, 1, 15))  # verano: UTC-3
    assert g == pd.Timestamp("2025-01-14 11:00", tz="UTC")


@pytest.mark.parametrize("year", range(2018, 2027))
def test_days_have_23_24_or_25_hours(year):
    counts = {len(local_day_hours_utc(d.date()))
              for d in pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")}
    assert counts <= {23, 24, 25}
    assert 23 in counts and 25 in counts  # un cambio de hora en cada sentido cada año


def test_final_test_guard(monkeypatch):
    monkeypatch.delenv("ENERGIA_FINAL_TEST", raising=False)
    monkeypatch.delenv("ENERGIA_REHEARSAL", raising=False)
    assert dev_limit() == date(2025, 3, 31)
    check_target_day(date(2025, 3, 31))
    for d in (date(2025, 4, 1), date(2025, 10, 15), date(2025, 12, 1), date(2026, 11, 30)):
        with pytest.raises(FinalTestLocked):
            check_target_day(d)
    monkeypatch.setenv("ENERGIA_REHEARSAL", "ENSAYO GENERAL UNA MIRADA")
    check_target_day(date(2025, 9, 30))
    with pytest.raises(FinalTestLocked):
        check_target_day(date(2025, 12, 1))
    with pytest.raises(FinalTestLocked):  # el embargo nunca se puntúa
        check_target_day(date(2025, 10, 15))
