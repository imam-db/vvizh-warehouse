"""Grafik SVG inline yang digambar saat build (ADR 0003, spesifikasi §8).

Setiap fungsi menerima data yang sudah disiapkan (label dan angka) dan mengembalikan satu elemen <svg> lengkap dengan
<title> dan <desc>. Koordinat dibulatkan ke satu desimal, sehingga data yang sama selalu menghasilkan teks yang sama.
Lebar tetap 720 satuan; SVG menyesuaikan lebar wadahnya lewat viewBox.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from html import escape

WIDTH = 720
ROW = 26  # tinggi baris batang
FONT = 'font-family="DM Mono, Courier New, monospace"'
COLORS = {"accent": "#39ff8f", "dim": "#39ff8f59", "grey": "#8a8a8a", "line": "#1c2b23", "text": "#e8e8e8"}

Format = Callable[[float], str]


def _n(value: float) -> str:
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


def _nice_top(value: float, steps: int = 4) -> float:
    """Batas atas sumbu yang habis dibagi `steps` dengan langkah 1, 2, 2.5 atau 5 × 10^k: 18.9 -> 20."""
    if value <= 0:
        return 1.0
    raw = value / steps
    power = 10 ** math.floor(math.log10(raw))
    step = next(m * power for m in (1, 2, 2.5, 5, 10) if m * power >= raw)
    return step * steps


def _label_width(labels: Sequence[str], minimum: int = 60, maximum: int = 260) -> int:
    """Perkiraan lebar kolom label: ±7.4 satuan per karakter DM Mono 12 px."""
    return max(minimum, min(maximum, round(max((len(s) for s in labels), default=0) * 7.4) + 12))


def _svg(height: float, title: str, desc: str, body: list[str]) -> str:
    head = (
        f'<svg class="chart" viewBox="0 0 {WIDTH} {_n(height)}" width="{WIDTH}" height="{_n(height)}" role="img" '
        f'xmlns="http://www.w3.org/2000/svg" {FONT} font-size="12">'
    )
    return "\n".join([head, f"<title>{escape(title)}</title>", f"<desc>{escape(desc)}</desc>", *body, "</svg>"])


def _text(x: float, y: float, text: str, anchor: str = "start", fill: str = COLORS["text"], extra: str = "") -> str:
    return (
        f'<text x="{_n(x)}" y="{_n(y)}" text-anchor="{anchor}" fill="{fill}"'
        f"{' ' + extra if extra else ''}>{escape(text)}</text>"
    )


def _legend(items: Sequence[tuple[str, str]], y: float) -> list[str]:
    out, x = [], 0.0
    for label, color in items:
        out.append(f'<rect x="{_n(x)}" y="{_n(y - 9)}" width="10" height="10" rx="2" fill="{color}"/>')
        out.append(_text(x + 16, y, label, fill=COLORS["grey"]))
        x += 16 + len(label) * 7.4 + 24
    return out


def _check(rows: Sequence, allow_null: bool = True) -> None:
    if not rows:
        raise ValueError("grafik butuh paling sedikit satu baris data")
    if not allow_null and any(v is None for row in rows for v in row[1:]):
        raise ValueError("grafik ini tidak bisa menggambar nilai null; saring barisnya di query atau pakai bars")


def _show(fmt: Format) -> Format:
    """Format yang menampilkan null sebagai tanda pisah; batangnya digambar sepanjang nol."""
    return lambda v: "–" if v is None else fmt(v)


def bars(
    rows: Sequence[tuple[str, float]],
    fmt: Format,
    title: str,
    highlight: Sequence[str] = (),
) -> str:
    """Batang horizontal, satu seri. Baris di `highlight` diberi warna aksen; sisanya redup."""
    _check(rows)
    fmt = _show(fmt)
    lw = _label_width([r[0] for r in rows])
    value_w = _label_width([fmt(v) for _, v in rows], minimum=40) + 8
    span = WIDTH - lw - value_w
    top = max((v or 0 for _, v in rows), default=0) or 1
    body = []
    for i, (label, value) in enumerate(rows):
        y = i * ROW
        width = max(0.0, value or 0) / top * span
        color = COLORS["accent"] if label in highlight else COLORS["dim"]
        body.append(_text(lw - 10, y + 16, label, "end"))
        body.append(f'<rect x="{lw}" y="{y + 5}" width="{_n(width)}" height="{ROW - 10}" rx="2" fill="{color}"/>')
        body.append(
            _text(lw + width + 8, y + 16, fmt(value), fill=COLORS["text"] if label in highlight else COLORS["grey"])
        )
    desc = "Bar chart. " + "; ".join(f"{label}: {fmt(value)}" for label, value in rows) + "."
    return _svg(len(rows) * ROW + 4, title, desc, body)


def paired_bars(
    rows: Sequence[tuple[str, float, float]],
    series: tuple[str, str],
    fmt: Format,
    title: str,
    shared_scale: bool = True,
) -> str:
    """Dua batang per baris (mis. porsi member vs porsi pendapatan), dengan legenda di atas.

    Dengan shared_scale=False tiap seri diskalakan ke maksimumnya sendiri: untuk dua ukuran yang besarnya jauh
    berbeda, supaya polanya terbandingkan. Deskripsi grafik menyebutkannya.
    """
    _check(rows)
    fmt = _show(fmt)
    lw = _label_width([r[0] for r in rows])
    value_w = _label_width([fmt(v) for _, a, b in rows for v in (a, b)], minimum=40, maximum=200) * 11 // 12 + 6
    span = WIDTH - lw - value_w
    tops = [max(a or 0 for _, a, _ in rows) or 1, max(b or 0 for _, _, b in rows) or 1]
    if shared_scale:
        tops = [max(tops)] * 2
    row_h = 40
    body = _legend([(series[0], COLORS["accent"]), (series[1], COLORS["grey"])], 12)
    for i, (label, a, b) in enumerate(rows):
        y = 26 + i * row_h
        body.append(_text(lw - 10, y + 20, label, "end"))
        for j, (value, color) in enumerate(((a, COLORS["accent"]), (b, COLORS["grey"]))):
            by = y + 4 + j * 16
            width = max(0.0, value or 0) / tops[j] * span
            body.append(f'<rect x="{lw}" y="{by}" width="{_n(width)}" height="13" rx="2" fill="{color}"/>')
            body.append(_text(lw + width + 6, by + 11, fmt(value), fill=COLORS["grey"], extra='font-size="11"'))
    desc = (
        f"Paired bar chart of {series[0]} and {series[1]}"
        + ("" if shared_scale else ", each scaled to its own maximum")
        + ". "
        + "; ".join(f"{label}: {fmt(a)} and {fmt(b)}" for label, a, b in rows)
        + "."
    )
    return _svg(26 + len(rows) * row_h, title, desc, body)


def dumbbell(
    rows: Sequence[tuple[str, float, float]],
    series: tuple[str, str],
    fmt: Format,
    title: str,
) -> str:
    """Dua titik per baris dihubungkan garis: nilai sebelum (abu) dan sesudah (aksen)."""
    _check(rows, allow_null=False)
    lw = _label_width([r[0] for r in rows])
    value_w = 120
    span = WIDTH - lw - value_w - 16
    values = [v for _, a, b in rows for v in (a, b)]
    low, high = min(values), max(values)
    pad = (high - low) * 0.08 or 1
    low, high = low - pad, high + pad

    def x(v: float) -> float:
        return lw + 8 + (v - low) / (high - low) * span

    body = _legend([(series[0], COLORS["grey"]), (series[1], COLORS["accent"])], 12)
    for i, (label, a, b) in enumerate(rows):
        y = 26 + i * ROW + 13
        body.append(_text(lw - 10, y + 4, label, "end"))
        body.append(
            f'<line x1="{_n(x(a))}" y1="{y}" x2="{_n(x(b))}" y2="{y}" stroke="{COLORS["grey"]}" stroke-width="2"/>'
        )
        body.append(f'<circle cx="{_n(x(a))}" cy="{y}" r="5" fill="{COLORS["grey"]}"/>')
        body.append(f'<circle cx="{_n(x(b))}" cy="{y}" r="5" fill="{COLORS["accent"]}"/>')
        body.append(_text(WIDTH - 2, y + 4, f"{fmt(a)} → {fmt(b)}", "end", COLORS["grey"]))
    desc = f"Dumbbell chart from {series[0]} to {series[1]}. " + "; ".join(
        f"{label}: {fmt(a)} to {fmt(b)}" for label, a, b in rows
    )
    return _svg(26 + len(rows) * ROW + 6, title, desc + ".", body)


def heatmap(
    rows: Sequence[tuple[str, Sequence[float | None]]],
    columns: Sequence[str],
    fmt: Format,
    title: str,
) -> str:
    """Matriks baris × kolom; makin tinggi nilainya makin pekat. Sel kosong (None) digambar sebagai garis tipis."""
    _check(rows)
    lw = _label_width([r[0] for r in rows])
    cell_w = (WIDTH - lw) / len(columns)
    cell_h = 30
    values = [v for _, vs in rows for v in vs if v is not None]
    if not values:
        raise ValueError("heatmap tanpa satu pun nilai")
    low, high = min(values), max(values)
    body = []
    for j, column in enumerate(columns):
        body.append(_text(lw + cell_w * j + cell_w / 2, 14, column, "middle", COLORS["grey"]))
    for i, (label, cells) in enumerate(rows):
        y = 24 + i * cell_h
        body.append(_text(lw - 10, y + 19, label, "end"))
        for j, value in enumerate(cells):
            x0 = lw + cell_w * j
            if value is None:
                body.append(
                    f'<rect x="{_n(x0 + 1)}" y="{y + 1}" width="{_n(cell_w - 2)}" height="{cell_h - 2}" '
                    f'fill="none" stroke="{COLORS["line"]}"/>'
                )
                continue
            strength = 0.12 + 0.88 * ((value - low) / (high - low) if high > low else 1)
            dark = strength > 0.55
            body.append(
                f'<rect x="{_n(x0 + 1)}" y="{y + 1}" width="{_n(cell_w - 2)}" height="{cell_h - 2}" rx="2" '
                f'fill="{COLORS["accent"]}" fill-opacity="{strength:.2f}"/>'
            )
            body.append(_text(x0 + cell_w / 2, y + 19, fmt(value), "middle", "#060d0a" if dark else COLORS["text"]))
    desc = "Heatmap. " + "; ".join(
        f"{label}: " + ", ".join(f"{c} {fmt(v)}" for c, v in zip(columns, cells, strict=True) if v is not None)
        for label, cells in rows
    )
    return _svg(24 + len(rows) * cell_h + 2, title, desc + ".", body)


def lines(
    x_labels: Sequence[str],
    series: Sequence[tuple[str, Sequence[float]]],
    fmt: Format,
    title: str,
) -> str:
    """Garis per seri di atas sumbu kategori. Seri pertama berwarna aksen, berikutnya abu putus-putus."""
    if not x_labels or not series:
        raise ValueError("grafik garis butuh label sumbu x dan paling sedikit satu seri")
    _check([(name, *values) for name, values in series], allow_null=False)
    left, right, top_pad, height = 56, 16, 34, 220
    span_x = WIDTH - left - right
    values = [v for _, vs in series for v in vs]
    high = _nice_top(max(values))
    step = span_x / max(1, len(x_labels) - 1)

    def px(i: int) -> float:
        return left + i * step

    def py(v: float) -> float:
        return top_pad + height - v / high * height

    styles = [(COLORS["accent"], ""), (COLORS["grey"], ' stroke-dasharray="5 4"')]
    body = _legend([(name, styles[k % 2][0]) for k, (name, _) in enumerate(series)], 12)
    for g in range(5):
        v = high * g / 4
        body.append(
            f'<line x1="{left}" y1="{_n(py(v))}" x2="{WIDTH - right}" y2="{_n(py(v))}" stroke="{COLORS["line"]}"/>'
        )
        body.append(_text(left - 8, py(v) + 4, fmt(v), "end", COLORS["grey"], 'font-size="11"'))
    for i, label in enumerate(x_labels):
        body.append(_text(px(i), top_pad + height + 18, label, "middle", COLORS["grey"], 'font-size="11"'))
    for k, (_, vs) in enumerate(series):
        color, dash = styles[k % 2]
        points = " ".join(f"{_n(px(i))},{_n(py(v))}" for i, v in enumerate(vs))
        body.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2"{dash}/>')
    desc = "Line chart. " + "; ".join(
        f"{name}: " + ", ".join(f"{x} {fmt(v)}" for x, v in zip(x_labels, vs, strict=True)) for name, vs in series
    )
    return _svg(top_pad + height + 26, title, desc + ".", body)
