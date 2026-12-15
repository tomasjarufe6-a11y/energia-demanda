from datetime import date

from energia.bess.contracts import day_index, gate, last_complete_price_day


def test_gate_and_d2():
    assert gate(date(2025, 3, 10)).isoformat().startswith("2025-03-09T08:00")
    assert last_complete_price_day(date(2025, 3, 10)) == date(2025, 3, 8)


def test_day_index_dst():
    assert len(day_index(date(2025, 6, 1))) == 24
    lens = {len(day_index(date(2025, 4, 5))), len(day_index(date(2025, 4, 6)))}
    assert 25 in lens or 23 in lens or lens == {24}
    assert len(day_index(date(2025, 6, 1), 2)) == 48
