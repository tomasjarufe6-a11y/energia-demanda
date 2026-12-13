from datetime import date

import holidays
import pandas as pd
import pytest

from energia.features.calendar import (
    COLUMN_AVAILABILITY,
    DAY_TYPES,
    HOLIDAY_TYPES,
    calendar_features,
    day_type,
    load_dst_changes,
    load_holidays,
    load_peak_rules,
    peak_rule,
    sun_times_utc,
)

YEARS = range(2018, 2028)

# Diferencias esperadas contra `holidays` (CL, públicos): la librería no trae elecciones.
EXPECTED_EXTRA_ELECTIONS = {
    date(2020, 10, 25), date(2021, 5, 15), date(2021, 5, 16), date(2021, 6, 13),
    date(2021, 7, 18), date(2021, 11, 21), date(2021, 12, 19), date(2022, 9, 4),
    date(2023, 5, 7), date(2023, 12, 17), date(2024, 6, 9), date(2024, 10, 26),
    date(2024, 10, 27), date(2024, 11, 24), date(2025, 6, 29), date(2025, 11, 16),
    date(2025, 12, 14),
}
# 2025-06-29 (primarias) coincide con San Pedro y San Pablo: está en ambas fuentes.
ELECTION_ON_LEGAL_HOLIDAY = {date(2025, 6, 29)}


def _day(d: date) -> pd.DataFrame:
    return calendar_features([d])


# ---------------------------------------------------------------- feriados
def test_national_holidays_match_library():
    h = load_holidays()
    ours = set(h.loc[h["tipo"].isin(("nacional", "irrenunciable", "interferiado")), "fecha"])
    lib = set(holidays.country_holidays("CL", years=YEARS))
    assert ours == lib


def test_differences_with_library_are_only_elections():
    h = load_holidays()
    ours = set(h.loc[h["tipo"].isin(HOLIDAY_TYPES), "fecha"])
    lib = set(holidays.country_holidays("CL", years=YEARS))
    assert ours - lib == EXPECTED_EXTRA_ELECTIONS - ELECTION_ON_LEGAL_HOLIDAY
    assert lib - ours == set()
    assert set(h.loc[h["tipo"] == "eleccion", "fecha"]) == EXPECTED_EXTRA_ELECTIONS


def test_regional_holidays_match_library_subdivisions():
    h = load_holidays()
    reg = set(h.loc[h["tipo"] == "regional_relevante", "fecha"])
    base = set(holidays.country_holidays("CL", years=YEARS))
    sub = set()
    for s in ("AP", "NB"):
        sub |= set(holidays.country_holidays("CL", subdiv=s, years=YEARS)) - base
    assert reg == sub


def test_irrenunciable_flags():
    h = load_holidays().set_index(["fecha", "tipo"])["irrenunciable"]
    for y in YEARS:
        for m, d in ((1, 1), (5, 1), (9, 18), (9, 19), (12, 25)):
            assert h[(date(y, m, d), "irrenunciable")] == "si"
    assert h[(date(2021, 5, 15), "eleccion")] == "si"
    assert h[(date(2024, 10, 26), "eleccion")] == "no"  # sábado: comercio abierto
    assert h[(date(2024, 10, 27), "eleccion")] == "si"  # domingo: malls cerrados


# ---------------------------------------------------------------- tipos de día
@pytest.mark.parametrize(("d", "expected"), [
    (date(2025, 9, 18), "holiday"),
    (date(2025, 12, 25), "holiday"),
    (date(2025, 12, 24), "eve"),
    (date(2025, 12, 26), "bridge"),       # viernes entre Navidad (jue) y sábado
    (date(2025, 12, 9), "post_holiday"),  # martes tras la Inmaculada (lun)
    (date(2024, 9, 20), "bridge"),       # interferiado legal de Fiestas Patrias
    (date(2022, 9, 16), "bridge"),       # feriado especial 2022
    (date(2025, 12, 14), "holiday"),     # segunda vuelta presidencial
    (date(2021, 5, 15), "holiday"),      # megaelección, sábado
    (date(2024, 10, 26), "holiday"),     # elección de dos días, sábado
    (date(2025, 4, 17), "eve"),          # jueves santo
    (date(2025, 5, 2), "bridge"),        # viernes entre 1-may (jue) y sábado
    (date(2025, 3, 7), "friday"),
    (date(2025, 3, 5), "workday"),
    (date(2025, 3, 8), "saturday"),
    (date(2025, 3, 9), "sunday"),
])
def test_day_types(d, expected):
    assert day_type(d) == expected
    assert (_day(d)["day_type"] == expected).all()


def test_all_day_types_appear_in_a_year():
    df = calendar_features(pd.date_range("2025-01-01", "2025-12-31", freq="D"))
    assert set(df["day_type"].unique()) == set(DAY_TYPES)


def test_fiestas_patrias_and_new_year_offsets():
    df = _day(date(2025, 9, 16))
    assert (df["fiestas_patrias_offset"] == -2).all() and df["is_fiestas_patrias"].all()
    df = _day(date(2025, 12, 30))
    assert (df["new_year_offset"] == -2).all() and not df["is_new_year"].any()
    assert (_day(date(2026, 1, 1))["new_year_offset"] == 0).all()
    assert _day(date(2025, 7, 1))["fiestas_patrias_offset"].isna().all()


def test_days_to_and_since_holiday():
    df = _day(date(2025, 12, 22))
    assert (df["days_to_holiday"] == 3).all() and (df["days_since_holiday"] == 8).all()
    df = _day(date(2025, 12, 25))
    assert (df["days_to_holiday"] == 0).all() and (df["days_since_holiday"] == 0).all()


