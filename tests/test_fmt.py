import datetime as dt

import pytest

from warehouse_site import fmt


@pytest.mark.parametrize(("value", "expected"), [(0, "0"), (335466, "335,466"), (-1200, "-1,200"), (2.6, "3")])
def test_int(value, expected):
    assert fmt.int_(value) == expected


@pytest.mark.parametrize(
    ("value", "digits", "expected"),
    [(25.8, 1, "25.8%"), (0.8, 1, "0.8%"), (12.0, 1, "12%"), (0.27, 2, "0.27%"), (-3.25, 1, "-3.2%")],
)
def test_pct(value, digits, expected):
    assert fmt.pct(value, digits) == expected


@pytest.mark.parametrize(
    ("value", "digits", "expected"),
    [
        (7919080365, 2, "Rp 7.92 billion"),
        (476918590, 1, "Rp 476.9 million"),
        (-476918590, 1, "-Rp 476.9 million"),
        (2_000_000_000_000, 1, "Rp 2 trillion"),
        (15_500, 1, "Rp 15.5 thousand"),
        (950, 1, "Rp 950"),
        (0, 1, "Rp 0"),
    ],
)
def test_idr(value, digits, expected):
    assert fmt.idr(value, digits) == expected


def test_ms_date_ratio():
    assert fmt.ms(1181) == "1,181 ms"
    assert fmt.date("2025-01-01") == "1 Jan 2025"
    assert fmt.date(dt.date(2025, 12, 31)) == "31 Dec 2025"
    assert fmt.ratio(25.8, 0.8) == "32"
    assert fmt.ratio(3, 2, 1) == "1.5"


def test_non_numbers_are_rejected():
    for bad in ("12", None, True):
        with pytest.raises(TypeError):
            fmt.int_(bad)
    with pytest.raises(ZeroDivisionError):
        fmt.ratio(1, 0)
