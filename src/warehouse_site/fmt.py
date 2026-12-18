"""Format angka untuk tampilan, gaya Inggris (spesifikasi §6). Dipakai sebagai filter Jinja."""

from __future__ import annotations

import datetime as dt


def _num(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"bukan angka: {value!r}")
    return value


def _trim(text: str) -> str:
    """Buang nol di belakang koma: 7.90 -> 7.9, 12.0 -> 12."""
    return text.rstrip("0").rstrip(".") if "." in text else text


def int_(value: object) -> str:
    """335466 -> 335,466."""
    return f"{round(_num(value)):,}"


def num(value: object, digits: int = 1) -> str:
    """Angka dengan pemisah ribuan dan paling banyak `digits` desimal: 1234.56 -> 1,234.6."""
    return _trim(f"{_num(value):,.{digits}f}")


def pct(value: object, digits: int = 1) -> str:
    """Nilai yang sudah dalam persen: 25.8 -> 25.8%."""
    return f"{num(value, digits)}%"


def idr(value: object, digits: int = 1) -> str:
    """Rupiah ringkas: 7919080365 -> Rp 7.9 billion, 476918590 -> Rp 476.9 million, 950 -> Rp 950."""
    amount = _num(value)
    sign, amount = ("-" if amount < 0 else ""), abs(amount)
    for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million"), (1e3, "thousand")):
        if amount >= size:
            return f"{sign}Rp {num(amount / size, digits)} {word}"
    return f"{sign}Rp {int_(amount)}"


def ms(value: object) -> str:
    """1181 -> 1,181 ms."""
    return f"{int_(value)} ms"


def date(value: object) -> str:
    """'2025-01-01' -> 1 Jan 2025."""
    day = value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value))
    return f"{day.day} {day:%b %Y}"


def ratio(numerator: object, denominator: object, digits: int = 0) -> str:
    """Perbandingan dua nilai: ratio(25.8, 0.8) -> 32."""
    if _num(denominator) == 0:
        raise ZeroDivisionError("penyebut nol")
    return num(_num(numerator) / _num(denominator), digits)


FILTERS = {"int": int_, "num": num, "pct": pct, "idr": idr, "ms": ms, "date": date}