# ---------------------------------------------------------------- cambio de hora
def test_dst_table_matches_report_and_tzdata():
    dst = load_dst_changes()
    sundays = {  # informe 05 §4
        2018: (date(2018, 5, 13), date(2018, 8, 12)),
        2019: (date(2019, 4, 7), date(2019, 9, 8)),
        2020: (date(2020, 4, 5), date(2020, 9, 6)),
        2021: (date(2021, 4, 4), date(2021, 9, 5)),
        2022: (date(2022, 4, 3), date(2022, 9, 11)),
        2023: (date(2023, 4, 2), date(2023, 9, 3)),
        2024: (date(2024, 4, 7), date(2024, 9, 8)),
        2025: (date(2025, 4, 6), date(2025, 9, 7)),
        2026: (date(2026, 4, 5), date(2026, 9, 6)),
        2027: (date(2027, 4, 4), date(2027, 9, 5)),
        2028: (date(2028, 4, 2), date(2028, 9, 3)),
    }
    for y, (back, fwd) in sundays.items():
        rows = dst[pd.to_datetime(dst["domingo_decreto"]).dt.year == y]
        assert list(rows["domingo_decreto"]) == [back, fwd]
        assert all(d.weekday() == 6 for d in rows["domingo_decreto"])
    # el día de 23 h es el domingo; el de 25 h es el sábado (se repite 23:00 local)
    assert set(dst.loc[dst["horas_dia"] == 23, "fecha_local"]) == set(
        dst.loc[dst["horas_dia"] == 23, "domingo_decreto"])
    assert all(d.weekday() == 5 for d in dst.loc[dst["horas_dia"] == 25, "fecha_local"])


@pytest.mark.parametrize(("d", "n"), [
    (date(2025, 4, 5), 25), (date(2025, 4, 6), 24), (date(2025, 9, 7), 23),
    (date(2022, 9, 11), 23), (date(2022, 9, 4), 24),
])
def test_23_and_25_hour_days(d, n):
    df = _day(d)
    assert len(df) == n and (df["n_hours_day"] == n).all()
    assert df["ts_utc"].is_monotonic_increasing and df["ts_utc"].dt.tz is not None


def test_dst_change_rows_match_local_day_lengths():
    for r in load_dst_changes().itertuples():
        assert len(_day(r.fecha_local)) == r.horas_dia


def test_dst_week_flag():
    assert _day(date(2025, 4, 9))["dst_week"].all()
    assert not _day(date(2025, 4, 20))["dst_week"].any()


# ---------------------------------------------------------------- horas punta
def _peak(d: date, as_of=None) -> pd.DataFrame:
    return calendar_features([d], as_of=as_of)


def test_peak_2020_only_june_july():
    assert not _peak(date(2020, 5, 5))["peak_period"].any()
    assert _peak(date(2020, 6, 16))["peak_period"].all()
    assert not _peak(date(2020, 8, 18))["peak_period"].any()


def test_peak_hours_are_18_to_22_local_on_workdays():
    df = _peak(date(2025, 7, 15))
    assert df.loc[df["peak_hour"], "hour_local"].tolist() == [18, 19, 20, 21]
    assert not _peak(date(2025, 7, 16))["peak_period"].any()  # Virgen del Carmen
    assert not _peak(date(2025, 7, 19))["peak_period"].any()  # sábado
    assert not _peak(date(2025, 10, 7))["peak_period"].any()


def test_peak_2026_april_august():
    assert _peak(date(2026, 4, 7))["peak_period"].all()
    assert _peak(date(2026, 8, 25))["peak_period"].all()


def test_peak_announcement_rule_september_2026():
    # DS 13T/2026 publicado el 2026-09-05: antes de eso regía la regla ordinaria (abr–sep)
    d = date(2026, 9, 3)  # jueves; compuerta 2026-09-02 08:00
    df = _peak(d)
    assert df["peak_period"].all() and (df["peak_rule_version"] == "2026-ordinaria").all()
    d = date(2026, 9, 8)  # martes; compuerta 2026-09-07
    df = _peak(d)
    assert not df["peak_period"].any() and (df["peak_rule_version"] == "2026-mod-1").all()
    # mismo día, información anterior al decreto
    early = pd.Timestamp("2026-09-04 08:00", tz="America/Santiago")
    assert _peak(d, as_of=early)["peak_period"].all()


def test_peak_announcement_2020_retroactive_exclusion():
    # el 08-04-2020 se excluyeron abril y mayo: el 07-04 (compuerta 06-04) aún era punta
    assert _peak(date(2020, 4, 7))["peak_period"].all()
    assert not _peak(date(2020, 4, 14))["peak_period"].any()


def test_peak_2027_undefined_inherits_previous_ordinary_rule():
    rules = load_peak_rules()
    assert (rules.loc[rules["anio"] == 2027, "tipo"] == "por_definir").all()
    r = peak_rule(date(2027, 9, 14))
    assert r["version"].tolist() == ["2026-ordinaria->heredada"]
    assert _peak(date(2027, 9, 14))["peak_period"].all()


# ---------------------------------------------------------------- sol y disponibilidad
def test_sun_times_santiago():
    rise, sset = sun_times_utc(date(2025, 6, 21))
    r = rise.tz_convert("America/Santiago")
    s = sset.tz_convert("America/Santiago")
    # solsticio de invierno: amanecer ~07:46 y ocaso ~17:42 (UTC−4), día de ~9,9 h
    assert (7, 38) <= (r.hour, r.minute) <= (7, 55)
    assert (17, 35) <= (s.hour, s.minute) <= (17, 55)
    rise, sset = sun_times_utc(date(2025, 12, 21))
    assert 14.0 < (sset - rise).total_seconds() / 3600 < 14.6


def test_every_column_has_availability():
    df = _day(date(2025, 7, 15))
    assert set(df.columns) == set(COLUMN_AVAILABILITY)
